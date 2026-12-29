import json
from pathlib import Path
from statistics import mean, median

for slots in (10, 25):
    responses = Path(f"evidence/http{slots}.txt").read_text().splitlines()
    assert len(responses) == 50 and all(r.startswith("CREATE 202 ") for r in responses)
    ms = sorted(1000 * float(r.split()[2]) for r in responses)
    queue = [
        json.loads(r)
        for r in Path(f"evidence/queue{slots}.jsonl").read_text().splitlines()
    ]
    assert queue[-1]["done"] == 50
    duration = queue[-1]["seconds"]
    print(
        slots,
        "mean, median, p95, max ms:",
        *[round(n, 2) for n in (mean(ms), median(ms), ms[47], ms[-1])],
    )
    print(
        "sampled peak",
        max(r["queued"] for r in queue),
        "seconds",
        duration,
        "jobs/s",
        round(50 / duration, 3),
    )
