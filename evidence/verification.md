# Verification notes

The extracted project passed seven unit tests and Docker Compose v2.39.4 configuration validation using newly generated local keys. All shell scripts passed sh -n. The browser completed one simulated generation through local Nginx. The benchmark summary was recomputed from the two raw runs.

detect-secrets scan --all-files on the extracted source before this note produced 17 high-entropy findings, all in trace.jsonl. Each finding matched the corresponding synthetic job or trace identifier. Generated demo token values were checked separately against archived file contents. No matching token was present. This is a limited local check, not a guarantee that every possible secret will be detected.

pip-audit checked the pinned app requirements with --no-deps --disable-pip. See audit.txt. The image and GitHub workflow have not been run in this environment.
