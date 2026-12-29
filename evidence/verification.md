# Reproduction notes

The earlier Mac runs are recorded separately in [mac.md](mac.md). Browser.txt and trace.jsonl are the original single-job trace. The before and after text files capture the historical Flask controls.

The revised code passed ten unit tests in a Linux workspace. The integration run used Redis 7.4.2, Nginx 1.28.0 listening on loopback 9090 with the upstream name replaced by 127.0.0.1, Chromium and separate Python API and worker processes. The edge test read only public synthetic JS. The second loopback address was checked while the first bucket was exhausted.

The browser regression in tests/check_probe.mjs served a modified JS response only inside the test browser. The endpoint declaration stayed intact while the submit call was redirected to a missing local route. The monitor detected the failed request and cleared after the original browser script succeeded. The recorded timeout is intentional. Run this test in an isolated native setup with a fresh database, no concurrent scheduled probe, Playwright and Chromium installed, Node 24, playwright-core 1.55.0, BROWSER pointing to Chromium and the STUDIO_URL, API_URL, OPS and PROBE environment variables set for the demo. The probe verifies submission and status visibility. A separate smoke test polls through final completion. See probe.txt, integration.txt and failure.txt.

The load and monitor screenshots show an additional live burst through Nginx with the probe enabled. The scheduled check can occupy a worker slot. This is separate from the isolated benchmark in docs/load.md. No real customer records were used.

trivy-ci.txt is the raw application report from the image-reports artifact of GitHub Actions run 52503732231, including the Redis Python client. See the separate browser report in each CI run. The monitor screenshot captured the cleared queue alert while one render was still finishing.
