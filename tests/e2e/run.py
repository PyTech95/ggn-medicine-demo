"""Runs the deep browser scenarios. python3 tests/e2e/run.py [dist home meds handover admin prod slow]; no names = all."""
import importlib
import os
import sys
import time
import traceback

from playwright.sync_api import sync_playwright

from lib import PROBLEMS, Server, launch, problem, report, step

ALL = ["dist", "home", "meds", "handover", "admin", "prod", "slow"]

if __name__ == "__main__":
    names = [a for a in sys.argv[1:] if not a.startswith("-")] or ALL
    port = int(os.environ.get("E2E_PORT", "8820"))      # two runs side by side need different ports
    with sync_playwright() as pw:
        br = launch(pw)
        for n in names:
            mod = importlib.import_module("scn_" + n)
            port += 1
            srv = Server(port=port, **getattr(mod, "SERVER", {}))
            if hasattr(mod, "before_start"):       # e.g. the Super Admin password, set the way go-live does it
                mod.before_start(srv)
            srv.start()
            t0 = time.time()
            print(f"== {n}", flush=True)
            try:
                mod.run(srv, br)
            except Exception as e:
                problem("crash", n, f"{type(e).__name__}: {str(e)[:300]}")
                traceback.print_exc()
            finally:
                for a in list(srv.actors):
                    a.close()
                srv.stop()
            print(f"== {n} done in {time.time() - t0:.0f}s, problems so far {len(PROBLEMS)}", flush=True)
        br.close()
    report("deep test")
    sys.exit(1 if PROBLEMS else 0)
