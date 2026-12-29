import json
import os
import sqlite3
import time
import uuid
from contextlib import contextmanager


def log(event, **fields):
    print(json.dumps(dict(at=time.time(), event=event, **fields)), flush=True)


@contextmanager
def db(write=False):
    conn = sqlite3.connect(os.getenv("DB", "studio.db"), timeout=10)
    conn.row_factory = sqlite3.Row
    try:
        if write:
            conn.execute("BEGIN IMMEDIATE")
        yield conn
        conn.commit()
    finally:
        conn.close()


def init():
    with db() as c:
        c.executescript("""
        PRAGMA journal_mode=WAL;
        CREATE TABLE IF NOT EXISTS jobs(
            id TEXT PRIMARY KEY, owner TEXT, idem TEXT, created REAL,
            state TEXT DEFAULT 'queued', attempt INTEGER DEFAULT 0,
            lease REAL, finished REAL, UNIQUE(owner,idem));
        CREATE INDEX IF NOT EXISTS ready ON jobs(state,created);
        CREATE TABLE IF NOT EXISTS pulse(id INTEGER PRIMARY KEY, beat REAL);
        """)


def submit(owner, key):
    # A queued or running row holds one credit. A successful row spends it.
    with db(True) as c:
        old = c.execute(
            "SELECT id FROM jobs WHERE owner=? AND idem=?", (owner, key)
        ).fetchone()
        if old:
            return old[0]
        used = c.execute(
            "SELECT count(*) FROM jobs WHERE owner=? AND state!='failed'", (owner,)
        ).fetchone()[0]
        if owner == "PROBE":
            c.execute(
                "DELETE FROM jobs WHERE owner='PROBE' AND finished < ?",
                (time.time() - 3600,),
            )
            if c.execute(
                "SELECT 1 FROM jobs WHERE owner='PROBE' AND created>?",
                (time.time() - 40,),
            ).fetchone():
                return None
        elif used >= 100:
            return None
        job = uuid.uuid4().hex
        c.execute(
            "INSERT INTO jobs(id,owner,idem,created) VALUES(?,?,?,?)",
            (job, owner, key, time.time()),
        )
        return job


def claim(preferred=None):
    now = time.time()
    with db(True) as c:
        c.execute(
            "UPDATE jobs SET state='failed',finished=? WHERE state='running' AND lease<? AND attempt>=3",
            (now, now),
        )
        c.execute(
            "UPDATE jobs SET state='queued' WHERE state='running' AND lease<?", (now,)
        )
        c.execute(
            "UPDATE jobs SET state='failed',finished=? WHERE state='queued' AND created<?",
            (now, now - 900),
        )
        return c.execute(
            """UPDATE jobs SET state='running', attempt=attempt+1, lease=?
            WHERE id=(SELECT id FROM jobs WHERE state='queued' AND (? IS NULL OR id=?) ORDER BY created LIMIT 1)
            RETURNING id, attempt""",
            (now + 110, preferred, preferred),
        ).fetchone()


def finish(job, attempt, success):
    state = "done" if success else ("failed" if attempt >= 3 else "queued")
    with db(True) as c:
        changed = c.execute(
            """UPDATE jobs SET state=?,finished=? WHERE id=?
            AND state='running' AND attempt=? AND lease>=?""",
            (
                state,
                None if state == "queued" else time.time(),
                job,
                attempt,
                time.time(),
            ),
        ).rowcount
    log(state if changed else "stale", job=job, attempt=attempt)
