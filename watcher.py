"""Independent polling process. Emit only state changes to container logs."""

import json
import os
import time
import urllib.request

from store import log

req = urllib.request.Request(
    os.getenv("MONITOR_URL", "http://127.0.0.1:8080/ops"),
    headers={"Authorization": "Bearer " + os.environ["OPS"]},
)
previous = None
while True:
    try:
        with urllib.request.urlopen(req, timeout=4) as response:
            current = json.load(response)["alerts"]
    except (OSError, ValueError):
        current = ["Monitor unreachable"]
    if current != previous:
        log("alerts", active=current)
        previous = current
    time.sleep(10)
