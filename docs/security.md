# Security review

All accounts, jobs and content are fictional. Tests used the local demo only. No real user data or third-party targets were involved.

![Boundaries](security.png)
![Security findings](risk.png)

## What the browser can see

The only published listener is 127.0.0.1:9090. Public GET routes serve /, /confirm, /client.js, /style.css, /dashboard and /dashboard.js. The confirmation POST sets a short-lived cookie. Anyone can read and copy delivered JavaScript, the API paths, status labels and HTML. The dashboard shell is public. Its counts are private.

A review of the web directory and [browser requests](../evidence/browser.txt) found relative URLs, no embedded demo keys, model prompts, storage URLs or vendor calls. Credit rules, retries and job ownership run server-side. The public repository itself discloses this demo implementation. Keep actual commercial logic in a separate private service. Tokens typed by users are visible to their own browser. Never put production credentials into this demo.

|Route|Allowed role|Observed protection|
|---|---|---|
|POST /api/generate|Alice, Bob or isolated probe|Bearer key, empty body, bounded idempotency key, quota|
|GET /api/jobs/{id}|Owner|Other demo user receives 404|
|GET /ops|Operator|Anonymous 401 and ordinary user 403|

No uploads, object store, Supabase, external API, real payment or model integration exists. SQLite has no database users or native row-level policies. Review of Compose shows only API and worker mount the volume. Both run as 10001 with write access. The watcher only gets OPS. Object isolation depends on the owner predicate. A process with file access can read the entire table. Move to separate database roles and enforced row policies before multi-tenant use.

## Findings register

|Severity / asset|Impact and evidence|Fix / owner|Retest|
|---|---|---|---|
|Medium / public assets|24 of 24 repeated reads succeeded, allowing automated copying and extra bandwidth|Platform moved the quota to Nginx per source address|20/30 served, ten throttled, another loopback client received 200|
|Low / page metadata|No explicit referrer header. URL context could reach future linked destinations depending on browser defaults|Frontend added no-referrer|Header present on the root response|
|High / job records|Cross-account disclosure would expose activity. Checked the owner filter using two fictional identities|API owner to keep scoped queries on all reads|Owner 200, other user 404, operator 403|
|High / credits|Repeated dispatch could consume several credits|Backend enforces a unique account and request pair|12 concurrent submissions returned one ID|
|High / database|Compromised worker could modify all records through the shared volume|Platform to split roles and restrict writes to job transitions|Open, design review only|
|Medium / automation|Simple confirmation cannot prove a human is present|Edge owner to add managed adaptive challenges before public hosting|Open, local click flow verified|

The original [before](../evidence/before.txt) and [after](../evidence/after.txt) transcripts document the first Flask fix. It incorrectly grouped clients behind the proxy, so the current revision removes this Flask static quota. [Unit tests](../evidence/tests.txt) cover role isolation, credit recovery, a stale browser and a rejected fixed cookie.

## Edge and release checks

Nginx enforces a separate leaky bucket on public HTML, JS, CSS and confirmation routes at 2 requests/s with burst 19. The key is the socket source address. Client-supplied forwarding headers have no authority. Thirty quick reads of the fictional JS file via native Nginx gave [these results](../evidence/edge.txt). Ten returned 429 while an immediate request from a second loopback address returned 200. Run python tests/edge_check.py on the Compose demo. The second-client assertion uses DIRECT_NGINX=1 only for a native listener on Linux. NAT, shared gateways and some Docker Desktop configurations can still collapse multiple users into a single source. Proxy rejections appear in the Nginx logs. Dashboard throttling counts application responses only.

The original fixed demo_check=yes cookie was forgeable. The new GET /confirm issues a signed session containing a random challenge, valid for 60 seconds. A matching form POST gives a ten-minute signed confirmation. Session state resets on API restart. A copied signed cookie may be replayed until expiry. A browser agent can still complete the form, as the monitoring probe demonstrates. The check adds friction, cannot establish human identity and does not authorize API calls. Public assets remain readable. Use managed adaptive challenges for an internet deployment.

The synthetic browser has a dedicated credential, no operator access and no data volume. It only follows the configured local origin. Nginx denies the internal reporting and demo paths. Only the probe can report its own status. The failure route also requires OPS plus explicit enablement. Redis has no host port and accepts only job identifiers from the application design. Its internal network has no per-service ACL. A compromised peer could interfere with ordering. The SQLite lease check remains authoritative for charging. Use separate broker ACLs and a dedicated network before exposing the stack beyond the demo.

The workflow blocks on test errors, dependency advisories, detected secrets, high or critical findings in either custom image, build failures or failed integration tests. The auxiliary browser image has a separate blocking report. The scope excludes third-party Redis and Nginx images. A failed workflow only prevents merging when required checks are enabled. No automatic production deploy is configured. Pin image digests and action commit IDs before enabling a real release.

## Container remediation

The original application scan went from 53 to 4 to zero HIGH or CRITICAL package findings. See the [Mac retest and limits](../evidence/mac.md). This baseline predates Redis. The current CI run attaches the new scans under image-reports.

The first Chromium helper used a Debian base. [Run 4](https://github.com/Pranjalpandey078/-edxso-devops-assignment/actions/runs/52503732231) reported 105 HIGH and one CRITICAL OS package findings for that helper. The browser now uses Node and distribution Chromium on a patched Alpine base. Review the browser report independently of the [application scan](../evidence/trivy-ci.txt). A green app check alone does not establish browser safety.

The first Alpine browser scan reported 23 HIGH and zero CRITICAL findings. All 23 were in npm tooling (22 in tar, one in promzard). The final Dockerfile isolates npm in a build stage. The runtime contains distribution Node.js, Chromium and playwright-core. Both custom image scans now block the workflow on HIGH or CRITICAL findings. These scans describe shipped images, not every intermediate build dependency.
