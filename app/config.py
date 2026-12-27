import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATABASE_URL = os.environ.get("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/rag")
MODEL_DIR = Path(os.environ.get("MODEL_DIR", ROOT / "model"))
SEED_DIR = ROOT / "seed"
STATIC_DIR = ROOT / "app" / "static"

# Without a key the service still finds and shows the exact passage; it just does not write prose.
LLM_KEY = os.environ.get("ANTHROPIC_API_KEY", "").strip()
LLM_MODEL = os.environ.get("LLM_MODEL", "claude-opus-5-6")
LLM_EFFORT = os.environ.get("LLM_EFFORT", "low")
LLM_PRICE_IN = float(os.environ.get("LLM_PRICE_IN", "4"))    # USD per million tokens
LLM_PRICE_OUT = float(os.environ.get("LLM_PRICE_OUT", "20"))
LLM_ANSWERS_PER_DAY = int(os.environ.get("LLM_ANSWERS_PER_DAY", "100"))

COOKIE_SECURE = os.environ.get("COOKIE_SECURE", "1") == "1"
MAX_PDF_BYTES = 10 * 1024 * 1024
MAX_PAGES = 60
MAX_OCR_PAGES = 6
MAX_DOCS_PER_WORKSPACE = 5
WORKSPACE_HOURS = 24
ROLES = ("planta", "rrhh")
