"""One background worker reads the queued PDFs, page by page and passage by passage."""
import hashlib
import json
import logging
import threading
import unicodedata

from psycopg.types.json import Jsonb

from . import config, db, embed, pdf

log = logging.getLogger("ingest")
wake = threading.Event()


def plain(text: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", text) if not unicodedata.combining(c))


def seed() -> None:
    """Load the sample documents, or replace one whose file changed."""
    for item in json.loads((config.SEED_DIR / "documents.json").read_text()):
        data = (config.SEED_DIR / item["file"]).read_bytes()
        digest = hashlib.sha256(data).hexdigest()
        old = db.row("SELECT sha256 FROM documents WHERE workspace IS NULL AND filename = %s", (item["file"],))
        if old and old["sha256"] == digest:
            continue
        db.rows("DELETE FROM documents WHERE workspace IS NULL AND filename = %s", (item["file"],))
        add(None, item["title"], item["file"], item["roles"], data)


def add(workspace, title, filename, roles, data) -> str:
    pages = pdf.page_count(data)
    if pages > config.MAX_PAGES:
        raise pdf.BadPdf("too_many_pages")
    doc = db.row(
        """INSERT INTO documents (workspace, title, filename, sha256, roles, data, pages)
           VALUES (%s, %s, %s, %s, %s, %s, %s) RETURNING id""",
        (workspace, title, filename, hashlib.sha256(data).hexdigest(), list(roles), data, pages))
    wake.set()
    return str(doc["id"])


def process(doc_id, title: str, data: bytes, count: int) -> None:
    db.rows("DELETE FROM chunks WHERE document = %s", (doc_id,))
    pages, ocr = [], 0
    for n in range(1, count + 1):
        db.rows("UPDATE documents SET status = 'reading', done = %s, total = %s WHERE id = %s", (n - 1, count, doc_id))
        page = pdf.read_page(data, n, allow_ocr=ocr < config.MAX_OCR_PAGES)
        ocr += page.ocr
        pages.append(page)
    pdf.drop_running_heads(pages)
    items = pdf.passages(pages)
    if not items:
        raise pdf.BadPdf("no_text")
    db.rows("UPDATE documents SET ocr_pages = %s WHERE id = %s", (ocr, doc_id))
    for i, item in enumerate(items):
        db.rows("UPDATE documents SET status = 'indexing', done = %s, total = %s WHERE id = %s", (i, len(items), doc_id))
        # The title and section travel with the passage: "every 500 hours" means little alone.
        vector = embed.vectors([f"{title}. {item.section}. {item.text}"], "passage")[0]
        words = plain(f"{item.section} {item.text}")
        db.rows(
            """INSERT INTO chunks (document, page, section, text, lines, words, embedding)
               VALUES (%s, %s, %s, %s, %s, to_tsvector('spanish', %s) || to_tsvector('english', %s), %s)""",
            (doc_id, item.page, item.section, item.text,
             Jsonb([{"t": l.text, "b": [round(v, 4) for v in l.box]} for l in item.lines]), words, words, vector))
    db.rows("UPDATE documents SET status = 'ready', done = total WHERE id = %s", (doc_id,))


def run_forever() -> None:
    embed.vectors(["hola"], "query")  # load the model now, so the first visitor does not wait for it
    while True:
        try:
            db.rows("DELETE FROM workspaces WHERE created < now() - make_interval(hours => %s)", (config.WORKSPACE_HOURS,))
            # 'reading' and 'indexing' are picked up again too: the server may have restarted midway.
            doc = db.row("""SELECT id, title, data, pages FROM documents
                            WHERE status IN ('queued', 'reading', 'indexing')
                            ORDER BY workspace IS NOT NULL, created LIMIT 1""")
            if doc is None:
                wake.wait(60)
                wake.clear()
                continue
            try:
                process(doc["id"], doc["title"], doc["data"], doc["pages"])
            except pdf.BadPdf as exc:
                db.rows("UPDATE documents SET status = 'failed', error = %s WHERE id = %s", (str(exc), doc["id"]))
            except Exception:
                log.exception("document %s failed", doc["id"])
                db.rows("UPDATE documents SET status = 'failed', error = 'internal' WHERE id = %s", (doc["id"],))
        except Exception:
            log.exception("worker loop")
            wake.wait(10)
            wake.clear()
