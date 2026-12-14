"""Smoke test against the disposable Webapp in compose.yaml."""

import json
import os
import ssl
import subprocess
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

FIXTURES = Path(os.environ["FIXTURES"])
OPTIONS = json.loads((FIXTURES / "options.json").read_text())
ORIGIN = "https://chat.example.test:18714"
API = "http://127.0.0.1:18715/v1/models"


def certificate() -> str:
    return ssl.get_server_certificate(("127.0.0.1", 18714), timeout=3)


def check_renewal() -> None:
    initial = certificate()
    subprocess.run(["sh", str(Path(__file__).with_name("fixtures.sh"))], check=True)
    expected = (FIXTURES / "ssl/fullchain.pem").read_text()
    assert initial != expected
    for _ in range(45):
        if certificate() == expected:
            return
        time.sleep(2)
    raise AssertionError("nginx did not load the renewed certificate")


def main() -> None:
    assert OPTIONS["webapp_url"] == ORIGIN
    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            executable_path=os.getenv("CHROMIUM_PATH"),
            args=[
                "--host-resolver-rules=MAP chat.example.test 127.0.0.1",
                "--no-proxy-server",
            ],
        )
        page = browser.new_page(ignore_https_errors=True)
        client = page.request
        redirect = client.get("https://127.0.0.1:18714/", max_redirects=0)
        assert redirect.status == 302 and redirect.headers["location"] == ORIGIN + "/"
        assert client.get(API).status in (401, 403)
        headers = {"Authorization": f"Bearer {OPTIONS['api_server_key']}"}
        assert client.get(API, headers=headers).ok
        page.goto(ORIGIN)
        page.wait_for_url("**/login**")
        assert page.evaluate("fetch('/api/sessions').then(r => r.status)") == 401
        page.locator("input[type=text]").fill("admin")
        password = page.locator("input[type=password]")
        password.fill(OPTIONS["webapp_password"])
        with page.expect_websocket(lambda ws: "/api/ws" in ws.url) as socket:
            password.press("Enter")
        socket.value.wait_for_event("framereceived")
        page.get_by_text("New chat", exact=True).first.wait_for()
        assert page.evaluate("fetch('/api/sessions').then(r => r.status)") == 200
        check_renewal()
        page.reload()
        page.get_by_text("New chat", exact=True).first.wait_for()
        browser.close()
        print("Webapp, Assist API and certificate renewal checks passed")


if __name__ == "__main__":
    main()
