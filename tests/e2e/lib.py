"""Browser end-to-end helpers: a private server on a test clock, and one browser "actor" per person.

Every actor records what a user would notice as broken: JavaScript errors, console errors, failed API calls
(5xx always; 4xx unless the step expects one), and junk text on screen such as "undefined" or "NaN".

    python3 tests/e2e/run.py            # everything
    python3 tests/e2e/run.py lab meds   # only some scenarios
"""
import json
import os
import re
import subprocess
import sys
import tempfile
import time

import requests

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tests"))
from clock import Clock  # noqa: E402

CHROME = os.environ.get("CHROME", "/usr/bin/google-chrome")
TILE = os.path.join(HERE, "tile.png")
PHOTO = os.path.join(HERE, "photo.jpg")
PROBLEMS = []          # every problem found, in order
STEP = {"name": ""}    # the step being run, for the report
JUNK = re.compile(r"\b(undefined|NaN|Invalid Date)\b|\[object Object\]|(?<![\w/.-])null(?![\w/.-])")


def step(name):
    STEP["name"] = name
    print(f"  · {name}", flush=True)


def problem(kind, who, text):
    p = {"kind": kind, "who": who, "step": STEP["name"], "text": str(text)[:500]}
    if p not in PROBLEMS:
        PROBLEMS.append(p)
        print(f"    !! [{kind}] {who}: {p['text'][:300]}", flush=True)


class Server:
    def __init__(self, port=8801, demo=True, at="11:00", env=None):
        self.port, self.demo = port, demo
        self.B = f"http://127.0.0.1:{port}"
        self.clock = Clock(at)
        self.data = tempfile.mkdtemp(prefix="e2e-")
        self.env = dict(os.environ, DATA_DIR=self.data, DEMO_MODE="1" if demo else "0", APP_SECRET="e2e-secret",
                        PUBLIC_URL=self.B, **self.clock.env())
        self.env.update(env or {})
        self.log = os.path.join(self.data, "server.log")
        self.p = None
        self.toks = {}
        self.actors = []

    def start(self):
        self.p = subprocess.Popen([sys.executable, "-m", "uvicorn", "app:app", "--port", str(self.port)], cwd=ROOT,
                                  env=self.env, stdout=open(self.log, "w"), stderr=subprocess.STDOUT)
        for _ in range(100):
            try:
                if requests.get(self.B + "/healthz", timeout=1).ok:
                    return self
            except requests.RequestException:
                time.sleep(0.2)
        raise RuntimeError("server did not start: " + open(self.log).read()[-2000:])

    def stop(self):
        if self.p:
            self.p.terminate()
            try:
                self.p.wait(5)
            except subprocess.TimeoutExpired:
                self.p.kill()
        errs = [l for l in open(self.log).read().splitlines() if "Traceback" in l or "Error" in l and "INFO" not in l]
        for l in errs[:20]:
            problem("server-log", "server", l)

    def manage(self, *args, stdin=""):
        return subprocess.run([sys.executable, "-m", "core.manage", *args], cwd=ROOT, env=self.env, input=stdin,
                              text=True, capture_output=True)

    # ---- API as a given phone (demo mode: one-tap login or the OTP shown on screen)
    def tok(self, phone):
        if phone not in self.toks:
            acc = requests.get(self.B + "/api/demo/accounts").json() if self.demo else []
            u = next((a for a in acc if a["phone"] == phone), None)
            if u:
                self.toks[phone] = requests.post(self.B + "/api/auth/demo-login", json={"user_id": u["id"]}).json()["token"]
            else:
                d = requests.post(self.B + "/api/auth/request-otp", json={"phone": phone}).json()
                otp = d.get("demo_otp")
                r = requests.post(self.B + "/api/auth/verify-otp", json={"phone": phone, "otp": otp, "name": "Test " + phone[-4:]})
                self.toks[phone] = r.json()["token"]
        return self.toks[phone]

    def api(self, method, path, phone=None, ok=True, token=None, **kw):
        h = {}
        if token or phone:
            h["Authorization"] = "Bearer " + (token or self.tok(phone))
        r = requests.request(method, self.B + path, headers=h, timeout=20, **kw)
        if ok and r.status_code >= 400:
            problem("api", phone or "anon", f"{method} {path} → {r.status_code} {r.text[:300]}")
        if r.status_code >= 500:
            problem("api-500", phone or "anon", f"{method} {path} → {r.status_code} {r.text[:300]}")
        try:
            return r.json()
        except ValueError:
            return r.text

    def advance(self, minutes=0, hours=0, days=0, settle=2.6):
        """Move the server's clock forward and let its 2-second loop run once; browsers follow."""
        self.clock.advance(minutes=minutes, hours=hours, days=days)
        for a in self.actors:
            a.sync_clock()
        time.sleep(settle)

    def sql(self, query, args=()):
        import sqlite3
        c = sqlite3.connect(os.path.join(self.data, "ggn.db"), timeout=10)
        c.row_factory = sqlite3.Row
        try:
            rows = [dict(r) for r in c.execute(query, args).fetchall()]
            c.commit()
            return rows
        finally:
            c.close()


