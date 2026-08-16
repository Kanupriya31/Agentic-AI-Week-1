import os, json
from playwright.sync_api import sync_playwright

def main():
    errors = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width":1400,"height":1100})
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("console", lambda m: errors.append("CONSOLE ERROR: "+m.text) if m.type == "error" else None)

        page.goto("http://localhost:8934/index.html")
        print("TITLE:", page.title())
        assert "TrueUp" in page.title()

        # brand + header
        brand_text = page.inner_text("h1")
        assert brand_text.strip() == "TrueUp", brand_text
        print("Brand OK:", brand_text)

        # dark mode toggle
        page.click("#btn-theme")
        theme = page.eval_on_selector("html", "e => e.getAttribute('data-theme')")
        assert theme == "dark", theme
        print("Dark mode toggle OK:", theme)
        page.screenshot(path="/tmp/shot_dark_upload.png", full_page=True)
        page.click("#btn-theme")  # back to light
        theme = page.eval_on_selector("html", "e => e.getAttribute('data-theme')")
        assert theme == "light", theme

        # load sample data
        page.click("#btn-sample")
        page.wait_for_selector("#step-configure:not([hidden])")
        page.screenshot(path="/tmp/shot_configure.png", full_page=True)

        # enable m2o + rules for a full run
        page.check("#toggle-rules")
        page.check("#toggle-m2o")
        page.wait_for_timeout(150)

        page.click("#btn-reconcile")
        page.wait_for_selector("#step-results:not([hidden])")
        page.wait_for_timeout(300)
        page.screenshot(path="/tmp/shot_results.png", full_page=True)

        sb = page.inner_text("#scoreboard")
        print("SCOREBOARD:", sb.replace("\n"," | "))

        # results hero (ring + bars) rendered
        ring_text = page.inner_text("#results-hero")
        assert "match rate" in ring_text.lower()
        print("Results hero OK")

        # ---- apply a data correction from the diagnosis panel ----
        diag_html_before = page.inner_text("#diagnosis-list")
        print("\nDIAGNOSIS BEFORE:\n", diag_html_before[:800])

        # find a df-btn (data correction button) and click "Correct File B to match A"
        df_buttons = page.query_selector_all(".datafix-box .df-btn")
        print(f"\nFound {len(df_buttons)} data-fix buttons")
        assert len(df_buttons) > 0, "expected at least one data-correction button in diagnosis panel"

        breaks_before = page.inner_text("#scoreboard")
        # click the first "Correct File B to match A" button (2nd button in each box)
        # — this now opens a per-row preview rather than applying immediately
        clicked = False
        for btn in df_buttons:
            label = btn.inner_text()
            if "Correct File B to match A" in label:
                btn.click()
                clicked = True
                break
        assert clicked, "could not find a 'Correct File B to match A' button"
        page.wait_for_timeout(200)
        assert page.query_selector(".df-preview") is not None, "expected a per-row preview panel to open"
        page.click(".df-preview button:has-text('Apply to selected rows')")
        page.wait_for_timeout(300)

        breaks_after = page.inner_text("#scoreboard")
        print("\nSCOREBOARD BEFORE CORRECTION:", breaks_before.replace("\n"," | "))
        print("SCOREBOARD AFTER CORRECTION:", breaks_after.replace("\n"," | "))
        assert breaks_before != breaks_after, "scoreboard did not change after applying a data correction"

        # corrections panel should now be visible with download buttons
        cp_text = page.inner_text("#corrections-panel")
        print("\nCORRECTIONS PANEL:\n", cp_text[:600])
        assert "correction" in cp_text.lower()
        assert "Corrected File B" in cp_text
        assert "Original File B" in cp_text

        page.screenshot(path="/tmp/shot_results_after_correction.png", full_page=True)

        # ---- download corrected + original files, verify contents differ appropriately ----
        with page.expect_download() as dl_info:
            page.click("button:has-text('Corrected File B')")
        dl = dl_info.value
        corrected_path = "/tmp/downloaded_corrected_b.csv"
        dl.save_as(corrected_path)

        with page.expect_download() as dl_info2:
            page.click("button:has-text('Original File B')")
        dl2 = dl_info2.value
        original_path = "/tmp/downloaded_original_b.csv"
        dl2.save_as(original_path)

        with page.expect_download() as dl_info3:
            page.click("button:has-text('Changelog')")
        dl3 = dl_info3.value
        changelog_path = "/tmp/downloaded_changelog.csv"
        dl3.save_as(changelog_path)

        with open(corrected_path) as f: corrected_content = f.read()
        with open(original_path) as f: original_content = f.read()
        with open(changelog_path) as f: changelog_content = f.read()

        print("\nCORRECTED B rows:", len(corrected_content.strip().splitlines()))
        print("ORIGINAL B rows:", len(original_content.strip().splitlines()))
        print("CHANGELOG rows:", len(changelog_content.strip().splitlines()))
        assert corrected_content != original_content, "corrected and original file B should differ"
        assert len(changelog_content.strip().splitlines()) > 1, "changelog should have at least one data row"
        print("\nCHANGELOG CONTENT:\n", changelog_content)

        # dark mode on results screen too
        page.click("#btn-theme")
        page.wait_for_timeout(150)
        page.screenshot(path="/tmp/shot_results_dark.png", full_page=True)
        page.click("#btn-theme")

        # Filter out sandbox-network-only noise (the SheetJS CDN <script src>
        # tag can't resolve in this offline test sandbox — same as every prior
        # test round; the app doesn't need XLSX parsing for this CSV-only run).
        real_errors = [e for e in errors if "ERR_TUNNEL_CONNECTION_FAILED" not in e and "xlsx" not in e.lower()]
        print("\nPAGE ERRORS (raw):", errors or "NONE")
        print("PAGE ERRORS (real, excluding CDN-blocked sandbox noise):", real_errors or "NONE")
        assert not real_errors, real_errors
        browser.close()
        print("\nALL CHECKS PASSED")

if __name__ == "__main__":
    main()
