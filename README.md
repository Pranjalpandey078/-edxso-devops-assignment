# Frame | Asynchronous video generation demo

A fictional studio accepts a render request immediately, waits 30 seconds in a separate worker and spends one credit only when the job succeeds. It does not create an actual video. All data is synthetic. Local use only.

![Live queue alert](evidence/load.png)

If frame:secure is already present from the local Trivy check, use `sh verify-secure.sh` to run that exact image on port 9090 and record the smoke test. For a fresh build follow the steps below.

## Start on a Mac

Open Docker Desktop and run `sh start.sh` for setup and a smoke test. Alternatively, run these commands from the extracted repository. Use a fresh directory with no existing .env.

```sh
sh keys.sh
docker compose build api && docker compose up -d --no-build
docker compose ps
sh smoke.sh
```

Open [the studio](http://127.0.0.1:9090/) and click Continue. Open the private .env locally. Paste only the value after ALICE= into the user field. Click Generate video. Open [the dashboard](http://127.0.0.1:9090/dashboard) and use the OPS value. Do not share .env or include tokens in screenshots. BOB is a second fictional user. Stop with docker compose down.

## Run without Docker

Use Python 3.12. Generate .env only if it does not exist. In the project directory run the following in a terminal and leave it open. The direct server listens on port 8080 and omits Nginx and the confirmation page.

```sh
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
test -f .env || sh keys.sh
set -a
. ./.env
set +a
python app.py
```

In another terminal run .venv/bin/python worker.py from the same directory. For the watcher use the same environment export steps as the API and run python watcher.py. The native database defaults to studio.db. Compose uses /data/studio.db on a named volume. DB overrides this path in native runs. SLOTS defaults to 25 and SECONDS_PER_JOB accepts 30 through 90.

## Why a database queue?

The reservation and queue entry share one SQLite transaction. POST /api/generate takes a bearer token, an empty body and an Idempotency-Key of 8 to 80 letters, digits, underscores or hyphens. It returns 202 with an id. GET /api/jobs/{id} returns state and attempt for the owner. Keep the same key on transport retry. A browser reload loses the in-memory key.

Each user starts with 100 credits. Queued and running rows reserve one each. Done rows count as spent. Failed rows count as neither. A unique owner/key index returns the original ID on retry. BEGIN IMMEDIATE serializes credit checks. A worker claims the oldest row and grants a 110-second lease. The attempt number fences late completions. After three unsuccessful attempts or 15 minutes waiting, the next worker sweep releases the hold. If the worker is down, reconciliation waits for restart. This model suits a single-host demo. A real provider also needs an idempotent external operation and a durable settlement ledger.

## Reproduce checks

In an activated virtual environment with app packages installed, run the following. Use a separate copy for the benchmark because it replaces raw evidence. Stop any local stack first.

```sh
python -m unittest discover -s tests -v
PYTHONPATH=. python tests/controls.py
python tests/summary.py
pip install locust==2.48.0
sh benchmark.sh
python tests/summary.py
```

## Review guide

- [System diagram](docs/system.png) and [trust boundaries](docs/security.png)
- [Dashboard after the alert cleared](evidence/monitor.png) and [job trace](evidence/trace.jsonl)
- [50-user comparison](docs/load.md) and [test results](evidence/tests.txt)
- [Security findings and retests](docs/security.md) and [visual assessment](docs/risk.png)
- [Three-page fictional incident review](docs/postmortem.pdf)
- [Deployment, rollback and incident response](docs/runbook.md)
- [AI assistance and candidate verification](docs/AI.md)

## Verification status

The local API, worker, watcher and browser flow ran in a Linux sandbox. Nginx 1.28.0 was tested with the upstream service name replaced by the loopback address. Browser logs show the confirmation, POST, polling and completion. Screenshots came from a separate live 25-slot run. Compose v2.39.4 config validation passed. The original deployment ran on Docker Desktop. See [Mac results](evidence/mac.md) and [AI disclosure](docs/AI.md). The upgraded image passed the [Compose smoke test](evidence/secure-smoke.txt) on the Mac. [View the latest GitHub Actions checks](https://github.com/Pranjalpandey078/-edxso-devops-assignment/actions/workflows/check.yml).
