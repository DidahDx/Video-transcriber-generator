import os

import pytest

BROWSER_TESTS = "TRANSCRIBER_BROWSER_TESTS"
BROWSER_CHANNEL = "TRANSCRIBER_BROWSER_CHANNEL"


@pytest.fixture
def browser():
    if os.getenv(BROWSER_TESTS) != "1":
        pytest.skip(f"Install the browser extra and set {BROWSER_TESTS}=1 to run browser tests.")
    from playwright.sync_api import sync_playwright

    with sync_playwright() as playwright:
        with playwright.chromium.launch(channel=os.getenv(BROWSER_CHANNEL)) as browser:
            yield browser
