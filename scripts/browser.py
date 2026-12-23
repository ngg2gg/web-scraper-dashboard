"""Playwright acceptance checks against a seeded Compose stack."""

import argparse
import os
from pathlib import Path

from playwright.sync_api import expect, sync_playwright


def verify(browser, screenshots=False):
    page = browser.new_page(viewport={"width": 1440, "height": 1080})
    errors = []
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    page.set_default_timeout(10000)
    page.goto("http://127.0.0.1:8180/", wait_until="networkidle")
    page.locator(".recharts-line-curve").first.wait_for()

    def capture(name):
        if screenshots:
            folder = Path(__file__).resolve().parents[1] / "docs"
            folder.mkdir(exist_ok=True)
            page.evaluate("document.fonts.ready")
            page.wait_for_timeout(400)
            page.screenshot(path=folder / (name + ".png"))

    capture("overview")
    page.get_by_label("Date range").select_option("7")
    page.get_by_label("Chart product").select_option("APP2")
    page.locator(".legend").get_by_text("Amazon").click()
    expect(page.locator(".legend [aria-pressed=false]")).to_have_count(1)
    page.locator(".comparison input").fill("MX-3S")
    expect(page.locator("tbody tr")).to_have_count(1)
    page.get_by_text("Export", exact=True).click()
    with page.expect_download() as f:
        page.get_by_text("CSV (.csv)").click()
    assert f.value.path().read_text(encoding="utf-8-sig").count("MX-3S") == 4
    page.locator("tbody tr").first.click()
    expect(page.get_by_role("dialog")).to_contain_text("Logitech MX Master 3S")
    page.keyboard.press("Escape")
    page.get_by_label("Global product search").fill("WH-1000XM5")
    page.locator(".global .popover button").first.click()
    expect(page.locator(".offer")).to_have_count(4)
    page.keyboard.press("Escape")
    page.get_by_text("Scrapers", exact=True).click()
    page.locator("td button[aria-label^=Edit]").first.click()
    expect(page.locator("input[name=price]")).to_have_value(".price")
    capture("scraper")
    page.keyboard.press("Escape")
    page.get_by_text("Job history", exact=True).click()
    expect(page.get_by_role("heading", name="Job history")).to_be_visible()
    page.get_by_text("Overview", exact=True).click()
    page.get_by_label("Date range").select_option("30")
    page.get_by_label("Chart product").select_option("WH-1000XM5")
    page.set_viewport_size({"width": 390, "height": 844})
    page.wait_for_timeout(500)
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    capture("mobile")
    page.get_by_label("Open navigation").click()
    page.get_by_text("Settings", exact=True).click()
    expect(page.get_by_text("Save preferences")).to_be_visible()
    assert not errors, errors
    page.close()
    print("Browser workflows passed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--screenshots", action="store_true")
    args = parser.parse_args()
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel=os.getenv("BROWSER_CHANNEL") or None)
        verify(browser, args.screenshots)
        browser.close()
