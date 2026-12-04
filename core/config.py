"""Runtime configuration. Everything that changes between demo, staging and production lives here.

Set these as environment variables on the server (Render → Environment). Nothing secret is hard-coded.
"""
import os
from pathlib import Path


def env(key, default=""):
    v = os.environ.get(key)
    return v.strip() if v is not None and v.strip() != "" else default


def flag(key, default=False):
    v = os.environ.get(key)
    if v is None or v.strip() == "":
        return default
    return v.strip().lower() in ("1", "true", "yes", "on")


BASE = Path(__file__).resolve().parent.parent
DATA = Path(env("DATA_DIR", str(BASE / "data")))
UPLOADS = DATA / "uploads"
DATA.mkdir(parents=True, exist_ok=True)
UPLOADS.mkdir(parents=True, exist_ok=True)
DB_PATH = DATA / "ggn.db"

# ---- brand (one place to rename the product)
BRAND = {
    "name": env("BRAND_NAME", "Swansetu"),
    "tagline": env("BRAND_TAGLINE", "Home sample collection and medicine logistics, Gurugram"),
    "city": env("BRAND_CITY", "Gurugram"),
    "company": env("BRAND_COMPANY", "Swansetu Healthcare Logistics"),
    "support_phone": env("SUPPORT_PHONE", "1800-000-0000"),
    "support_email": env("SUPPORT_EMAIL", "support@example.com"),
    "color": env("BRAND_COLOR", "#0E5E6F"),
    "code_prefix": env("CODE_PREFIX", "GGN"),
}

# ---- modes
# DEMO_MODE=1: OTP shown on screen, one-tap demo logins, simulated rider movement, demo helpers, reset button.
# DEMO_MODE=0: production behaviour; OTP only by SMS, no demo shortcuts.
DEMO_MODE = flag("DEMO_MODE", True)
PUBLIC_URL = env("PUBLIC_URL", "").rstrip("/")
SECRET = env("APP_SECRET", "change-me-in-production-" + str(DB_PATH))
SESSION_DAYS = int(env("SESSION_DAYS", "30"))
# Numbers that may log in with TEST_OTP even when DEMO_MODE=0 (for store reviewers and internal testing).
TEST_OTP_PHONES = {p.strip() for p in env("TEST_OTP_PHONES", "").split(",") if p.strip()}
TEST_OTP = env("TEST_OTP", "")

# ---- payment gateway (Razorpay)
RAZORPAY_KEY_ID = env("RAZORPAY_KEY_ID")
RAZORPAY_KEY_SECRET = env("RAZORPAY_KEY_SECRET")
RAZORPAY_WEBHOOK_SECRET = env("RAZORPAY_WEBHOOK_SECRET")
UPI_VPA = env("UPI_VPA")            # e.g. swansetu@icici — makes the UPI QR a real, payable QR
UPI_PAYEE = env("UPI_PAYEE", BRAND["company"])

# ---- SMS (MSG91)
MSG91_AUTH_KEY = env("MSG91_AUTH_KEY")
MSG91_OTP_TEMPLATE = env("MSG91_OTP_TEMPLATE")        # DLT-approved OTP template id
MSG91_FLOW_TEMPLATE = env("MSG91_FLOW_TEMPLATE")      # DLT-approved template for status updates (optional)
MSG91_SENDER = env("MSG91_SENDER", "SWNSTU")

# ---- masked calling (Exotel)
EXOTEL_SID = env("EXOTEL_SID")
EXOTEL_API_KEY = env("EXOTEL_API_KEY")
EXOTEL_API_TOKEN = env("EXOTEL_API_TOKEN")
EXOTEL_CALLER_ID = env("EXOTEL_CALLER_ID")            # the virtual ExoPhone number
EXOTEL_SUBDOMAIN = env("EXOTEL_SUBDOMAIN", "api.exotel.com")

# ---- WhatsApp (Meta Cloud API, optional)
WHATSAPP_TOKEN = env("WHATSAPP_TOKEN")
WHATSAPP_PHONE_ID = env("WHATSAPP_PHONE_ID")
WHATSAPP_TEMPLATE = env("WHATSAPP_TEMPLATE", "booking_update")


def integrations():
    """What is live and what is simulated — shown in Admin → Settings."""
    return {
        "payments": bool(RAZORPAY_KEY_ID and RAZORPAY_KEY_SECRET),
        "upi_qr": bool(UPI_VPA),
        "sms": bool(MSG91_AUTH_KEY and MSG91_OTP_TEMPLATE),
        "calls": bool(EXOTEL_SID and EXOTEL_API_KEY and EXOTEL_API_TOKEN and EXOTEL_CALLER_ID),
        "whatsapp": bool(WHATSAPP_TOKEN and WHATSAPP_PHONE_ID),
        "demo_mode": DEMO_MODE,
    }
