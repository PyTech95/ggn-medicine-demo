"""Swansetu · GGN Medicine Delivery System — web app and API.

FastAPI + SQLite. One process serves the patient web app, rider app, lab, admin and distributor panels, the public
tracking page and the API used by the Android apps.

Run:  uvicorn app:app --host 0.0.0.0 --port 8000
"""
import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, Response
from fastapi.staticfiles import StaticFiles

from core import config as C
from core.dispatch import tick
from core.seed import seed
from core import r_admin, r_dist, r_health, r_lab, r_meds, r_patient, r_public, r_rider, r_support, site, v5, v6, v8, v9, v10


async def sim_loop():
    while True:
        try:
            await asyncio.to_thread(tick)
            await asyncio.to_thread(v10.daily_backup)
        except Exception as e:  # keep the service alive whatever happens in one tick
            print("tick error:", repr(e))
        await asyncio.sleep(2)


@asynccontextmanager
async def lifespan(_app):
    seed()
    v5.migrate()
    v6.migrate()
    v8.migrate()
    v9.migrate()
    v10.migrate()
    if not C.DEMO_MODE:      # live service: a rider is where the phone says, never a simulated position
        from core.db import x
        x("UPDATE riders SET gps_mode='device' WHERE gps_mode!='device'")
    task = asyncio.create_task(sim_loop())
    yield
    task.cancel()


app = FastAPI(title=f"{C.BRAND['name']} · GGN Medicine Delivery System", lifespan=lifespan, docs_url="/api/docs",
              redoc_url=None)


@app.exception_handler(HTTPException)
async def http_err(request: Request, exc: HTTPException):
    return JSONResponse({"error": exc.detail}, status_code=exc.status_code)


@app.exception_handler(RequestValidationError)
async def validation_err(request: Request, exc: RequestValidationError):
    first = exc.errors()[0] if exc.errors() else {}
    field = ".".join(str(p) for p in first.get("loc", [])[1:]) or "input"
    return JSONResponse({"error": f"Please check {field}: {first.get('msg', 'invalid value')}"}, status_code=400)


@app.exception_handler(Exception)
async def server_err(request: Request, exc: Exception):
    print("server error:", request.url.path, repr(exc))
    return JSONResponse({"error": "Something went wrong on our side. Please try again."}, status_code=500)


@app.middleware("http")
async def head_as_get(request: Request, call_next):
    """Answer HEAD like GET without a body (uptime monitors, crawlers, link checkers)."""
    if request.method != "HEAD":
        return await call_next(request)
    request.scope["method"] = "GET"
    resp = await call_next(request)
    return Response(status_code=resp.status_code, headers=dict(resp.headers))


@app.middleware("http")
async def partner_plan(request: Request, call_next):
    """Labs, clinics, distributors and shops whose plan has ended can only see and renew their plan."""
    auth = request.headers.get("authorization") or ""
    if request.url.path.startswith("/api/") and auth.startswith("Bearer "):
        from core.db import q
        s = q("SELECT u.* FROM sessions s JOIN users u ON u.id=s.user_id WHERE s.token=?", (auth[7:],), one=True)
        if s and s["role"] in ("lab", "clinic", "distributor"):
            msg = await asyncio.to_thread(v5.sub_blocked, s, request.url.path)
            if msg:
                return JSONResponse({"error": msg, "code": "plan_ended"}, status_code=402)
    return await call_next(request)


@app.middleware("http")
async def headers(request: Request, call_next):
    resp = await call_next(request)
    resp.headers["X-Content-Type-Options"] = "nosniff"
    # other sites see only "https://swansetu.com/" (OpenStreetMap blocks map tiles requested without a referrer)
    resp.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    if request.url.path.startswith("/api/"):
        resp.headers["Cache-Control"] = "no-store"
    return resp


for r in (r_public, v5, v6, v8, v9, v10, r_patient, r_health, r_meds, r_support, r_rider, r_lab, r_dist, r_admin, site):
    app.include_router(r.router)

app.mount("/static", StaticFiles(directory=str(C.BASE / "static")), name="static")


@app.get("/manifest.webmanifest")
def manifest():
    return JSONResponse({"name": C.BRAND["name"], "short_name": C.BRAND["name"], "start_url": "/app?source=pwa", "scope": "/app",
                         "display": "standalone", "background_color": "#F3F6F7", "theme_color": C.BRAND["color"],
                         "icons": [{"src": "/static/icon.svg", "sizes": "any", "type": "image/svg+xml"},
                                   {"src": "/static/icon-512.png", "sizes": "512x512", "type": "image/png"}]},
                        media_type="application/manifest+json")


