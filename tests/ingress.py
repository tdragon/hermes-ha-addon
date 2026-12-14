"""Run against the disposable Supervisor stand-in in tests/compose.yaml."""

import os
from urllib.parse import parse_qs, urlsplit

from playwright.sync_api import APIRequestContext, Browser, WebSocket, sync_playwright

ORIGIN = "http://127.0.0.1:18714"
PREFIX = "/api/hassio_ingress/demo_123-"
BASE = ORIGIN + PREFIX
MARKER = {"X-Hermes-Session-Token": "ha-ingress"}


def check_exchange(client: APIRequestContext) -> None:
    assert client.get(BASE + "/api/config", headers=MARKER).status == 401
    assert client.post(BASE + "/ha-ticket").status == 403
    assert client.get(BASE + "/ha-ticket").status == 405
    response = client.post(BASE + "/ha-ticket", headers={"X-HA-Launch": "1"})
    assert response.ok
    headers = {"X-Hermes-Window-Ticket": response.json()["ticket"]}
    assert client.post(BASE + "/webapp/window-session", headers=headers).status == 404
    session = client.get(BASE + "/ha-session", headers=headers)
    assert session.json() == {"token": "ha-ingress"}
    assert "HttpOnly" in session.headers["set-cookie"]
    assert f"Path={PREFIX};" in session.headers["set-cookie"]
    replay = client.get(BASE + "/ha-session", headers=headers)
    assert replay.status == 403 and "set-cookie" not in replay.headers
    for route in ("config", "sessions", "profiles"):
        assert client.get(f"{BASE}/api/{route}", headers=MARKER).ok


def check_sidebar(browser: Browser) -> None:
    page = browser.new_page(viewport={"width": 1400, "height": 920})
    connected: set[str] = set()

    def observe(socket: WebSocket) -> None:
        url = urlsplit(socket.url)
        assert parse_qs(url.query)["token"] == ["ha-ingress"]
        socket.on("framereceived", lambda _: connected.add(url.path))

    page.route(
        "**/*",
        lambda route: (
            route.continue_()
            if route.request.url.startswith(ORIGIN + "/")
            else route.abort()
        ),
    )
    page.on("websocket", observe)
    page.goto(ORIGIN)
    panel = page.frame_locator("iframe")
    chat = panel.locator("a[href$='/chat']").first
    chat.wait_for()
    consent = panel.get_by_text("No thanks", exact=True).first
    if consent.is_visible():
        consent.click()
    with page.expect_websocket(
        lambda ws: urlsplit(ws.url).path == PREFIX + "/api/pty"
    ) as pty:
        chat.click()
    if PREFIX + "/api/pty" not in connected:
        pty.value.wait_for_event("framereceived")
    panel.get_by_text("live", exact=True).first.wait_for()
    assert PREFIX + "/api/pty" in connected
    with page.expect_response(
        lambda r: urlsplit(r.url).path == PREFIX + "/api/config" and r.ok
    ):
        page.frames[1].evaluate("location.reload()")
    page.close()


if __name__ == "__main__":
    with sync_playwright() as playwright:
        check_exchange(playwright.request.new_context())
        chromium = playwright.chromium.launch(
            executable_path=os.getenv("CHROMIUM_PATH")
        )
        check_sidebar(chromium)
        chromium.close()
        print("Ingress checks passed")
