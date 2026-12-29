import os
import secrets
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

for name in ("ALICE", "BOB", "OPS"):
    os.environ[name] = secrets.token_hex(24)

import app
from store import claim, db, finish, init, submit


def auth(name):
    return {"Authorization": "Bearer " + os.environ[name]}


class Studio(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        os.environ["DB"] = tmp.name + "/jobs.db"
        init()
        app.limits.clear()
        app.events.clear()
        self.client = app.app.test_client()

    def test_roles(self):
        headers = dict(auth("ALICE"), **{"Idempotency-Key": "fictional_1"})
        r = self.client.post("/api/generate", headers=headers)
        self.assertEqual(r.status_code, 202)
        path = "/api/jobs/" + r.json["id"]
        for who, expected in [("ALICE", 200), ("BOB", 404), ("OPS", 403)]:
            self.assertEqual(
                self.client.get(path, headers=auth(who)).status_code, expected
            )
        self.assertEqual(self.client.get("/ops").status_code, 401)
        self.assertEqual(self.client.get("/ops", headers=auth("BOB")).status_code, 403)
        self.assertIn(
            "Repeated access denials",
            self.client.get("/ops", headers=auth("OPS")).json["alerts"],
        )

    def test_parallel_duplicates(self):
        with ThreadPoolExecutor(8) as pool:
            ids = list(pool.map(lambda _: submit("ALICE", "same"), range(12)))
        self.assertEqual(len(set(ids)), 1)
        finish(*claim(), True)
        self.assertEqual(submit("ALICE", "same"), ids[0])
        self.assertIsNone(claim())

    def test_holds_and_refunds(self):
        for i in range(100):
            self.assertIsNotNone(submit("ALICE", str(i)))
        self.assertIsNone(submit("ALICE", "next"))
        for _ in range(3):
            finish(*claim(), False)
        self.assertIsNotNone(submit("ALICE", "next"))
        self.assertIsNone(submit("ALICE", "extra"))

    def test_expired_worker_cannot_charge(self):
        submit("ALICE", "a")
        old = claim()
        with db(True) as c:
            c.execute("UPDATE jobs SET lease=0")
        new = claim()
        finish(*old, True)
        with db() as c:
            self.assertEqual(
                c.execute("SELECT state FROM jobs").fetchone()[0], "running"
            )
        finish(*new, True)

    def test_stale_queue(self):
        submit("ALICE", "lost")
        with db(True) as c:
            c.execute("UPDATE jobs SET created=0")
        self.assertIsNone(claim())
        with db() as c:
            self.assertEqual(
                c.execute("SELECT state FROM jobs").fetchone()[0], "failed"
            )

    def test_release_guard(self):
        self.assertNotIn(
            "Frontend route mismatch",
            self.client.get("/ops", headers=auth("OPS")).json["alerts"],
        )
        with patch.object(
            Path,
            "read_text",
            return_value="const endpoint = 'http://localhost:8000/api';",
        ):
            self.assertIn(
                "Frontend route mismatch",
                self.client.get("/ops", headers=auth("OPS")).json["alerts"],
            )

    def test_browser_assets(self):
        for path in Path("web").iterdir():
            data = path.read_text()
            for secret in app.keys.values():
                self.assertNotIn(secret, data)
            self.assertNotIn("localhost:", data)
        r = self.client.get("/")
        self.assertEqual(r.headers["Referrer-Policy"], "no-referrer")
        r.close()
        for _ in range(20):
            r = self.client.get("/client.js")
            r.close()
        self.assertEqual(r.status_code, 429)
        self.assertIn(
            "Traffic throttled",
            self.client.get("/ops", headers=auth("OPS")).json["alerts"],
        )
