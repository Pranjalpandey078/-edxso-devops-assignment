# AI assistance and verification

OpenAI ChatGPT with Codex generated the application, tests, infrastructure, diagrams and reports. It ran the Linux benchmark, helped troubleshoot the Compose image collision and port conflict, and suggested the Alpine package update.

I ran Docker Desktop on my MacBook Air, changed the local port to 9090, applied the Nginx redirect fix, checked the smoke test and worker logs, and ran two Locust bursts. I checked the watcher alerts, scanned the images with Trivy and ran the seven tests locally and inside the upgraded image. My results are summarized in [Mac verification](../evidence/mac.md).
