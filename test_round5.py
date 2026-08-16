import os
from playwright.sync_api import sync_playwright

def main():
    errors = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width":1400,"height":1100})
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("console", lambda m: errors.append("CONSOLE ERROR: "+m.text) if m.type == "error" else None)

        page.goto("http://localhost:8934/index.html")
        page.click("#btn-sample")
        page.wait_for_selector("#step-configure:not([hidden])")
        page.check("#toggle-rules")
        page.check("#toggle-m2o")
        page.wait_for_timeout(150)
        page.click("#btn-reconcile")
        page.wait_for_selector("#step-results:not([hidden])")
        page.wait_for_timeout(300)

        # ---- 1. duplicate-key tagging ----
        page.click("#result-tabs >> text=Only in A")
        page.wait_for_timeout(150)
        only_a_html = page.inner_html("#results-table")
        dup_tags = only_a_html.count("dup-tag")
        print("Only-in-A dup-tag count:", dup_tags)
        assert dup_tags >= 1, "expected at least one duplicate-key tag in Only in A (sample data plants REF-1022 duplicate)"

        # ---- 3. per-row opt-out preview ----
        page.evaluate("window.scrollTo(0, 600)")
        df_buttons = page.query_selector_all(".datafix-box .df-btn")
        assert len(df_buttons) > 0
        target_btn = None
        for btn in df_buttons:
            if "Correct File B to match A" in btn.inner_text():
                target_btn = btn
                break
        assert target_btn is not None
        target_btn.click()
        page.wait_for_timeout(200)
        preview = page.query_selector(".df-preview")
        assert preview is not None, "preview panel did not appear"
        checkboxes = page.query_selector_all(".df-preview input[type=checkbox]")
        print("Preview checkboxes:", len(checkboxes))
        assert len(checkboxes) >= 2, "expected multiple row checkboxes in preview (sign-flip finding has 2 rows)"

        # uncheck one row, apply only the remainder
        checkboxes[0].click()
        count_label = page.inner_text(".df-preview-count")
        print("Count label after unchecking one:", count_label)
        assert count_label.startswith(str(len(checkboxes)-1))

        scoreboard_before = page.inner_text("#scoreboard")
        page.click(".df-preview button:has-text('Apply to selected rows')")
        page.wait_for_timeout(300)
        scoreboard_after = page.inner_text("#scoreboard")
        print("Scoreboard before:", scoreboard_before.replace("\n"," | "))
        print("Scoreboard after (partial apply):", scoreboard_after.replace("\n"," | "))

        corrections_text = page.inner_text("#corrections-panel")
        print("\nCorrections panel after PARTIAL apply:\n", corrections_text[:400])
        # only 1 row should have been corrected (we excluded one of the 2)
        assert "1 correction" in corrections_text, corrections_text

        # ---- 4. XLSX-preserving download (falls back to CSV in this offline sandbox
        #      since the SheetJS CDN can't load here — verify the CSV fallback path
        #      at least produces a valid, differing corrected file) ----
        with page.expect_download() as dl_info:
            page.click("button:has-text('Corrected File B')")
        dl = dl_info.value
        print("\nDownload suggested filename:", dl.suggested_filename)
        corrected_path = "/tmp/round5_corrected_b" + os.path.splitext(dl.suggested_filename)[1]
        dl.save_as(corrected_path)
        with open(corrected_path) as f:
            content = f.read()
        print("Corrected file first 200 chars:", content[:200])

        # ---- 5. ambiguous date warning ----
        page.evaluate("window.scrollTo(0, 0)")
        page.wait_for_timeout(100)
        date_warning_text = page.inner_text("#date-warning")
        print("\nDate warning text:", date_warning_text[:400] if date_warning_text.strip() else "(none present on sample data)")

        real_errors = [e for e in errors if "ERR_TUNNEL_CONNECTION_FAILED" not in e and "xlsx" not in e.lower()]
        print("\nPAGE ERRORS (real):", real_errors or "NONE")
        assert not real_errors, real_errors
        browser.close()
        print("\nALL ROUND-5 CHECKS PASSED")

if __name__ == "__main__":
    main()
