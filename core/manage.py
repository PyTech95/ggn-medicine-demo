"""Server commands for going live and looking after logins. Run on the server with the app's settings loaded:

    sudo -u swansetu ENV_FILE=/var/www/swansetu/.env bash -c 'cd /var/www/swansetu && .venv/bin/python -m core.manage <command>'

Commands
    admin --name N --phone P [--email E]   make or update the Super Admin, then ask for its password (typed, hidden)
    password --phone P                     set a new password for a staff, partner or rider login (typed, hidden)
    reviewer --phone P [--name N]          make the patient account that app store reviewers log in with (TEST_OTP)
    test-email --to E                      send a test email with the SMTP settings
    status                                 mode, email/SMS state and counts
"""
import argparse
import getpass
import os
import sys


def _load_env_file():
    """Read the server's .env (systemd style KEY=VALUE lines) before the settings load. Values may hold spaces."""
    path = os.environ.get("ENV_FILE")
    if not path or not os.path.exists(path):
        return
    for line in open(path, encoding="utf-8"):
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        v = v.strip()
        if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
            v = v[1:-1]
        os.environ.setdefault(k.strip(), v)


_load_env_file()

from . import config as C  # noqa: E402  (settings read the environment loaded above)
from .seed import seed  # noqa: E402
from .db import q, x, now  # noqa: E402


def _phone(p):
    d = "".join(ch for ch in str(p or "") if ch.isdigit())[-10:]
    if len(d) != 10 or d[0] not in "6789":
        sys.exit("Enter a valid 10-digit mobile number")
    return d


def _ask_password():
    for _ in range(3):
        pw = getpass.getpass("New password (8 or more characters, not shown): ")
        if len(pw) < 8:
            print("Too short. Use 8 or more characters.")
            continue
        if getpass.getpass("Type it again: ") != pw:
            print("The two do not match. Try again.")
            continue
        return pw
    sys.exit("Password not set.")


def _set_password(uid):
    from .v5 import hash_pw
    x("UPDATE users SET password_hash=? WHERE id=?", (hash_pw(_ask_password()), uid))


def cmd_admin(a):
    ph = _phone(a.phone)
    email = (a.email or "").strip().lower()
    if email:
        other = q("SELECT id, phone FROM users WHERE lower(email)=? AND deleted=0", (email,), one=True)
        if other and other["phone"] != ph:
            sys.exit(f"Another account already uses {email}")
    u = q("SELECT * FROM users WHERE phone=?", (ph,), one=True)
    if u and u["role"] != "admin":
        sys.exit(f"{ph} already belongs to a {u['role']} account. Use another number for the Super Admin.")
    if u:
        x("UPDATE users SET name=?, email=?, staff_role='super', title='Super Admin', active=1, deleted=0 WHERE id=?",
          (a.name, email or u["email"], u["id"]))
        uid = u["id"]
    else:
        uid = x("INSERT INTO users(role,name,phone,email,title,staff_role,created) "
                "VALUES('admin',?,?,?,'Super Admin','super',?)", (a.name, ph, email, now()))
    print(f"Super Admin: {a.name} · User ID {ph}{' or ' + email if email else ''}")
    _set_password(uid)
    print(f"Password saved. Log in at {C.PUBLIC_URL or ''}/admin")


def cmd_password(a):
    ph = _phone(a.phone)
    u = q("SELECT * FROM users WHERE phone=? AND deleted=0", (ph,), one=True)
    if not u:
        sys.exit(f"No account with {ph}")
    if u["role"] == "patient":
        sys.exit("Patients log in with a one-time code; they do not have passwords.")
    print(f"{u['name']} ({u['role']})")
    _set_password(u["id"])
    print("Password saved.")


def cmd_reviewer(a):
    ph = _phone(a.phone)
    if ph not in C.TEST_OTP_PHONES or not C.TEST_OTP:
        print(f"Note: add {ph} to TEST_OTP_PHONES and set TEST_OTP in .env, then restart, so the reviewer can log in.")
    u = q("SELECT * FROM users WHERE phone=?", (ph,), one=True)
    if u:
        if u["role"] != "patient":
            sys.exit(f"{ph} already belongs to a {u['role']} account")
        print(f"Reviewer account already there: {u['name']} · {ph}")
        return
    uid = x("INSERT INTO users(role,name,phone,email,title,created) VALUES('patient',?,?,'','Patient',?)",
            (a.name, ph, now()))
    x("INSERT INTO members(user_id,name,relation,age) VALUES(?,?,'Self',NULL)", (uid, a.name))
    print(f"Reviewer account made: {a.name} · {ph}")


def cmd_test_email(a):
    from . import mailer
    if not mailer.live():
        sys.exit("Email is not set up: fill SMTP_HOST, SMTP_USER, SMTP_PASS and MAIL_FROM in .env")
    try:
        mailer.send(a.to, f"{C.BRAND['name']} email test", "Email works",
                    mailer.para(f"This is a test from {C.PUBLIC_URL or C.BRAND['name']}. Login codes and booking "
                                "updates will come from this address."), "test", sync=True)
    except Exception as e:   # noqa: BLE001 - show the SMTP error as it is
        sys.exit(f"Sending failed: {e}\nCheck SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASS and MAIL_FROM in .env.")
    print(f"Sent to {a.to}. Check the inbox (and spam).")


def cmd_status(a):
    i = C.integrations()
    print(f"Mode: {'DEMO' if C.DEMO_MODE else 'PRODUCTION'} · OTP on screen: {'yes' if C.SHOW_DUMMY_OTP else 'no'}")
    print(f"Email: {'on' if i['email'] else 'off'} · SMS: {'on' if i['sms'] else 'off'} · "
          f"Payments: {'on' if i['payments'] else 'off'} · UPI QR: {'on' if i['upi_qr'] else 'off'}")
    for role in ("admin", "patient", "rider", "lab", "clinic", "distributor"):
        n = q("SELECT COUNT(*) AS n FROM users WHERE role=? AND deleted=0", (role,), one=True)["n"]
        print(f"  {role}: {n}")
    print(f"  labs: {q('SELECT COUNT(*) AS n FROM labs', one=True)['n']} · "
          f"bookings: {q('SELECT COUNT(*) AS n FROM bookings', one=True)['n']}")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m core.manage", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("admin"); s.add_argument("--name", required=True); s.add_argument("--phone", required=True)
    s.add_argument("--email", default="")
    s = sub.add_parser("password"); s.add_argument("--phone", required=True)
    s = sub.add_parser("reviewer"); s.add_argument("--phone", required=True); s.add_argument("--name", default="App Review")
    s = sub.add_parser("test-email"); s.add_argument("--to", required=True)
    sub.add_parser("status")
    a = ap.parse_args(argv)
    seed()
    {"admin": cmd_admin, "password": cmd_password, "reviewer": cmd_reviewer, "test-email": cmd_test_email,
     "status": cmd_status}[a.cmd](a)


if __name__ == "__main__":
    main()
