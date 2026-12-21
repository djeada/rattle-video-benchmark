"""Screenshot of the README line about builds without proofs, plus its bounding box."""
import json
from playwright.sync_api import sync_playwright
OUT = "/home/USER/rattle_video/build/github"
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={"width": 1920, "height": 1080}, device_scale_factor=2, color_scheme="dark", locale="en-US")
    page = ctx.new_page()
    page.goto("https://github.com/anthropics/rattle/tree/main/rattle", wait_until="networkidle", timeout=60000)
    page.wait_for_timeout(1500)
    t = page.locator("p:has-text('makes no guarantees for these builds')").first
    t.scroll_into_view_if_needed()
    page.evaluate("window.scrollBy(0, -320)")
    page.wait_for_timeout(600)
    page.screenshot(path=f"{OUT}/readme-unproved.png")
    bb = t.bounding_box()
    json.dump({"box": bb, "title": page.title(), "url": page.url}, open(f"{OUT}/unproved.json", "w"), indent=1)
    print(bb, page.title())
    b.close()
