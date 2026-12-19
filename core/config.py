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
PUBLIC_URL = env("PUBLIC_URL", "").rstrip("/")         # e.g. https://swansetu.in — used in emails and links
# Show the login OTP on screen ("dummy SMS"). On by default in the demo; keep it off in production.
SHOW_DUMMY_OTP = flag("SHOW_DUMMY_OTP", DEMO_MODE)
# First Super Admin, created on start-up if no admin has this mobile number yet (production bootstrap).
ADMIN_PHONE = env("ADMIN_PHONE")
ADMIN_EMAIL = env("ADMIN_EMAIL").lower()
ADMIN_NAME = env("ADMIN_NAME", "Super Admin")
# Load the sample labs, tests and packages when the database is empty in production (edit them in Admin later).
SEED_CATALOG = flag("SEED_CATALOG", True)
SECRET = env("APP_SECRET", "change-me-in-production-" + str(DB_PATH))
SESSION_DAYS = int(env("SESSION_DAYS", "30"))
# Numbers that may log in with TEST_OTP even when DEMO_MODE=0 (for store reviewers and internal testing).
TEST_OTP_PHONES = {p.strip() for p in env("TEST_OTP_PHONES", "").split(",") if p.strip()}
TEST_OTP = env("TEST_OTP", "")

# ---- store pages (invite links open these)
ANDROID_PACKAGE = env("ANDROID_PACKAGE", "com.pytechdigital.swansetu")
IOS_APP_ID = env("IOS_APP_ID", "6846518366")

# ---- in-app calls: a TURN relay (coturn with use-auth-secret) helps calls through mobile networks
TURN_URLS = [u.strip() for u in env("TURN_URLS", "").split(",") if u.strip()]   # e.g. turn:swansetu.com:3478
TURN_SECRET = env("TURN_SECRET")
STUN_URLS = [u.strip() for u in env("STUN_URLS", "stun:stun.l.google.com:19302,stun:stun1.l.google.com:19302").split(",") if u.strip()]

# ---- payment gateway (Razorpay)
RAZORPAY_KEY_ID = env("RAZORPAY_KEY_ID")
RAZORPAY_KEY_SECRET = env("RAZORPAY_KEY_SECRET")
RAZORPAY_WEBHOOK_SECRET = env("RAZORPAY_WEBHOOK_SECRET")
UPI_VPA = env("UPI_VPA")            # e.g. swansetu@icici — makes the UPI QR a real, payable QR
UPI_PAYEE = env("UPI_PAYEE", BRAND["company"])

# ---- email (any SMTP server: Google Workspace, Microsoft 365, GoDaddy, Zoho, Brevo, Amazon SES ...)
SMTP_HOST = env("SMTP_HOST")
SMTP_PORT = int(env("SMTP_PORT", "587"))
SMTP_USER = env("SMTP_USER")
SMTP_PASS = env("SMTP_PASS")
SMTP_SECURITY = env("SMTP_SECURITY", "ssl" if SMTP_PORT == 465 else "starttls").lower()  # starttls | ssl | none
MAIL_FROM = env("MAIL_FROM", SMTP_USER)                  # e.g. "Swansetu <no-reply@swansetu.in>"
MAIL_REPLY_TO = env("MAIL_REPLY_TO", BRAND["support_email"])
ADMIN_EMAILS = [e.strip().lower() for e in env("ADMIN_EMAILS", "").split(",") if e.strip()]  # ops alerts

# ---- SMS (MSG91). SMS stays dummy (logged only) unless SMS_LIVE=1 and the DLT templates are approved.
SMS_LIVE = flag("SMS_LIVE", False)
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
        "sms": bool(SMS_LIVE and MSG91_AUTH_KEY and MSG91_OTP_TEMPLATE),
        "email": bool(SMTP_HOST and MAIL_FROM),
        "calls": bool(EXOTEL_SID and EXOTEL_API_KEY and EXOTEL_API_TOKEN and EXOTEL_CALLER_ID),
        "whatsapp": bool(WHATSAPP_TOKEN and WHATSAPP_PHONE_ID),
        "demo_mode": DEMO_MODE,
        "dummy_otp": SHOW_DUMMY_OTP,
    }
