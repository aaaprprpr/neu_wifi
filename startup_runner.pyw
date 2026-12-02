"""Run the campus login at Windows sign-in and save its output locally."""

import os
import traceback
from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime
from pathlib import Path


project_dir = Path(__file__).resolve().parent
os.chdir(project_dir)

with (project_dir / "startup.log").open("a", encoding="utf-8") as log:
    print(f"\n[{datetime.now().isoformat(timespec='seconds')}] Startup login", file=log)
    try:
        with redirect_stdout(log), redirect_stderr(log):
            from campus_login import campus_login, sync_autostart

            if sync_autostart():
                campus_login()
            else:
                print("Auto start disabled")
    except Exception:
        traceback.print_exc(file=log)
    log.flush()
