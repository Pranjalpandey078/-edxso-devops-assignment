# Operations

Use one API process and one worker per local volume. In Compose the internal service name is api. The watcher checks every ten seconds and emits JSON when the active alert list changes. Read docker compose logs -f watcher api worker edge. The dashboard refreshes every two seconds. There is no external paging integration.

|Signal|First response|
|---|---|
|Frontend route mismatch|Stop release. Check client.js and restore a verified bundle. A changed endpoint constant is detected on the next poll even if browser calls miss the API. This is a static guard and misses runtime overrides or stale CDN assets.|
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

Run sh keys.sh only once. Use TAG=trial1 docker compose build api && TAG=trial1 docker compose up -d --no-build and sh smoke.sh. Keep the previous image tag and matching source checkout. To revert, restore that checkout and use TAG=trial1 docker compose up -d --no-build --force-recreate with the previous tag. Confirm proxy health and rerun the smoke test. Back up the volume before schema changes and check backward compatibility. Never use down -v for rollback. A smoke run consumes one fictional credit. Stop with docker compose down to retain data.
