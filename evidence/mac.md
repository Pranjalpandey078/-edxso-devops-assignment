# Mac verification | 29 December 2026

Transcribed from candidate terminal output and dashboard captures. This is separate from the Linux benchmark in docs/load.md.

## Initial deployment

Docker Desktop on Apple Silicon. A single API build supplied the shared image. Host port 8080 was occupied, so Nginx was published on 127.0.0.1:9090. Relative redirects kept the external port. The initial smoke job progressed from queued to running to done.

Locust 2.48.0 ran 50 virtual users at a spawn rate of 50/s, one POST each through Nginx. Both runs used 25 worker slots and the original image.

|Burst|HTTP 202|HTTP failures|Mean ms|Median ms|p95 ms|Max ms|
|---|---:|---:|---:|---:|---:|---:|
|1|50|0|89|83|210|367|
|2|50|0|75|71|140|216|

These times measure job acceptance. The last screenshot showed 79 completed jobs including earlier tests and 25 active. Final completion of all 104 jobs was not captured. Two monitor availability alerts cleared after one interval each.

|Queue above 15 alert|Triggered (Unix seconds)|Cleared|Duration|
|---|---:|---:|---:|
|1|1798537188.512|1798537218.545|30.03 s|
|2|1798537338.635|1798537368.654|30.02 s|

## Image remediation

Trivy 0.77.0 scanned local Docker images with the vulnerability scanner and a HIGH,CRITICAL filter.

|Image|Base|HIGH|CRITICAL|
|---|---|---:|---:|
|frame:dev|Debian 13.8|53|0|
|frame:alpine|Alpine 3.25.1|4|0|
|frame:secure|Alpine 3.25.1 after apk upgrade|0|0|

The base switch changes package sets and advisory coverage. The Alpine retest followed a no-cache build with a package upgrade. The scan reported 38 OS packages and no matching findings in OS or Python targets. Trivy warned that Alpine 3.25 was absent from its EOL list. Support status was not established by this scan. Lower severities and the separate Nginx image are outside this result.

Inside frame:secure, unittest reported 7 tests in 0.316s, OK. This covered role separation, static controls, duplicate submissions, credit holds, stale jobs, expired leases and the frontend route guard. The initial deployment smoke test predates this image.

Reproduce from the repository root with Docker Desktop and Trivy installed.

```sh
docker build --pull --no-cache -t frame:recheck .
trivy image --image-src docker --scanners vuln --severity HIGH,CRITICAL frame:recheck
docker run --rm -v "$PWD/tests:/srv/tests:ro" frame:recheck python -m unittest discover -s tests -v
```

The base tag and repositories can change. Rescan any newly built image before release.

## Updated deployment

The first startup check returned 502. A subsequent POST returned 401. After clearing inherited ALICE, BOB and OPS variables, recreating the four services with TAG=secure and waiting for startup, the smoke job reached done. The attached excerpt omits repeated polling lines. Startup scripts now clear inherited credentials and the smoke test retries transient readiness failures on the read-only ops route before submitting a job.

## Original files

[First dashboard](mac-run1.png) · [Second dashboard](mac-run2.png) · [Original filtered Trivy output](trivy-final.txt)

Dashboard crops preserve the Mac capture values and omit the adjacent terminal. These are from the initial version. The newer Linux comparison and CI artifacts refer to a different build.
