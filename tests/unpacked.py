"""Exercise the unpacked MV3 extension with two local ChatGPT page fixtures.

    python -m pip install playwright
    python -m playwright install chromium
    python tests/unpacked.py

The optional CHROMIUM path must point to full Chromium with extension support.
The installed panel runs as a background extension tab. Only the chat pages
are simulated. No account, Gemini key or live service is needed.
"""
import os
import re
import tempfile
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import TimeoutError as PlaywrightTimeout
from playwright.sync_api import expect, sync_playwright

EXTENSION = Path(__file__).resolve().parents[1] / "ContextXT"
SOURCE = "https://chatgpt.com/c/contextxt-fixture"
DESTINATION = "https://chatgpt.com/"
PROMPT = "Set the Jaipur launch budget to ₹6,500."
ANSWER = "Launch on Friday and use the shorter draft."
TRANSCRIPT = f"""
<ol data-conversation-transcript>
  <li data-message-role="user" id="a1">
    <h4 data-message-attribution>You said:</h4>
    <div data-submit-message-animation-target>{PROMPT}</div>
  </li>
  <li data-message-role="assistant" id="a2" data-message-complete>
    <h4 data-message-attribution>ChatGPT said:</h4>
    <div><p>{ANSWER}</p><button>Fixture UI control</button></div>
  </li>
</ol>"""
COMPOSER = """
<form><textarea id="mobile-composer-prompt"></textarea><button>Send</button></form>
<script>
window.submits = 0;
document.querySelector("form").onsubmit = e => { e.preventDefault(); ++window.submits; };
</script>"""


def check_extension(context):
    def ours(worker):
        return worker.url.startswith("chrome-extension://") and worker.url.endswith("/worker.js")

    worker = next((w for w in context.service_workers if ours(w)), None)
    if not worker:
        try:
            worker = context.wait_for_event("serviceworker", predicate=ours, timeout=12000)
        except PlaywrightTimeout as exc:
            raise RuntimeError(
                "ContextXT worker did not start. Use full Playwright Chromium, "
                "not chrome-headless-shell. Check manifest.json and the extension folder."
            ) from exc
    assert worker.evaluate("chrome.runtime.getManifest().name") == "ContextXT"
    assert worker.evaluate("chrome.runtime.getManifest().manifest_version") == 3
    print("PASS ContextXT MV3 worker started")

    blocked = []

    def intercept(route):
        url = route.request.url
        if url in (SOURCE, DESTINATION) and route.request.method == "GET":
            transcript = TRANSCRIPT if url == SOURCE else ""
            body = ('<!doctype html><meta charset="utf-8"><title>Jaipur - ChatGPT</title>'
                    f'<main>{transcript}{COMPOSER}</main>')
            route.fulfill(content_type="text/html; charset=utf-8", body=body)
        elif url == "https://chatgpt.com/favicon.ico":
            route.fulfill(status=204)
        else:
            blocked.append(urlsplit(url).hostname)
            route.abort()

    context.route(re.compile("^https?://"), intercept)
    panel = context.new_page()
    errors = []
    panel.on("pageerror", lambda error: errors.append(str(error)))
    panel.goto(worker.url.rsplit("/", 1)[0] + "/panel.html")
    panel.wait_for_function(
        "async () => (await chrome.sidePanel.getPanelBehavior()).openPanelOnActionClick",
        polling=100,
    )
    print("PASS panel opened from extension and worker configured toolbar behavior")

    def activate(url):
        page = context.new_page()
        page.goto(url)
        page.bring_to_front()
        panel.wait_for_function(
            """async url => {
                const [tab] = await chrome.tabs.query({active: true, currentWindow: true});
                return tab?.url === url;
            }""", arg=url, polling=100,
        )
        return page

    def click(selector):
        # A real click in the test's panel tab would make it the active tab.
        button = panel.locator(selector)
        expect(button).to_be_visible(timeout=10000)
        expect(button).to_be_enabled(timeout=10000)
        button.evaluate("el => el.click()")

    source = activate(SOURCE)
    click("#offline")
    click("#capture")
    click("#full")
    output = panel.locator("#output")
    expect(output).to_be_visible()
    expect(output).to_have_value(re.compile(re.escape(ANSWER)))
    text = output.input_value()
    assert text.count(PROMPT) == text.count(ANSWER) == 1
    assert text.index(PROMPT) < text.index(ANSWER)
    assert "Fixture UI control" not in text
    assert source.evaluate("typeof globalThis.ContextXT") == "undefined"
    print("PASS isolated capture includes both messages once, in order")

    new_chat = activate(DESTINATION)
    draft = new_chat.locator("#mobile-composer-prompt")
    expect(draft).to_have_value("")
    # Check rejection before successful insertion so we never change a
    # draft while the content script is still verifying the inserted text.
    existing = "My unsent message"
    draft.fill(existing)
    click("#insert")
    expect(panel.locator("#notice")).to_contain_text(re.compile("draft is untouched", re.I))
    expect(draft).to_have_value(existing)
    print("PASS existing draft preserved")

    draft.fill("")
    click("#insert")
    expect(draft).to_have_value(text)
    expect(source.locator("#mobile-composer-prompt")).to_have_value("")
    assert new_chat.evaluate("typeof globalThis.ContextXT") == "undefined"
    assert source.evaluate("window.submits") == new_chat.evaluate("window.submits") == 0
    assert not blocked, f"Unexpected request to {blocked}"
    assert not errors, errors
    print("PASS inserted in the second tab only, no form submission or external requests")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="contextxt-") as profile, sync_playwright() as pw:
        browser = pw.chromium.launch_persistent_context(
            profile, channel="chromium", executable_path=os.environ.get("CHROMIUM"),
            headless=True,
            args=[f"--disable-extensions-except={EXTENSION}", f"--load-extension={EXTENSION}"],
        )
        try:
            check_extension(browser)
        finally:
            browser.close()
