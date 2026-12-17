"""End-to-end Playwright browser QA: EN/HI/MR searches, not-sure, keyboard flow, mobile 360x740."""
from __future__ import annotations

import subprocess
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
SCREENS = ROOT / "reports" / "screens"


def main() -> int:
    SCREENS.mkdir(parents=True, exist_ok=True)
    proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8765"],
        cwd=str(ROOT),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    time.sleep(2.5)
    console_errors: list[str] = []
    page_errors: list[str] = []

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page(viewport={"width": 1280, "height": 860})
            page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
            page.on("pageerror", lambda e: page_errors.append(str(e)))

            page.goto("http://127.0.0.1:8765/", wait_until="networkidle")
            assert page.locator("#standin-banner").is_hidden(), "Stand-in banner should be hidden in submission mode!"
            assert page.locator("#browse-grid .category-card").count() == 6, "Expected 6 browse category cards"
            page.screenshot(path=str(SCREENS / "home_desktop.png"))

            # 0. Click-to-search on Browse by Life Situation card
            page.locator("#browse-grid .category-card").first.click()
            page.wait_for_selector("#panel-meaning .scheme-card", timeout=15000)
            assert page.locator("#panel-meaning .scheme-card").count() >= 1

            # 1. English search + Active filter chips & Clear all
            page.click("#filters-toggle")
            page.select_option("#filter-state", "Bihar")
            page.select_option("#filter-gender", "female")
            page.fill("#query-input", "widow, 2 children, small farm in Bihar")
            page.click("#search-btn")
            page.wait_for_selector("#active-filters .filter-chip", timeout=15000)
            assert page.locator("#active-filters .filter-chip").count() == 2, "Expected 2 active filter chips"
            page.locator("#active-filters .filter-chip").first.click()
            page.wait_for_function("document.querySelectorAll('#active-filters .filter-chip').length === 1", timeout=10000)
            assert page.locator("#active-filters .filter-chip").count() == 1, "Expected 1 chip after removing one"
            page.click("#active-filters .clear-filters-btn")
            page.wait_for_function("document.getElementById('active-filters').classList.contains('hidden')", timeout=10000)
            assert page.locator("#active-filters").is_hidden(), "Expected active-filters bar to hide after Clear all"
            assert page.locator("#panel-meaning .print-btn").first.is_visible(), "Expected Print button to be visible"
            page.locator("#panel-meaning .copy-btn").first.click()
            page.wait_for_function("document.querySelector('#panel-meaning .copy-btn')?.textContent?.includes('Copied')", timeout=5000)
            page.screenshot(path=str(SCREENS / "results_en.png"))

            # 2. Hindi search
            page.select_option("#lang-select", "hi")
            page.fill("#query-input", "मैं छोटा किसान हूँ, खेती के लिए सालाना पैसे की मदद चाहिए")
            page.click("#search-btn")
            page.wait_for_selector("#panel-meaning .scheme-card", timeout=15000)
            page.screenshot(path=str(SCREENS / "results_hi.png"))

            # 3. Marathi search
            page.select_option("#lang-select", "mr")
            page.fill("#query-input", "मी अल्पभूधारक शेतकरी आहे, शेतीसाठी वार्षिक आर्थिक मदत हवी आहे")
            page.click("#search-btn")
            page.wait_for_selector("#panel-meaning .scheme-card", timeout=15000)
            page.screenshot(path=str(SCREENS / "results_mr.png"))

            # 3b. Tamil, Bengali, Gujarati UI switch + Tamil search
            for code in ["ta", "bn", "gu"]:
                page.select_option("#lang-select", code)
                assert page.locator("#browse-grid .category-card").count() == 6
            page.select_option("#lang-select", "ta")
            page.locator("#browse-grid .category-card").first.click()
            page.wait_for_selector("#panel-meaning .scheme-card", timeout=15000)

            # 4. Not-sure screen (off-topic)
            page.select_option("#lang-select", "en")
            page.fill("#query-input", "What is the live India vs Australia cricket match score today?")
            page.click("#search-btn")
            page.wait_for_selector(".not-sure-card", timeout=15000)
            assert "CSC" in page.locator(".not-sure-card").inner_text()
            page.screenshot(path=str(SCREENS / "not_sure.png"))

            # 5. Keyboard-only flow (focus query, type, Tab to submit or click)
            page.locator("#query-input").focus()
            page.keyboard.press("Control+A")
            page.keyboard.type("street vendor needing 10000 loan")
            page.locator("#search-btn").focus()
            page.keyboard.press("Enter")
            page.wait_for_selector("#panel-meaning .scheme-card", timeout=15000)

            # 6. Mobile viewport 360x740
            page.set_viewport_size({"width": 360, "height": 740})
            page.wait_for_timeout(300)
            overflow = page.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth")
            assert not overflow, "Horizontal overflow detected at 360x740!"
            page.screenshot(path=str(SCREENS / "mobile_360.png"), full_page=True)

            browser.close()
    finally:
        proc.terminate()
        proc.wait(timeout=5)

    assert not console_errors, f"Console errors: {console_errors}"
    assert not page_errors, f"Page errors: {page_errors}"
    print("PLAYWRIGHT QA PASSED: all 3 languages, not-sure, keyboard, mobile 360x740, 0 console/page errors!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
