"""Share GTM request spacing across local processes using the same home."""

import sqlite3
import time
from contextlib import closing
from pathlib import Path


def wait_slot(path, clock=time.time, sleep=time.sleep):
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with closing(sqlite3.connect(path, timeout=60)) as db:
        db.execute("CREATE TABLE IF NOT EXISTS pace (id INTEGER PRIMARY KEY, last REAL)")
        while True:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT last FROM pace WHERE id=1").fetchone()
            now = clock()
            delay = row[0] + 4.1 - now if row else 0
            if delay <= 0:
                db.execute("INSERT OR REPLACE INTO pace VALUES(1,?)", (now,))
                db.commit()
                return
            db.rollback()
            if delay > 5:
                raise RuntimeError("Clock changed; verify local GTM quota clock")
            sleep(delay)


def request_builder(*args, **kwargs):
    from googleapiclient.http import HttpRequest

    class Paced(HttpRequest):
        def execute(self, *args, **kwargs):
            wait_slot(Path.home() / ".mkt-measurement-ops" / "gtm-pace.sqlite")
            return super().execute(*args, **kwargs)

    return Paced(*args, **kwargs)
