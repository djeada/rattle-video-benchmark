"""Screenshots of the Rattle repo page (dark theme, 2x) and the bounding boxes of the README promises."""
import json
from playwright.sync_api import sync_playwright

OUT = "/home/USER/rattle_video/build/github"
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={"width": 1920, "height": 1080}, device_scale_factor=2, color_scheme="dark", locale="en-US")
    page = ctx.new_page()
    page.goto("https://github.com/anthropics/rattle", wait_until="networkidle", timeout=60000)
    page.wait_for_timeout(1500)
    for sel in ["button:has-text('Reject')", "button:has-text('Accept')"]:
        try:
            page.locator(sel).first.click(timeout=1000)
        except Exception:
            pass
    page.screenshot(path=f"{OUT}/top.png")
    info = {"stars": None, "boxes": {}}
    try:
        info["stars"] = page.locator("#repo-stars-counter-star").first.inner_text(timeout=2000)
    except Exception:
        pass
    # scroll so the three goal bullets are in the middle of the viewport
    target = page.locator("text=Fast compilation").first
    target.scroll_into_view_if_needed()
    page.evaluate("window.scrollBy(0, -250)")
    page.wait_for_timeout(500)
    page.screenshot(path=f"{OUT}/readme-goals.png")
    for name in ["Correctness", "Fast compilation", "Fast binaries"]:
        li = page.locator(f"li:has(strong:text-is('{name}'))").first
        bb = li.bounding_box()
        info["boxes"][name] = bb
    info["title"] = page.title()
    json.dump(info, open(f"{OUT}/boxes.json", "w"), indent=1)
    print(json.dumps(info, indent=1))
    b.close()
