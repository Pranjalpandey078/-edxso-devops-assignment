# Time to finish 50 renders

The first limit was worker concurrency. The API accepted all 50 jobs while only ten could run at once. Increasing the worker pool to 25 cut completion time by about 60%. One sample caught 42 queued jobs before the larger worker pool picked them up. More slots did not eliminate that initial spike.

|Measured value|10 slots|25 slots|
|---|---:|---:|
|POSTs accepted / attempted|50/50|50/50|
|Mean client time (ms)|425.13|332.47|
|Median (ms)|443.63|313.32|
|p95 nearest rank (ms)|622.42|494.82|
|Slowest request (ms)|821.19|592.00|
|Peak sampled queue|40|42|
|Waiting once all slots filled|40|25|
|Completed / failed|50 / 0|50 / 0|
|Elapsed through last completion (s)|153.88|61.76|
|Completed jobs per second|0.325|0.810|

## Method

One run per configuration on Debian 13 x86_64 Linux in the assistant workspace, Python 3.12.16, SQLite 3.55.0 WAL on a fresh temporary database, Redis 7.4.2 on loopback, Waitress 12 threads, 30-second simulated work. Locust 2.48.0 spawned 50 virtual users at 50/s, synchronized on spawn, each sending one unique request as one fictional user to the API on port 8080. This isolates scheduling from Nginx. The browser monitor was intentionally absent from this isolated benchmark. The 10-slot trace therefore also records the missing probe after 150 seconds.

Times include Locust startup and the final poll. The sampling interval was roughly one second. Client time includes connection and queueing overhead. A sleeping worker does little CPU work. Do not use this result to size a real GPU pool. The two Mac runs in [the initial verification](../evidence/mac.md) both used 25 slots and precede Redis. They do not measure the effect of concurrency.

## Reproduce

Run `python tests/summary.py` against the checked-in client and queue logs. For a new comparison use a separate copy with dependencies installed, port 8080 free, a dedicated empty Redis database and a generated .env. Run `REDIS_URL=redis://127.0.0.1:6382/0 sh benchmark.sh` followed by the summary. The benchmark writes new http and queue files under evidence. No real provider or production traffic is involved.

A separate [macOS job](https://github.com/Pranjalpandey078/-edxso-devops-assignment/actions/workflows/mac.yml) repeats both pool sizes with Redis on a GitHub-hosted Mac. The workflow records macOS version, architecture, Python version, HTTP timings and queue depth in the macos-load artifact. It explicitly disables the scheduled probe in the isolated comparison. The Linux benchmark above kept the credential configured to exercise missing-probe detection.
