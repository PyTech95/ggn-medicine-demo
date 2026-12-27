import hashlib
import hmac
import json
import logging
import secrets
import threading
import time
from collections import defaultdict, deque
from contextlib import asynccontextmanager
from functools import lru_cache
from typing import Annotated, Literal
from uuid import UUID

from fastapi import Depends, FastAPI, File, HTTPException, Request, Response, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from psycopg.types.json import Jsonb
from pydantic import AfterValidator, BaseModel, Field

from . import answer, config, db, ingest, pdf, search

logging.basicConfig(level=logging.INFO)
COOKIE = "sesion"
EVAL = json.loads((config.SEED_DIR / "questions.json").read_text())


@asynccontextmanager
async def lifespan(_: FastAPI):
    db.start()
    ingest.seed()
    threading.Thread(target=ingest.run_forever, daemon=True, name="ingest").start()
    yield
    db.pool.close()


app = FastAPI(title="Asistente de documentos", version="1.0", lifespan=lifespan, docs_url="/api/docs", redoc_url=None)


# ---------- who is asking ----------

class Session(BaseModel):
    workspace: str
    role: str


@lru_cache
def cookie_key() -> bytes:
    return db.row("SELECT value FROM settings WHERE key = 'cookie_key'")["value"].encode()


def sign(text: str) -> str:
    return hmac.new(cookie_key(), text.encode(), hashlib.sha256).hexdigest()[:40]


def session(request: Request) -> Session:
    workspace, role, mark = (request.cookies.get(COOKIE, "").split(".") + ["", "", ""])[:3]
    if role not in config.ROLES or not hmac.compare_digest(mark, sign(f"{workspace}.{role}")):
        raise HTTPException(401, "sign_in")
    if not db.row("SELECT 1 FROM workspaces WHERE id = %s", (workspace,)):
        raise HTTPException(401, "sign_in")
    return Session(workspace=workspace, role=role)


Who = Annotated[Session, Depends(session)]
_recent: dict[tuple, deque] = defaultdict(deque)


def limit(name: str, per_hour: int):
    def check(request: Request) -> None:
        # Good enough to slow down one visitor; the daily limit on Claude answers is what caps the cost.
        address = request.headers.get("x-forwarded-for", request.client.host).split(",")[0].strip()
        times, now = _recent[name, address], time.monotonic()
        while times and now - times[0] > 3600:
            times.popleft()
        if len(times) >= per_hour:
            raise HTTPException(429, "too_many")
        times.append(now)
        if len(_recent) > 5000:
            _recent.clear()
    return Depends(check)


# ---------- session ----------

class SignIn(BaseModel):
    role: Literal["planta", "rrhh"]


@app.post("/api/session", dependencies=[limit("session", 40)])
def sign_in(body: SignIn, request: Request, response: Response):
    try:
        workspace = session(request).workspace  # changing role keeps the uploaded files
    except HTTPException:
        workspace = secrets.token_hex(12)
        db.rows("INSERT INTO workspaces (id) VALUES (%s)", (workspace,))
    text = f"{workspace}.{body.role}"
    response.set_cookie(COOKIE, f"{text}.{sign(text)}", max_age=config.WORKSPACE_HOURS * 3600,
                        httponly=True, samesite="lax", secure=config.COOKIE_SECURE)
    return {"role": body.role}


@app.get("/api/session")
def whoami(who: Who):
    return {"role": who.role, "ai": answer.client is not None}


# ---------- documents ----------

DOC_FIELDS = "id, title, filename, roles, status, done, total, pages, ocr_pages, error, workspace IS NULL AS sample"


@app.get("/api/documents")
def documents(who: Who):
    return db.rows(f"""SELECT {DOC_FIELDS}, (SELECT count(*) FROM chunks WHERE document = d.id) AS passages
                       FROM documents d WHERE (workspace IS NULL OR workspace = %s) AND %s = ANY (roles)
                       ORDER BY workspace IS NULL, created DESC, title""", (who.workspace, who.role))


@app.post("/api/documents", status_code=201, dependencies=[limit("upload", 12)])
def upload(who: Who, file: Annotated[UploadFile, File()], private: bool = False):
    data = file.file.read(config.MAX_PDF_BYTES + 1)
    if len(data) > config.MAX_PDF_BYTES:
        raise HTTPException(413, "too_big")
    count = db.row("SELECT count(*) AS n FROM documents WHERE workspace = %s", (who.workspace,))["n"]
    if count >= config.MAX_DOCS_PER_WORKSPACE:
        raise HTTPException(409, "too_many_documents")
    name = printable(file.filename or "documento.pdf").replace("\\", "/").rsplit("/", 1)[-1][:120]
    title = name.removesuffix(".pdf").removesuffix(".PDF").replace("_", " ").strip() or "Documento"
    try:
        return {"id": ingest.add(who.workspace, title, name, [who.role] if private else config.ROLES, data)}
    except pdf.BadPdf as exc:
        raise HTTPException(422, str(exc)) from exc


def visible_document(who: Session, doc: UUID, fields: str) -> dict:
    found = db.row(f"""SELECT {fields} FROM documents WHERE id = %s
                       AND (workspace IS NULL OR workspace = %s) AND %s = ANY (roles)""", (doc, who.workspace, who.role))
    if not found:
        raise HTTPException(404, "not_found")
    return found


@app.delete("/api/documents/{doc}", status_code=204)
def remove(who: Who, doc: UUID):
    if not db.row("DELETE FROM documents WHERE id = %s AND workspace = %s AND %s = ANY (roles) RETURNING id",
                  (doc, who.workspace, who.role)):
        raise HTTPException(404, "not_found")


