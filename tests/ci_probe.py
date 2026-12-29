"""Verify the scheduled browser from the API container without printing keys."""
import os
import time
import json
import urllib.request

req = urllib.request.Request("http://127.0.0.1:8080/ops",
    headers={"Authorization":"Bearer "+os.environ["OPS"]})
for _ in range(40):
    with urllib.request.urlopen(req,timeout=3) as response:
        state=json.load(response)["probe"]
    if state=="pass":
        print("Generate clicked, accepted and visible in browser")
        break
    time.sleep(2)
else:
    raise SystemExit("Browser probe did not pass")
