import os
import re
import secrets
import threading
import time
from collections import defaultdict, deque
from pathlib import Path

from dispatch import publish
from flask import redirect, session, Flask, g, jsonify, request, send_from_directory
from waitress import serve

from store import db, init, log, submit

app = Flask(__name__, static_folder=None)
app.config["MAX_CONTENT_LENGTH"] = 1024
keys = {name: os.environ[name] for name in ("ALICE", "BOB", "OPS")}
if len(set(keys.values())) != 3 or min(map(len, keys.values())) < 24:
    raise ValueError("Use three distinct random keys")

if os.getenv("PROBE"):
    keys["PROBE"] = os.environ["PROBE"]
    if len(set(keys.values())) != 4 or len(keys["PROBE"]) < 24:
        raise ValueError("Invalid probe credential")
app.secret_key = secrets.token_bytes(32)
app.config.update(SESSION_COOKIE_SAMESITE="Strict", SESSION_COOKIE_HTTPONLY=True)
probe_at = time.time()
probe_status = "pending" if "PROBE" in keys else "disabled"
lock = threading.Lock()
events = deque(maxlen=10000)
limits = defaultdict(deque)
web = Path(__file__).parent / "web"


def allow(identity, count, now):
    window = limits[identity]
    while window and window[0] <= now - 10:
        window.popleft()
    if len(window) >= count:
        return False
    window.append(now)
    return True


@app.before_request
def guard():
    g.start = time.monotonic()
    g.trace = secrets.token_hex(8)
    if request.path in (
        "/",
        "/confirm",
        "/client.js",
        "/style.css",
        "/dashboard",
        "/dashboard.js",
    ):
        return
    if request.method not in ("GET", "POST") or request.query_string:
        return "", 400
    token = request.headers.get("Authorization", "")
    g.user = next(
        (
            u
            for u, k in keys.items()
            if secrets.compare_digest(token.encode(), ("Bearer " + k).encode())
        ),
        None,
    )
    with lock:
        if not allow(g.user or "anonymous", 120, g.start):
            return "", 429
    if not g.user:
        return "", 401
    if request.path == "/internal/probe":
        return None if g.user == "PROBE" else ("", 403)
    if request.path == "/internal/failure":
        return (
            None if g.user == "OPS" and os.getenv("FAILURE_DEMO") == "1" else ("", 403)
        )
    if (request.path == "/ops") != (g.user == "OPS"):
        return "", 403


@app.after_request
def observe(response):
    response.headers.update(
        {
            "Referrer-Policy": "no-referrer",
            "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff",
            "Content-Security-Policy": "default-src 'self'; frame-ancestors 'none'; base-uri 'none'",
            "X-Request-ID": g.trace,
        }
    )
    if request.path.startswith("/api/") or response.status_code >= 400:
        ms = round((time.monotonic() - g.start) * 1000, 2)
        with lock:
            events.append((time.time(), response.status_code, ms))
        log(
            "request",
            route=request.url_rule.rule if request.url_rule else "unknown",
            trace=g.trace,
            status=response.status_code,
            ms=ms,
            job=g.get("job"),
        )
    return response


@app.route("/confirm", methods=["GET", "POST"])
def confirm():
    if request.method == "GET":
        nonce = secrets.token_urlsafe(24)
        session["challenge"] = [nonce, time.time()]
        return f'<title>Studio</title><form method="post"><input type="hidden" name="nonce" value="{nonce}"><button>Continue to demo studio</button></form>'
    nonce, issued = session.pop("challenge", ["", 0])
    if time.time() - issued > 60 or not secrets.compare_digest(
        nonce.encode(), request.form.get("nonce", "").encode()
    ):
        return "Confirmation expired. Reload this page.", 403
    session["until"] = time.time() + 600
    return redirect("/", code=303)


@app.post("/internal/probe")
def record_probe():
    global probe_status, probe_at
    result = request.get_data()
    if result not in (b"pass", b"fail"):
        return "", 400
    probe_status, probe_at = result.decode(), time.time()
    return "", 204


