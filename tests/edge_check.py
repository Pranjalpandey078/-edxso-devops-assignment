"""Bounded reads of the local demo's public JS via Nginx."""

import collections
import http.client
import os


def read(source=None):
    con = http.client.HTTPConnection(
        "127.0.0.1", 9090, timeout=4, source_address=source
    )
    con.request("GET", "/client.js")
    r = con.getresponse()
    r.read()
    if r.getheader("X-Quota-Scope") != "edge-assets":
        raise RuntimeError("Unexpected listener")
    con.close()
    return r.status


if __name__ == "__main__":
    results = collections.Counter(read() for _ in range(30))
    print("30 public asset requests via Nginx", dict(results))
    assert results[429] and results[200] and sum(results.values()) == 30
    if os.getenv("DIRECT_NGINX") == "1":
        status = read(("127.0.0.2", 0))
        print("Second loopback client", status)
        assert status == 200
