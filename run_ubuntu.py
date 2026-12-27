"""Локальный запуск в Ubuntu 24.04. Поддерживает запуск кнопкой Run в PyCharm."""
import os
import pwd
import subprocess
import sys
import threading
import time
import webbrowser
from pathlib import Path
from urllib.request import urlopen

import uvicorn
from psycopg.conninfo import make_conninfo

BASE = Path(__file__).resolve().parent
BIN = Path("/usr/lib/postgresql/16/bin")
ROOT = Path.home() / ".local/share/tech-uchet"
DATA = ROOT / "pg16"
URL = "http://127.0.0.1:5097/"


def postgres(*args, check=True):
    return subprocess.run([BIN / args[0], *args[1:]], check=check)


def open_page():
    for _ in range(50):
        time.sleep(0.3)
        try:
            with urlopen(URL + "health", timeout=2) as reply:
                if reply.status == 200:
                    webbrowser.open(URL)
                    return
        except OSError:
            continue


def main():
    if os.getuid() == 0:
        sys.exit("Запускайте от обычного пользователя.")
    os.chdir(BASE)
    ROOT.mkdir(mode=0o700, parents=True, exist_ok=True)
    ROOT.chmod(0o700)
    for name in list(os.environ):
        if name.startswith("PG") or name in {
            "ADMIN_PASSWORD", "OPERATOR_PASSWORD", "MASTER_PASSWORD"
        }:
            os.environ.pop(name)
    user = pwd.getpwuid(os.getuid()).pw_name
    if not (DATA / "PG_VERSION").exists():
        postgres("initdb", "-D", DATA, "-U", user, "--encoding=UTF8",
                 "--locale=C", "--auth-local=peer", "--auth-host=reject")
    started = postgres("pg_ctl", "-D", DATA, "status", check=False).returncode != 0
    if started:
        postgres("pg_ctl", "-D", DATA, "-l", ROOT / "postgres.log",
                 "-o", f"-h '' -k '{ROOT}' -p 55450", "-w", "start")
    try:
        os.environ.update(TECH_LOCAL="1", PORT="5097", DATABASE_URL=make_conninfo(
            host=str(ROOT), port=55450, user=user, dbname="postgres"))
        if "--test" in sys.argv:
            subprocess.run([sys.executable, "-m", "unittest", "discover",
                            "-s", "tests", "-v"], check=True)
            return
        print("План предприятия", URL, flush=True)
        threading.Thread(target=open_page, daemon=True).start()
        uvicorn.run("app.main:app", host="127.0.0.1", port=5097)
    finally:
        if started:
            postgres("pg_ctl", "-D", DATA, "-m", "fast", "-w", "stop")


if __name__ == "__main__":
    main()
