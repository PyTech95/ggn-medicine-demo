"""Email: login codes, booking updates, reports, receipts, medicine orders, support and partner alerts.

Works with any SMTP server (Google Workspace, Microsoft 365, GoDaddy, Zoho, Brevo, Amazon SES ...). Set SMTP_HOST,
SMTP_PORT, SMTP_USER, SMTP_PASS and MAIL_FROM on the server. Without them every email is still rendered and kept in
the mail log (Admin → Settings → Messages), marked "simulated", so the templates can be checked before going live.

Emails are sent from a background thread so a slow mail server never delays the app.
"""
import html
import queue
import re
import smtplib
import ssl
import threading
from email.message import EmailMessage
from email.utils import formataddr, make_msgid, parseaddr

from . import config as C
from .db import now, q, x

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[a-z]{2,}$", re.I)
_Q: "queue.Queue" = queue.Queue()
_worker = None
_wlock = threading.Lock()


def valid(addr):
    return bool(addr and EMAIL_RE.match(addr.strip()))


def live():
    return C.integrations()["email"]


def _abs(path):
    if not path:
        return ""
    if path.startswith("http"):
        return path
    return (C.PUBLIC_URL or "") + path


# ------------------------------------------------------------------ templates (email-safe tables, inline styles)
TEAL, GREEN, INK, MUTED, LINE = "#0E5E6F", "#15936B", "#10262B", "#5B6F74", "#E1E9EB"


def esc(s):
    return html.escape(str(s if s is not None else ""))


def para(text, muted=False, small=False):
    return (f'<p style="margin:0 0 14px;font-size:{13 if small else 15}px;line-height:1.55;'
            f'color:{MUTED if muted else INK}">{text}</p>')


def button(label, url):
    if not url:
        return ""
    return (f'<table role="presentation" cellpadding="0" cellspacing="0" style="margin:6px 0 18px"><tr>'
            f'<td style="background:{TEAL};border-radius:10px"><a href="{esc(_abs(url))}" '
            f'style="display:inline-block;padding:12px 22px;color:#fff;font-weight:700;font-size:15px;'
            f'text-decoration:none">{esc(label)}</a></td></tr></table>')


def rows(pairs):
    tr = "".join(f'<tr><td style="padding:8px 0;color:{MUTED};font-size:13px;width:38%;vertical-align:top;'
                 f'border-bottom:1px solid {LINE}">{esc(k)}</td><td style="padding:8px 0;font-size:14px;color:{INK};'
                 f'border-bottom:1px solid {LINE}">{v}</td></tr>' for k, v in pairs if v not in (None, ""))
    return f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="margin:4px 0 18px">{tr}</table>'


def code_box(code):
    return (f'<div style="margin:8px 0 18px;padding:14px 0;text-align:center;background:#EEF6F7;border-radius:12px;'
            f'font-size:30px;letter-spacing:8px;font-weight:800;color:{TEAL}">{esc(code)}</div>')


def layout(title, body, preheader=""):
    B = C.BRAND
    site = C.PUBLIC_URL or ""
    foot_links = (f'<a href="{site}/privacy" style="color:{MUTED}">Privacy</a> · '
                  f'<a href="{site}/terms" style="color:{MUTED}">Terms</a> · ') if site else ""
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport"
content="width=device-width,initial-scale=1"><title>{esc(title)}</title></head>
<body style="margin:0;padding:0;background:#F1F5F6;font-family:Arial,Helvetica,sans-serif">
<span style="display:none;max-height:0;overflow:hidden;opacity:0">{esc(preheader)}</span>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#F1F5F6"><tr><td align="center"
 style="padding:24px 12px">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:580px">
<tr><td style="padding:0 4px 14px"><table role="presentation" cellpadding="0" cellspacing="0"><tr>
{(f'<td><img src="{site}/static/brand/logo-email.png" width="120" height="71" alt="{esc(B["name"])}" '
   f'style="display:block;border:0"></td>') if site else
  (f'<td style="width:34px;height:34px;background:{TEAL};border-radius:9px;text-align:center;color:#fff;font-weight:800;'
   f'font-size:18px">+</td><td style="padding-left:10px;font-size:18px;font-weight:800;color:{INK}">{esc(B["name"])}</td>')}
