"""Exercise the shipped browser script without exposing an operator token."""

import os
import time
import urllib.request
from playwright.sync_api import sync_playwright

base = os.getenv("STUDIO_URL", "http://edge:8081")
api = os.getenv("API_URL", "http://api:8080")
token = os.environ["PROBE"]


def journey(browser):
    page = browser.new_page()
    page.set_default_timeout(9000)
    # Never send the synthetic credential to another origin.
    page.route(
        "**/*",
        lambda r: r.continue_() if r.request.url.startswith(base + "/") else r.abort(),
    )
    try:
        page.goto(base + "/")
        page.get_by_text("Continue to demo studio").click()
        page.get_by_label("Demo user token").fill(token)
        with page.expect_response(
            lambda r: r.request.method == "POST" and r.url == base + "/api/generate"
        ) as event:
            page.get_by_text("Generate video", exact=True).click()
        response = event.value
        if response.status != 202:
            raise RuntimeError("Job rejected")
        job = response.json()["id"]
        page.locator("#result").filter(has_text=job).wait_for()
        if "failed" in page.locator("#result").inner_text():
            raise RuntimeError("Failed job")
    finally:
        page.close()


def run():
    result = b"fail"
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(
                executable_path=os.getenv("BROWSER"), timeout=10000
            )
            journey(browser)
            browser.close()
        result = b"pass"
    except Exception as error:
        print("browser failure", type(error).__name__, flush=True)
    req = urllib.request.Request(
        api + "/internal/probe",
        data=result,
        headers={"Authorization": "Bearer " + token, "Content-Type": "text/plain"},
    )
    try:
        with urllib.request.urlopen(req, timeout=4) as response:
            print("browser", result.decode(), response.status, flush=True)
    except OSError:
        print("probe report unavailable", flush=True)
        return False
    return result == b"pass"


if __name__ == "__main__":
    while True:
        start = time.monotonic()
        run()
        time.sleep(max(1, 60 - (time.monotonic() - start)))
