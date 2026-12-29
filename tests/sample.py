import json
import sys
import time
import os
import urllib.request

req = urllib.request.Request(
    "http://127.0.0.1:8080/ops",
    headers={"Authorization": "Bearer " + os.environ["OPS"]},
)
start = time.monotonic()
with open("evidence/queue" + sys.argv[1] + ".jsonl", "w") as f:
    while time.monotonic() - start < 180:
        with urllib.request.urlopen(req) as response:
            data = json.load(response)
        print(
            json.dumps(dict(seconds=round(time.monotonic() - start, 2), **data)),
            file=f,
            flush=True,
        )
        if data["done"] + data["failed"] >= 50:
            break
        time.sleep(1)
