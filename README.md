# Frame | Background rendering and credit safety

A fictional video studio returns a job ID immediately. A separate worker simulates a 30–90 second render, then settles one credit on success. There is no video file or paid API.

[CI results](https://github.com/Pranjalpandey078/-edxso-devops-assignment/actions/workflows/check.yml) · [Architecture](docs/system.png) · [Security boundaries](docs/security.png) · [AI disclosure](docs/AI.md)

![Queue threshold during a local burst](evidence/load.png)

## Run the current revision

Use Docker Desktop or Docker Engine with Compose v2, a POSIX shell, OpenSSL, curl and Python 3. Run from the repository root. The first start builds a separate Chromium image. Leave port 9090 free.

```sh
sh start.sh
docker compose ps
docker compose logs --tail=10 probe watcher
```

Open [the studio](http://127.0.0.1:9090/) and click Continue. Copy just the ALICE value from the local .env into the token field. Click Generate video. In [the dashboard](http://127.0.0.1:9090/dashboard) enter the OPS value. BOB is a second user. PROBE belongs to the internal browser. Never commit .env or share its contents. The setup script adds missing keys to an older .env. Keep existing valid keys. Do not copy blank placeholders over them.

The dashboard polls every two seconds. Choose **Enable desktop alerts** and grant permission to see alert transitions while the dashboard is connected. The independent watcher logs changes every ten seconds. The browser runs every minute and uses its own test identity. Its jobs and controlled failure jobs are excluded from customer job totals. Their HTTP activity can appear in traffic counters.

## Verify a failed render

Wait until user jobs are idle. The internal demonstration is off by default and inaccessible through Nginx. Run these commands in the same shell on a local demo only.

```sh
FAILURE_DEMO=1 sh start.sh
docker compose exec -T api python failure_demo.py
FAILURE_DEMO=0 sh start.sh
```

The demo holds one fictional credit, forces three two-second failures on its own account and checks that the balance returns to 100. The setup smoke test also runs a normal job on ALICE on each start. [Recorded failure and refund](evidence/failure.txt). Stop the stack with `docker compose down`. The named volume persists.

## Queue contract

POST /api/generate accepts an empty body, a bearer token and an Idempotency-Key of 8–80 letters, digits, underscores or hyphens. It returns HTTP 202 with an id. GET /api/jobs/{id} returns the owner's status. Reuse the same key on retry. Reloading the page loses the browser's in-memory request key.

SQLite serializes the quota check and reservation in one transaction. Each account starts with 100 credits. Queued and running rows hold credits, done rows spend them, and failed rows release them. A unique owner/key pair prevents double charging. Redis orders committed job IDs by enqueue time. The worker pops an ID, then claims its row atomically. Every five seconds it repairs missed publishes and expired leases from SQLite. Redis data can be rebuilt. On broker errors the worker can use SQLite directly.

A lease lasts 110 seconds. The attempt number fences late completions. The next available sweep releases abandoned holds after three failed attempts or 15 minutes in the queue. Recovery requires a running worker. The single-host database and simulated renderer are deliberate constraints. A paid integration would also require provider-side idempotency and a separate settlement ledger.

## Checks and evidence

- [Load comparison and reproduction](docs/load.md) and [original Mac dashboard evidence](evidence/mac.md)
- [Browser incident test](evidence/probe.txt), [Nginx quota test](evidence/edge.txt), [dashboard after recovery](evidence/monitor.png)
- [Security findings](docs/security.md), [risk matrix](docs/risk.png), [original Mac scan](evidence/trivy-final.txt)
- [Incident postmortem](docs/postmortem.pdf), [deployment and incident runbook](docs/runbook.md)
- [Unit results](evidence/tests.txt) and [updated integration trace](evidence/integration.txt)

For local tests use a fresh virtual environment with Python 3.12. The unit tests use temporary databases and synthetic keys. The edge check expects a running local stack. Run it after ten seconds without other page requests.

```sh
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
python -m unittest discover -s tests -v
python tests/summary.py
python tests/edge_check.py
```

For the load script install locust==2.48.0 in that environment. See the load report for setup. The original Mac image predates the Redis and browser changes. Use current CI artifacts for current builds.
