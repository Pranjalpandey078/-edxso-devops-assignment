# How long did the last render wait?

One local burst per configuration. Locust 2.48.0 released 50 virtual users together, each sending one POST with a unique key on the same fictional account. One worker process, 30-second sleeps, fresh SQLite WAL database each run. No paid provider. Debian 13 x86_64 sandbox, AMD EPYC 9V74, 9 visible CPUs, 10,206,448 KiB reported RAM, Python 3.12.16, SQLite 3.55.0, Waitress 12 threads, loopback HTTP directly to the API. No Docker or proxy overhead in this comparison.

|Measurement|10 slots|25 slots|
|---|---:|---:|
|HTTP 202 / total|50/50|50/50|
|Mean POST time (ms)|264.77|192.77|
|Median (ms)|282.49|155.17|
|p95, nearest rank (ms)|390.60|341.98|
|Slowest POST (ms)|462.02|537.44|
|Peak waiting, sampled|40|25|
|Failed jobs|0|0|
|Wall time through 50 completions (s)|152.37|61.87|
|Completed jobs/s|0.328|0.808|

The worker filled first. Ten slots require five waves. With 25 slots, two waves suffice. No request failed, though Waitress reported temporary thread backlog. The slowest POST actually got worse. A single run cannot establish a latency improvement. The worker spends almost all its time asleep. Check provider quotas, memory and costs before increasing real concurrency.

The roughly one-second samples include Locust startup and final polling delay. Rates above count completions divided by that entire window. HTTP times are client elapsed times, distinct from server handler time on the dashboard. Raw data in evidence/http*.txt and queue*.jsonl. Run python tests/summary.py to recalculate. Run sh benchmark.sh in a clean copy with no server on 8080 to replace measurements. The later static-file policy changes do not affect the POST workload.
