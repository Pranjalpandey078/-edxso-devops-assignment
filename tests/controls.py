"""Historical direct Flask comparison. Current asset limits apply only at Nginx."""

from collections import Counter
import os
import secrets

for account in ("ALICE", "BOB", "OPS"):
    os.environ[account] = secrets.token_hex(24)

from app import app

client = app.test_client()
sample = client.get("/")
print("Referrer-Policy:", sample.headers.get("Referrer-Policy", "absent"))
sample.close()
counts = Counter()
for _ in range(24):
    response = client.get("/client.js")
    counts[response.status_code] += 1
    response.close()
print("24 local demo asset reads:", dict(counts))