CLOCK_JS = """(() => { const RD = Date; let off = %d;
  Object.defineProperty(window, '__clockOff', { get() { return off; }, set(v) { off = v; } });
  function D(...a) { if (!(this instanceof D)) return new RD(RD.now() + off).toString(); return a.length ? new RD(...a) : new RD(RD.now() + off); }
  D.prototype = RD.prototype; D.now = () => RD.now() + off; D.parse = RD.parse; D.UTC = RD.UTC; window.Date = D; })();"""


class Actor:
    """One person with their own browser: a phone-sized screen, or a desktop for panels."""

    def __init__(self, srv, browser, name, phone=None, desk=False, at=(28.4595, 77.0266), url=None, login=True,
                 expect_4xx=False, grant_geo=True):
        self.srv, self.name, self.phone, self.desk = srv, name, phone, desk
        self.expect_4xx = expect_4xx      # set True around steps that are meant to be refused
        kw = dict(viewport={"width": 1366, "height": 820}) if desk else \
            dict(viewport={"width": 390, "height": 780}, has_touch=True, is_mobile=True, device_scale_factor=2)
        self.c = browser.new_context(geolocation={"latitude": at[0], "longitude": at[1], "accuracy": 12},
                                     permissions=["geolocation", "microphone", "camera"] if grant_geo else [],
                                     timezone_id="Asia/Kolkata", locale="en-IN", **kw)
        self.c.add_init_script(CLOCK_JS % int(srv.clock.offset * 1000))
        self.c.add_init_script("try{localStorage.setItem('ggn_loc_asked','1')}catch(e){}")
        self.c.route("**/tile.openstreetmap.org/**", lambda r: r.fulfill(path=TILE, content_type="image/png"))
        self.c.route(re.compile(r"https://(accounts\.google|.*gvt1|.*googleapis)\.com/.*"), lambda r: r.abort())
        self.p = self.c.new_page()
        self.p.set_default_timeout(7000)
        self.p.on("pageerror", lambda e: problem("js-error", self.name, f"{e} @ {self.p.url.split('#')[-1]}"))
        self.p.on("console", self._console)
        self.p.on("response", self._response)
        self.p.on("dialog", lambda d: d.accept())
        srv.actors.append(self)
        self.p.goto(srv.B + (url or ("/app#/" if desk else "/app?app=all#/")))
        self.p.wait_for_timeout(900)
        if phone and login:
            self.login(phone)

    def _console(self, m):
        if m.type == "error":
            t = m.text
            if "Failed to load resource" in t or "net::ERR" in t or "favicon" in t:
                return     # the failed request itself is reported by _response
            problem("console-error", self.name, t)

    def _response(self, r):
        s = r.status
        u = r.url.replace(self.srv.B, "")
        if s >= 500 or (s in (404, 405) and "/api/" in u):
            problem("http-" + str(s), self.name, f"{r.request.method} {u}")
        elif s >= 400 and "/api/" in u and not self.expect_4xx:
            try:
                body = r.text()[:200]
            except Exception:
                body = ""
            problem("http-4xx", self.name, f"{r.request.method} {u} → {s} {body}")

    def sync_clock(self):
        try:
            self.p.evaluate("v => { window.__clockOff = v; }", int(self.srv.clock.offset * 1000))
        except Exception:
            pass

    # ---- moving around
    def login(self, phone):
        """One-tap demo login where the account has one; any other account signs in with its own session, as it
        would after typing its ID and password or OTP."""
        self.phone = phone
        demo = self.srv.demo and any(a["phone"] == phone for a in requests.get(self.srv.B + "/api/demo/accounts").json())
        if demo:
            self.p.evaluate(f"demoLogin('{phone}')")
        else:
            tok = self.srv.tok(phone)
            me = requests.get(self.srv.B + "/api/me", headers={"Authorization": "Bearer " + tok}).json()
            self.p.evaluate("([t, u]) => { setSession(t, u.user || u); location.hash = HOME[(u.user || u).role]; }", [tok, me])
        self.p.wait_for_timeout(1600)

    def go(self, h, wait=1500):
        # the same address again means "reload this screen", as a person would by tapping its tab
        self.p.evaluate("h => { if (location.hash === h) route(); else location.hash = h; }", h)
        self.p.wait_for_timeout(wait)
        return self

    def refused(self, fn):
        """Run a step the app is expected to refuse (a 4xx with a message); returns the message shown."""
        self.expect_4xx = True
        try:
            fn()
        finally:
            self.p.wait_for_timeout(250)
            self.expect_4xx = False
        return self.toast()

    def wait(self, ms=1000):
        self.p.wait_for_timeout(ms)
        return self

    def js(self, code, arg=None):
        return self.p.evaluate(code, arg)

    def text(self, sel="body"):
        try:
            return self.p.inner_text(sel)
        except Exception:
            return ""

    def has(self, text_or_sel):
        """True if a visible element with this text (or CSS selector starting with # . [ ) is on screen."""
        sel = text_or_sel if text_or_sel[:1] in "#.[" or ">>" in text_or_sel or ":has" in text_or_sel else f"text={text_or_sel}"
        try:
            loc = self.p.locator(sel)
            return any(loc.nth(i).is_visible() for i in range(min(loc.count(), 8)))
        except Exception:
            return False

    def wait_for(self, text_or_sel, secs=12):
        t = time.time()
        while time.time() - t < secs:
            if self.has(text_or_sel):
                return True
            self.p.wait_for_timeout(350)
        problem("missing", self.name, f"expected on screen: {text_or_sel!r} @ {self.p.url.split('#')[-1]} · saw: "
                + " | ".join(self.text().split("\n")[:14])[:300])
        return False

    def _loc(self, sel):
        if sel[:1] not in "#.[" and ">>" not in sel and ":has" not in sel and "=" not in sel[:6]:
            sel = f"text={sel}"
        loc = self.p.locator(sel)
        n = loc.count()
        for i in range(min(n, 10)):
            if loc.nth(i).is_visible():
                return loc.nth(i)
        return loc.first

    def click(self, sel, wait=900, must=True):
        try:
            l = self._loc(sel)
            l.scroll_into_view_if_needed(timeout=4000)
            l.click(timeout=5000)
            self.p.wait_for_timeout(wait)
            return True
        except Exception as e:
            if must:
                problem("cannot-click", self.name, f"{sel!r}: {str(e).splitlines()[0][:160]} @ {self.p.url.split('#')[-1]}"
                        f" · saw: " + " | ".join(self.text().split("\n")[:14])[:300])
            return False

    def fill(self, sel, value, must=True):
        try:
            l = self._loc(sel)
            l.scroll_into_view_if_needed(timeout=4000)
            l.fill(str(value), timeout=5000)
            return True
        except Exception as e:
            if must:
                problem("cannot-fill", self.name, f"{sel!r}: {str(e).splitlines()[0][:160]} @ {self.p.url.split('#')[-1]}")
            return False

    def upload(self, sel, path=PHOTO):
        try:
            self.p.set_input_files(sel, path)
            self.p.wait_for_timeout(400)
            return True
        except Exception as e:
            problem("cannot-upload", self.name, f"{sel!r}: {str(e).splitlines()[0][:160]}")
            return False

    def toast(self):
        return self.text("#toast").strip()

    def check_screen(self, label=""):
        """Junk on screen: 'undefined', 'NaN', '[object Object]', 'null', 'Invalid Date'."""
        t = self.text()
        for m in JUNK.finditer(t):
            a = max(0, m.start() - 60)
            problem("junk-text", self.name, f"{label or self.p.url.split('#')[-1]}: …{t[a:m.end() + 40]!r}")
            break
        return t

    def shot(self, name):
        d = os.path.join(tempfile.gettempdir(), "e2e-shots")
        os.makedirs(d, exist_ok=True)
        f = os.path.join(d, f"{name}.png")
        try:
            self.p.screenshot(path=f)
        except Exception:
            pass
        return f

    def close(self):
        try:
            self.c.close()
        except Exception:
            pass
        if self in self.srv.actors:
            self.srv.actors.remove(self)


def expect(cond, who, what):
    if not cond:
        problem("wrong", who, what)
    return bool(cond)


def report(title=""):
    print("\n==== " + (title or "problems") + f": {len(PROBLEMS)}")
    for p in PROBLEMS:
        print(f"[{p['kind']}] {p['who']} · {p['step']} · {p['text']}")
    return PROBLEMS


def launch(pw):
    return pw.chromium.launch(executable_path=CHROME, args=["--no-sandbox", "--use-fake-ui-for-media-stream",
                                                            "--use-fake-device-for-media-stream"])
