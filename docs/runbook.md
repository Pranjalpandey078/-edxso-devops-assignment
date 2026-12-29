# Operations

Use one API process and one worker per local volume. In Compose the internal service name is api. The watcher checks every ten seconds and emits JSON when the active alert list changes. Read docker compose logs -f watcher api worker edge. The dashboard refreshes every two seconds. Enable desktop alerts on the connected dashboard for notifications. Closed tabs cannot deliver them. No external paging service is connected.

|Signal|First response|
|---|---|
|Browser generation failed|Stop the release and check the last known good client. Every minute Chromium confirms the page, clicks Generate, waits for the correct POST to return 202 and checks that the ID appears. A failed journey triggers the alert on its first report. Compare the served bundle and route, then roll back and verify recovery.|
|Browser probe missing|If reports stop for over 150 seconds, check probe logs, container health, credentials and connectivity. A dead API also triggers the independent watcher.|
|Worker offline for 10 s|Inspect worker logs, disk and database permissions. Restart the worker and confirm expired leases are reclaimed.|
|More than 15 waiting|Check arrivals, oldest job age and worker health. Pause intake if the wait approaches 15 minutes.|
|Any API 5xx in 60 s or monitor unreachable|Check API and network, then trace request IDs. Check watcher credentials before attributing an outage.|
|Any failed render|Review job attempts and confirm the hold was released. Historical failures keep this indicator active.|
|At least three denials in 60 s|Review role and request IDs. Rotate exposed tokens and check for unintended access.|
|Any app 429 in 60 s|Compare proxy traffic and expected load. Check for shared-client false positives before tightening limits.|

HTTP counters cover the last minute, up to 10,000 samples in memory. They reset on restart. The 5xx percentage excludes 4xx from its numerator. Job failure percentage uses all terminal database rows. Monitor data is aggregate. Job IDs join API and worker logs.

## Incident response

1. Triage the scope, affected window and last deployment. Assign an incident lead.
2. Contain by pausing ingress with docker compose stop edge. Stop the worker too if writes may be unsafe. Rotate compromised keys in the private .env and recreate affected services.
3. Preserve access-controlled logs, image identifiers and a consistent database snapshot with WAL. Record times and avoid placing incident data in Git.
4. Fix the cause in a clean build. Recheck access boundaries, credit holds and dependency scans.
5. Restore the verified version. Confirm worker heartbeat, a successful smoke job and no duplicate charges. Reopen traffic gradually.
6. Tell affected users what failed, what is restored and when the next update is due. Reconcile credits separately and record corrective actions.

## Deploy and roll back

Run sh keys.sh to add missing keys. Use TAG=trial1 sh start.sh. Keep the browser image alongside its matching checkout, rebuilding the probe from the rollback checkout with docker compose build probe before reverting. Keep the previous image tag and matching source checkout. To revert, restore that checkout and use TAG=trial1 docker compose up -d --no-build --force-recreate with the previous tag. Confirm proxy health and rerun the smoke test. Back up the volume before schema changes and check backward compatibility. Never use down -v for rollback. A smoke run consumes one fictional credit. Stop with docker compose down to retain data.

## Controlled recovery exercise

Use the failure demo in the README on a quiet local stack. It uses the same worker and retry path with a dedicated synthetic account. Three failed attempts must leave zero held and zero spent credits. Disable the demo afterward. For queue problems check docker compose logs queue worker api. After Redis restarts, queued SQL records are republished on the next five-second sweep. Never flush a shared broker.
