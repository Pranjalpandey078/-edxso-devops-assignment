# Security review

All accounts, jobs and content are fictional. Tests used the local demo only. No real user data or third-party targets were involved.

![Boundaries](security.png)
![Security findings](risk.png)

## What the browser can see

The only published listener is 127.0.0.1:9090. Public GET routes serve /, /confirm, /client.js, /style.css, /dashboard and /dashboard.js. The confirmation POST sets a short-lived cookie. Anyone can read and copy delivered JavaScript, the API paths, status labels and HTML. The dashboard shell is public. Its counts are private.

A review of the web directory and [browser requests](../evidence/browser.txt) found relative URLs, no embedded demo keys, model prompts, storage URLs or vendor calls. Credit rules, retries and job ownership run server-side. The public repository itself discloses this demo implementation. Keep actual commercial logic in a separate private service. Tokens typed by users are visible to their own browser. Never put production credentials into this demo.

|Route|Allowed role|Observed protection|
|---|---|---|
|POST /api/generate|Alice or Bob|Bearer key, empty body, bounded idempotency key, quota|
|GET /api/jobs/{id}|Owner|Other demo user receives 404|
|GET /ops|Operator|Anonymous 401 and ordinary user 403|

No uploads, object store, Supabase, external API, real payment or model integration exists. SQLite has no database users or native row-level policies. Review of Compose shows only API and worker mount the volume. Both run as 10001 with write access. The watcher only gets OPS. Object isolation depends on the owner predicate. A process with file access can read the entire table. Move to separate database roles and enforced row policies before multi-tenant use.

## Findings register

|Severity / asset|Impact and evidence|Fix / owner|Retest|
|---|---|---|---|
|Medium / public assets|24 of 24 repeated reads succeeded, allowing automated copying and extra bandwidth|Platform added a 20-request window per app-visible client over 10 seconds|19 succeeded and 5 returned 429 after the initial page read|
|Low / page metadata|No explicit referrer header. URL context could reach future linked destinations depending on browser defaults|Frontend added no-referrer|Header present on the root response|
|High / job records|Cross-account disclosure would expose activity. Checked the owner filter using two fictional identities|API owner to keep scoped queries on all reads|Owner 200, other user 404, operator 403|
|High / credits|Repeated dispatch could consume several credits|Backend enforces a unique account and request pair|12 concurrent submissions returned one ID|
|High / database|Compromised worker could modify all records through the shared volume|Platform to split roles and restrict writes to job transitions|Open, design review only|
|Medium / automation|Simple confirmation cannot prove a human is present|Edge owner to add managed adaptive challenges before public hosting|Open, local click flow verified|

[Before](../evidence/before.txt) and [after](../evidence/after.txt) show the same brief in-process test of fictional static content. Run PYTHONPATH=. python tests/controls.py to repeat the final check. The counter includes one initial page request. [Unit tests](../evidence/tests.txt) also cover credit exhaustion, recovery and alerts.

## Edge and release checks

Nginx filters allowed routes, methods, query strings, body size and IP rate. Its confirmation step slows basic unattended page visits. It does not protect direct API calls. API keys, per-identity limits and data isolation remain necessary. Slow distributed reads can still collect public content. Behind Nginx the Python static quota sees a shared proxy IP and may affect unrelated visitors. Edge rejections remain in proxy logs. Dashboard throttling counts only app responses.

The workflow blocks on test errors, dependency advisories, detected secrets, high or critical image findings, build failures or failed smoke test. Lower image severities require review and do not gate the build. A failed workflow only prevents merging if required checks are enabled in GitHub. No automatic production deploy is configured. Pin image digests and action commit IDs before enabling a real release.

## Container remediation

High severity package findings in the original image could affect the runtime. The platform owner changed the base and upgraded OS packages. The filtered scan went from 53 to 4 to 0. See the [Mac retest and limitations](../evidence/mac.md). Continue to rescan on each build.
