import os
import secrets
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

os.environ.pop("REDIS_URL", None)
for name in ("ALICE", "BOB", "OPS", "PROBE"):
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

    def test_probe_alert_and_recovery(self):
        def alarms():
            return self.client.get("/ops", headers=auth("OPS")).json["alerts"]

        self.assertEqual(
            self.client.post(
                "/internal/probe", headers=auth("BOB"), data=b"pass"
            ).status_code,
            403,
        )
        for result in (b"fail", b"pass"):
            self.assertEqual(
                self.client.post(
                    "/internal/probe", headers=auth("PROBE"), data=result
                ).status_code,
                204,
            )
            self.assertEqual("Browser generation failed" in alarms(), result == b"fail")
        with patch.object(app, "probe_at", 0):
            self.assertIn("Browser probe missing", alarms())

    def test_confirmation(self):
        self.client.set_cookie("demo_check", "yes")
        self.assertEqual(self.client.get("/").status_code, 302)
        self.assertEqual(self.client.post("/confirm").status_code, 403)
        self.client.get("/confirm")
        with self.client.session_transaction() as sess:
            nonce = sess["challenge"][0]
        self.assertEqual(
            self.client.post("/confirm", data={"nonce": nonce}).status_code, 303
        )
        self.assertEqual(
            self.client.post("/confirm", data={"nonce": nonce}).status_code, 403
        )

    def test_demo_default_closed(self):
        with patch.dict(os.environ, {"FAILURE_DEMO": "0"}):
            self.assertEqual(
                self.client.post("/internal/failure", headers=auth("OPS")).status_code,
                403,
            )

    def test_broker_recovery(self):
        import dispatch
        from unittest.mock import MagicMock
        from redis import RedisError

        job = submit("ALICE", "lost")
        broker = MagicMock()
        broker.zpopmin.return_value = [(job, 0)]
        with (
            patch.object(dispatch, "broker", broker),
            patch.object(dispatch, "next_sync", 0),
        ):
            self.assertEqual(dispatch.take()["id"], job)
            self.assertIn(job, broker.zadd.call_args.args[1])
            broker.zpopmin.side_effect = RedisError()
            self.assertIsNone(dispatch.take())

    def test_browser_assets(self):
        for path in Path("web").iterdir():
            data = path.read_text()
            for secret in app.keys.values():
                self.assertNotIn(secret, data)
            self.assertNotIn("localhost:", data)
        with self.client.get("/") as r:
            self.assertEqual(r.headers["Referrer-Policy"], "no-referrer")
        for _ in range(121):
            r = self.client.get("/api/jobs/missing", headers=auth("ALICE"))
        self.assertEqual(r.status_code, 429)
        self.assertIn(
            "Traffic throttled",
            self.client.get("/ops", headers=auth("OPS")).json["alerts"],
        )
