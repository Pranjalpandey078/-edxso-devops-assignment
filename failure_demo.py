"""Run inside the API container only. Uses a dedicated fictional credit balance."""

import os
import json
import time
import urllib.request


def call(method):
    req = urllib.request.Request(
        "http://127.0.0.1:8080/internal/failure",
        headers={"Authorization": "Bearer " + os.environ["OPS"]},
        method=method,
    )
    with urllib.request.urlopen(req, timeout=5) as response:
        return json.load(response)


before = call("GET")
print("Initial credits", before["available"])
job = call("POST")["id"]
last = None
for _ in range(60):
    data = call("GET")
    if data != last:
        print(json.dumps(data), flush=True)
        last = data
    item = data["latest"]
    if item["id"] != job:
        raise RuntimeError("Run only one demo at a time")
    if item["state"] == "failed":
        if (
            item["attempt"] != 3
            or data["available"] != before["available"]
            or data["held"] != 0
        ):
            raise RuntimeError("Unexpected credit balance or retry count")
        print("PASS: three attempts, no charge, hold released")
        break
    time.sleep(0.5)
else:
    raise RuntimeError("Worker timeout")
