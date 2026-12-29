"""Run against the isolated local test instance. Substitute a bad fetch only in memory."""

import os
import json
from pathlib import Path
import urllib.request
from unittest.mock import patch
from playwright.sync_api import Page

import probe


def monitor():
    req = urllib.request.Request(
        probe.base + "/ops", headers={"Authorization": "Bearer " + os.environ["OPS"]}
    )
    with urllib.request.urlopen(req) as r:
        m = json.load(r)
        print("probe:", m["probe"], "alerts:", m["alerts"])
        return m


original = Page.goto


def changed(page, url, *args, **kwargs):
    js = (
        Path("web/client.js")
        .read_text()
        .replace("fetch(endpoint,", "fetch('/missing',")
    )
    page.route(
        "**/client.js",
        lambda route: route.fulfill(content_type="application/javascript", body=js),
    )
    return original(page, url, *args, **kwargs)


with patch.object(Page, "goto", changed):
    assert not probe.run()
assert "Browser generation failed" in monitor()["alerts"]
assert probe.run()
assert monitor()["probe"] == "pass"
