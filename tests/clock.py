"""Run the app server at a chosen time of day (tests only).

The suite has rules that depend on the clock: shops are open 09:00–22:00, night delivery charges, lab drop rounds,
trial expiry. `Clock("11:00")` gives the environment for the server process so that it believes it is 11:00 IST
today, and `advance()` moves that clock forward while the server runs."""
import os
import subprocess
import tempfile
import time
from datetime import datetime, timedelta, timezone

IST = timezone(timedelta(hours=5, minutes=30))
HERE = os.path.dirname(os.path.abspath(__file__))


def _shim():
    so = os.path.join(tempfile.gettempdir(), "swansetu-fakeclock.so")
    src = os.path.join(HERE, "fakeclock.c")
    if not os.path.exists(so) or os.path.getmtime(so) < os.path.getmtime(src):
        subprocess.check_call(["gcc", "-shared", "-fPIC", "-O2", "-o", so, src, "-ldl"])
    return so


class Clock:
    def __init__(self, at="11:00", days=0):
        hh, mm = (int(x) for x in at.split(":"))
        real = datetime.now(IST)
        want = real.replace(hour=hh, minute=mm, second=0, microsecond=0) + timedelta(days=days)
        self.offset = (want - real).total_seconds()
        fd, self.file = tempfile.mkstemp(prefix="clock-", suffix=".txt")
        os.close(fd)
        self._write()

    def _write(self):
        tmp = self.file + ".new"
        with open(tmp, "w") as f:
            f.write(f"{self.offset:.3f}")
        os.replace(tmp, self.file)

    def env(self):
        return {"LD_PRELOAD": _shim(), "FAKE_OFFSET_FILE": self.file}

    def advance(self, minutes=0, hours=0, days=0):
        self.offset += minutes * 60 + hours * 3600 + days * 86400
        self._write()

    def set(self, at, days=0):
        """Jump to HH:MM today (+days) on the fake clock."""
        hh, mm = (int(x) for x in at.split(":"))
        cur = self.now()
        want = cur.replace(hour=hh, minute=mm, second=0, microsecond=0) + timedelta(days=days)
        self.offset += (want - cur).total_seconds()
        self._write()

    def now(self):
        return datetime.fromtimestamp(time.time() + self.offset, IST)
