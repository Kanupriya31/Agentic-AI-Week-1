import os
from playwright.sync_api import sync_playwright
from PIL import Image

CWD = os.path.dirname(os.path.abspath(__file__))
FRAMES_DIR = "/tmp/trueup_frames2"
os.makedirs(FRAMES_DIR, exist_ok=True)
frames = []

def snap(page, name, hold=1):
    path = os.path.join(FRAMES_DIR, f"{len(frames):02d}_{name}.png")
    page.screenshot(path=path)
    for _ in range(hold):
        frames.append(path)

def main():
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width":1280,"height":900})
        page.goto("http://localhost:8934/trueup.html")
        page.wait_for_timeout(200)
        snap(page, "landing", hold=3)

        page.click("#btn-sample")
        page.wait_for_selector("#step-configure:not([hidden])")
        page.wait_for_timeout(200)
        page.check("#toggle-rules")
        page.check("#toggle-m2o")
        page.wait_for_timeout(300)

        page.click("#btn-reconcile")
        page.wait_for_selector("#step-results:not([hidden])")
        page.wait_for_timeout(400)
        snap(page, "results", hold=3)

        page.evaluate("window.scrollTo(0, 700)")
        page.wait_for_timeout(200)
        snap(page, "diagnosis", hold=2)

        # open the per-row preview (new) on the sign-flip finding
        for btn in page.query_selector_all(".datafix-box .df-btn"):
            if "Correct File B to match A" in btn.inner_text():
                btn.click()
                break
        page.wait_for_timeout(300)
        page.evaluate("""
          () => {
            const box = document.querySelector('.df-preview');
            if (box) box.scrollIntoView({block:'center'});
          }
        """)
        page.wait_for_timeout(150)
        snap(page, "preview_checkboxes", hold=4)

        # uncheck one row to show the opt-out, then apply
        cbs = page.query_selector_all(".df-preview input[type=checkbox]")
        if len(cbs) > 1:
            cbs[0].click()
            page.wait_for_timeout(200)
            snap(page, "preview_unchecked", hold=3)

        page.click(".df-preview button:has-text('Apply to selected rows')")
        page.wait_for_timeout(400)
        page.evaluate("window.scrollTo(0, 0)")
        page.wait_for_timeout(150)
        snap(page, "after_correction", hold=4)

        page.evaluate("window.scrollTo(0, 480)")
        page.wait_for_timeout(150)
        snap(page, "corrections_panel", hold=4)

        # recon certificate export (new)
        page.evaluate("document.querySelector('#btn-export-certificate').scrollIntoView({block:'center'})")
        page.wait_for_timeout(150)
        with page.expect_download():
            page.click("#btn-export-certificate")
        page.wait_for_timeout(200)
        snap(page, "certificate_export", hold=4)

        # show duplicate-key tagging in Only-in-A
        page.evaluate("window.scrollTo(0, 0)")
        page.click("#result-tabs >> text=Only in A")
        page.wait_for_timeout(200)
        page.evaluate("document.querySelector('#results-table').scrollIntoView({block:'center'})")
        page.wait_for_timeout(150)
        snap(page, "dup_tag", hold=3)

        page.evaluate("window.scrollTo(0, 0)")
        page.click("#btn-theme")
        page.wait_for_timeout(300)
        snap(page, "dark_mode", hold=4)
        page.click("#btn-theme")
        page.wait_for_timeout(200)

        browser.close()

    images = [Image.open(f).convert("P", palette=Image.ADAPTIVE, colors=200) for f in frames]
    out = "/home/claude/reconcile/trueup_demo.gif"
    images[0].save(out, save_all=True, append_images=images[1:], duration=900, loop=0, optimize=True)
    print("Saved", out, "size:", os.path.getsize(out))

if __name__ == "__main__":
    main()