@app.get("/api/documents/{doc}/pages/{number}.webp")
def page_image(who: Who, doc: UUID, number: int):
    found = visible_document(who, doc, "pages")
    if not 1 <= number <= found["pages"]:
        raise HTTPException(404, "not_found")
    return Response(_page(doc, number), media_type="image/webp", headers={"Cache-Control": "private, max-age=3600"})


@lru_cache(maxsize=24)
def _page(doc: UUID, number: int) -> bytes:
    return pdf.render(db.row("SELECT data FROM documents WHERE id = %s", (doc,))["data"], number)


# ---------- questions ----------

def printable(text: str) -> str:
    return "".join(c for c in text if c.isprintable()).strip()  # PostgreSQL refuses NUL characters


class Ask(BaseModel):
    question: Annotated[str, AfterValidator(printable)] = Field(min_length=3, max_length=500)
    document: UUID | None = None


def respond(question: str, workspace: str, role: str, document: UUID | None = None) -> dict:
    start = time.perf_counter()
    found = search.find(question, workspace, role, str(document) if document else None)
    searched = time.perf_counter()
    result = answer.write(question, found["passages"])
    done = time.perf_counter()
    sources, order = [], {}
    for part in result["parts"]:
        marks = []
        for cite in part.pop("cites"):
            p = found["passages"][cite["passage"]]
            key = (p["document"], p["page"])  # one source per page, with every cited line marked
            if key not in order:
                order[key] = len(sources) + 1
                sources.append({"n": order[key], "document": p["document"], "title": p["title"], "page": p["page"],
                                "quotes": [], "boxes": []})
            source = sources[order[key] - 1]
            lines = p["lines"][cite["first"]:cite["last"] + 1]
            quote = " ".join(l["t"] for l in lines)
            if quote not in source["quotes"]:
                source["quotes"].append(quote)
            source["boxes"] += [l["b"] for l in lines if any(l["b"]) and l["b"] not in source["boxes"]]
            if order[key] not in marks:
                marks.append(order[key])
        part["sources"] = marks
    return {
        "body": {"found": result["found"], "mode": result["mode"], "parts": result["parts"], "sources": sources},
        "trace": {
            "searched": found["searched"], "terms": found["terms"], "usage": result["usage"],
            "ms": {"search": round((searched - start) * 1000), "write": round((done - searched) * 1000)},
            "passages": [{k: p[k] for k in ("title", "page", "section", "text", "similarity", "by_meaning", "by_words")}
                         for p in found["passages"]]},
    }


@app.post("/api/ask", dependencies=[limit("ask", 60)])
def ask(who: Who, body: Ask):
    out = respond(body.question, who.workspace, who.role, body.document)
    saved = db.row("""INSERT INTO answers (workspace, role, question, mode, found, body, trace)
                      VALUES (%s, %s, %s, %s, %s, %s, %s) RETURNING id""",
                   (who.workspace, who.role, body.question, out["body"]["mode"], out["body"]["found"],
                    Jsonb(out["body"]), Jsonb(out["trace"])))
    return {"id": saved["id"], **out}


class Feedback(BaseModel):
    value: Literal[-1, 1]


@app.post("/api/answers/{ident}/feedback", status_code=204)
def feedback(who: Who, ident: UUID, body: Feedback):
    if not db.row("UPDATE answers SET feedback = %s WHERE id = %s AND workspace = %s RETURNING id",
                  (body.value, ident, who.workspace)):
        raise HTTPException(404, "not_found")


@app.get("/api/answers")
def history(who: Who):
    return db.rows("""SELECT id, role, question, mode, found, trace, feedback, created FROM answers
                      WHERE workspace = %s AND role = %s ORDER BY created DESC LIMIT 50""", (who.workspace, who.role))


# ---------- acceptance test ----------

@app.get("/api/eval")
def eval_list(who: Who):
    return [{k: q[k] for k in ("question", "role", "expect", "document", "pages")} for q in EVAL]


@app.post("/api/eval/{index}", dependencies=[limit("eval", 80)])
def eval_run(who: Who, index: int):
    if not 0 <= index < len(EVAL):
        raise HTTPException(404, "not_found")
    case = EVAL[index]
    # Runs against the sample documents only: no workspace is called "-".
    out = respond(case["question"], "-", case["role"])
    body = out["body"]
    if case["expect"] == "refuse":
        passed = not body["found"]
    else:
        text = " ".join(p["text"] for p in body["parts"]).lower()
        right_page = any(s["title"] == case["document"] and s["page"] in case["pages"] for s in body["sources"])
        passed = body["found"] and right_page and all(
            any(option.lower() in text for option in options) for options in case["contains"])
    return {"passed": passed, **out}


@app.get("/api/health")
def health():
    db.row("SELECT 1")
    return {"ok": True}


# ---------- pages ----------

@app.middleware("http")
async def headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "same-origin"
    if not request.url.path.startswith("/api/docs"):
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'")
    if request.url.path.startswith("/api/") and "Cache-Control" not in response.headers:
        response.headers["Cache-Control"] = "no-store"
    return response


@app.get("/")
def home():
    return FileResponse(config.STATIC_DIR / "index.html")


@app.get("/app")
def workspace_page():
    return FileResponse(config.STATIC_DIR / "app.html")


app.mount("/static", StaticFiles(directory=config.STATIC_DIR), name="static")
