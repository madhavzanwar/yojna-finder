"""Render docs/diagram/*.html to 2x PNGs in docs/ using Playwright."""
from __future__ import annotations

from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent


def main() -> None:
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1220, "height": 740}, device_scale_factor=2)

        for name, w, h in [("architecture", 1120, 680), ("workflow", 1180, 700)]:
            html_path = ROOT / "docs" / "diagram" / f"{name}.html"
            out_path = ROOT / "docs" / f"{name}.png"
            page.set_viewport_size({"width": w, "height": h})
            page.goto(html_path.as_uri(), wait_until="networkidle")
            page.wait_for_timeout(500)
            page.locator("#stage").screenshot(path=str(out_path))
            print(f"Rendered {out_path}")

        browser.close()


if __name__ == "__main__":
    main()
