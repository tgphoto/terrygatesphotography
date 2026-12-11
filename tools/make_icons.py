#!/usr/bin/env python3
"""Make the PNG icons from favicon.svg: favicon-32.png (32px fallback for browsers without SVG icons) and
apple-touch-icon.png (180px, for iPhone home screens). Renders the SVG in Chrome, so the icons match it.

Run from the site root after changing favicon.svg:  python3 tools/make_icons.py
"""
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
ICONS = {"favicon-32.png": 32, "apple-touch-icon.png": 180}


def main():
    svg = (ROOT / "favicon.svg").read_text(encoding="utf-8")
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path="/usr/bin/google-chrome")
        for name, size in ICONS.items():
            page = browser.new_page(viewport={"width": size, "height": size})
            page.set_content(f'<style>html,body{{margin:0}}svg{{display:block;width:{size}px;height:{size}px}}</style>{svg}')
            page.screenshot(path=str(ROOT / name))
            page.close()
            print("wrote", name, f"{size}x{size}")
        browser.close()


if __name__ == "__main__":
    main()