</tr></table></td></tr>
<tr><td style="background:#fff;border-radius:16px;padding:28px 26px;border:1px solid {LINE}">
<h1 style="margin:0 0 14px;font-size:21px;line-height:1.3;color:{INK}">{esc(title)}</h1>
{body}
</td></tr>
<tr><td style="padding:16px 6px;font-size:12px;line-height:1.6;color:{MUTED}">
{esc(B['company'])} · {esc(B['city'])}<br>
Help: {esc(B['support_phone'])} · <a href="mailto:{esc(B['support_email'])}" style="color:{MUTED}">{esc(B['support_email'])}</a><br>
{foot_links}You receive this email because of a booking or account with {esc(B['name'])}.
</td></tr></table></td></tr></table></body></html>"""


def _text(html_body):
    t = re.sub(r"<(br|/p|/tr|/h1|/div)[^>]*>", "\n", html_body, flags=re.I)
    t = re.sub(r'<a [^>]*href="([^"]+)"[^>]*>(.*?)</a>', r"\2 (\1)", t, flags=re.I | re.S)
    t = re.sub(r"<[^>]+>", " ", t)
    t = html.unescape(t)
    t = re.sub(r"[ \t]+", " ", t)
    return re.sub(r"\n\s*\n+", "\n\n", t).strip()


# ------------------------------------------------------------------ sending
def _log(to, subject, kind, body_html, status, error=""):
    x("INSERT INTO mail_log(ts,to_addr,subject,kind,html,status,error) VALUES(?,?,?,?,?,?,?)",
      (now(), to, subject[:200], kind, body_html, status, str(error)[:300]))
    # keep the log small: the newest 400 emails
    x("DELETE FROM mail_log WHERE id NOT IN (SELECT id FROM mail_log ORDER BY id DESC LIMIT 400)")


def _deliver(to, subject, body_html, reply_to=None):
    msg = EmailMessage()
    name, addr = parseaddr(C.MAIL_FROM)
    msg["From"] = formataddr((name or C.BRAND["name"], addr or C.MAIL_FROM))
    msg["To"] = to
    msg["Subject"] = subject
    msg["Message-ID"] = make_msgid(domain=(addr or "mail").split("@")[-1])
    if reply_to or C.MAIL_REPLY_TO:
        msg["Reply-To"] = reply_to or C.MAIL_REPLY_TO
    msg.set_content(_text(body_html))
    msg.add_alternative(body_html, subtype="html")
    ctx = ssl.create_default_context()
    if C.SMTP_SECURITY == "ssl":
        srv = smtplib.SMTP_SSL(C.SMTP_HOST, C.SMTP_PORT, timeout=20, context=ctx)
    else:
        srv = smtplib.SMTP(C.SMTP_HOST, C.SMTP_PORT, timeout=20)
    try:
        srv.ehlo()
        if C.SMTP_SECURITY == "starttls":
            srv.starttls(context=ctx)
            srv.ehlo()
        if C.SMTP_USER and C.SMTP_PASS:
            srv.login(C.SMTP_USER, C.SMTP_PASS)
        srv.send_message(msg)
    finally:
        try:
            srv.quit()
        except Exception:
            pass


def _run():
    while True:
        job = _Q.get()
        try:
            _deliver(*job[:4])
            _log(job[0], job[1], job[4], job[2], "sent")
        except Exception as e:  # wrong password, server down ... logged for Admin
            _log(job[0], job[1], job[4], job[2], "failed", repr(e))
        finally:
            _Q.task_done()


def _ensure_worker():
    global _worker
    with _wlock:
        if _worker is None or not _worker.is_alive():
            _worker = threading.Thread(target=_run, name="mailer", daemon=True)
            _worker.start()


def send(to, subject, title, body, kind="update", preheader="", reply_to=None, sync=False):
    """Render and send one email. Returns True when queued/sent, False when simulated or skipped."""
    to = (to or "").strip().lower()
    if not valid(to):
        return False
    page = layout(title, body, preheader or title)
    if not live():
        _log(to, subject, kind, page, "simulated")
        return False
    if to.rsplit("@", 1)[-1] in ("example.com", "example.in", "example.org", "example.net"):
        _log(to, subject, kind, page, "skipped", "Sample address (demo data), not sent")
        return False
    if sync:
        try:
            _deliver(to, subject, page, reply_to)
            _log(to, subject, kind, page, "sent")
            return True
        except Exception as e:
            _log(to, subject, kind, page, "failed", repr(e))
            raise
    _ensure_worker()
    _Q.put((to, subject, page, reply_to, kind))
    return True


def to_admins(subject, title, body, kind="admin"):
    addrs = set(C.ADMIN_EMAILS)
    if C.ADMIN_EMAIL:
        addrs.add(C.ADMIN_EMAIL)
    for r in q("SELECT email FROM users WHERE role='admin' AND active=1 AND staff_role IN ('super','ops') "
               "AND email!=''"):
        addrs.add(r["email"].lower())
    for a in addrs:
        send(a, subject, title, body, kind)


# ------------------------------------------------------------------ ready-made emails
def otp(to, code, name=None, purpose="login"):
    B = C.BRAND
    what = {"login": f"log in to {B['name']}", "verify": "confirm this email address",
            "signup": f"create your {B['name']} account"}.get(purpose, "continue")
    body = (para(f"Hello{(' ' + esc(name.split(' ')[0])) if name else ''}, use this code to {what}:")
            + code_box(code)
            + para("It works for 5 minutes. Our team will never ask you for this code. If you did not ask for it, "
                   "you can ignore this email.", muted=True, small=True))
    return send(to, f"{code} is your {B['name']} code", "Your one-time code", body, "otp",
                preheader=f"{code} is your code. It works for 5 minutes.")


def generic(to, title, text, link="", label="Open the app"):
    body = para(esc(text)) + (button(label, app_link(link)) if link else "")
    return send(to, f"{C.BRAND['name']}: {title}", title, body, "update")


def app_link(hash_link):
    """In-app links are hashes (#/p/b/12); in an email they open the web app."""
    if not hash_link:
        return "/app"
    if hash_link.startswith("#"):
        return "/app" + hash_link
    return hash_link