@app.route("/internal/failure", methods=["GET", "POST"])
def failure_demo():
    if request.method == "POST":
        g.job = submit("FAIL_DEMO", secrets.token_hex(12))
        if not g.job:
            return "", 409
        publish(g.job)
        return jsonify(id=g.job), 202
    with db() as c:
        row = c.execute(
            "SELECT id,state,attempt FROM jobs WHERE owner='FAIL_DEMO' ORDER BY created DESC LIMIT 1"
        ).fetchone()
        held = c.execute(
            "SELECT count(*) FROM jobs WHERE owner='FAIL_DEMO' AND state IN ('queued','running')"
        ).fetchone()[0]
        spent = c.execute(
            "SELECT count(*) FROM jobs WHERE owner='FAIL_DEMO' AND state='done'"
        ).fetchone()[0]
    return jsonify(
        available=100 - held - spent,
        held=held,
        spent=spent,
        latest=dict(row) if row else None,
    )


@app.get("/")
@app.get("/dashboard")
@app.get("/client.js")
@app.get("/dashboard.js")
@app.get("/style.css")
def page():
    if request.path == "/" and session.get("until", 0) < time.time():
        return redirect("/confirm")
    name = {"/": "index.html", "/dashboard": "dashboard.html"}.get(
        request.path, request.path[1:]
    )
    return send_from_directory(web, name)


@app.post("/api/generate")
def generate():
    key = request.headers.get("Idempotency-Key", "")
    if not re.fullmatch("[a-zA-Z0-9_-]{8,80}", key) or request.get_data():
        return "", 400
    g.job = submit(g.user, key)
    if not g.job:
        return jsonify(error="No credits available"), 409
    publish(g.job)
    return jsonify(id=g.job), 202


@app.get("/api/jobs/<job>")
def status(job):
    with db() as c:
        row = c.execute(
            "SELECT id,state,attempt FROM jobs WHERE id=? AND owner=?", (job, g.user)
        ).fetchone()
    if not row:
        return "", 404
    g.job = row["id"]
    return jsonify(dict(row))


@app.get("/ops")
def metrics():
    now = time.time()
    with db() as c:
        counts = dict(
            c.execute(
                "SELECT state,count(*) FROM jobs WHERE owner NOT IN ('PROBE','FAIL_DEMO') GROUP BY state"
            )
        )
        beat = c.execute("SELECT max(beat) FROM pulse").fetchone()[0] or 0
    with lock:
        recent = [(s, m) for t, s, m in events if now - t < 60]
    n = len(recent)
    denied = sum(s in (401, 403) for s, _ in recent)
    blocked = sum(s == 429 for s, _ in recent)
    errors = sum(s >= 500 for s, _ in recent)
    queued, running, done, failed = [
        counts.get(s, 0) for s in ("queued", "running", "done", "failed")
    ]
    healthy = now - beat < 10
    stale = "PROBE" in keys and now - probe_at > 150
    alarms = {
        "Browser generation failed": probe_status == "fail",
        "Browser probe missing": stale,
        "Worker offline": not healthy,
        "Queue above 15": queued > 15,
        "API server errors": errors > 0,
        "Failed renders": failed > 0,
        "Repeated access denials": denied >= 3,
        "Traffic throttled": blocked > 0,
    }
    return jsonify(
        probe="stale" if stale else probe_status,
        queued=queued,
        running=running,
        done=done,
        failed=failed,
        worker="Online" if healthy else "Offline",
        rps=round(n / 60, 2),
        error=round(100 * errors / max(n, 1), 2),
        failure=round(100 * failed / max(done + failed, 1), 2),
        latency=round(sum(m for _, m in recent) / max(n, 1), 2),
        denied=denied,
        blocked=blocked,
        alerts=[name for name, on in alarms.items() if on],
    )


if __name__ == "__main__":
    init()
    serve(app, host=os.getenv("BIND", "127.0.0.1"), port=8080, threads=12)
