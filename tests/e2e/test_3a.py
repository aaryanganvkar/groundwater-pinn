import pytest
from playwright.sync_api import sync_playwright

@pytest.fixture(scope="session")
def browser():
    with sync_playwright() as p:
        b = p.chromium.launch()
        yield b
        b.close()

def test_load(browser):
    page = browser.new_page()
    page.goto("http://127.0.0.1:8000")
    assert page.title() == "Groundwater"
