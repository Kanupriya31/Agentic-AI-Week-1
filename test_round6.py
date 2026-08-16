import os
from playwright.sync_api import sync_playwright

def main():
    errors = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width":1400,"height":1200})
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("console", lambda m: errors.append("CONSOLE ERROR: "+m.text) if m.type == "error" else None)

        page.goto("http://localhost:8934/index.html")

        # ---- 1. XLSX graceful-degradation notice (CDN is blocked in this sandbox) ----
        notice_hidden = page.eval_on_selector("#xlsx-notice", "e => e.hidden")
        print("XLSX notice hidden?", notice_hidden, "(expect False in this offline sandbox)")
        assert notice_hidden == False, "expected the XLSX notice to be visible since the CDN is blocked here"
        notice_text = page.inner_text("#xlsx-notice")
        print("Notice text:", notice_text[:150])

        # ---- load sample + run with rules + m2o ----
        page.click("#btn-sample")
        page.wait_for_selector("#step-configure:not([hidden])")
        page.check("#toggle-rules")
        page.check("#toggle-m2o")
        page.wait_for_timeout(150)

        # ---- 2. per-rule transform-override checkboxes present (replacing old single "Loose" box) ----
        rule_overrides = page.query_selector_all("#rules-tbody tr:first-child .rule-key-chip")
        print("Rule-1 override chip count (key fields + 4 transform toggles):", len(rule_overrides))
        # second rule should be the "loose" preset with ignoreCase/alnum/trim checked
        second_row_checkboxes = page.query_selector_all("#rules-tbody tr:nth-child(2) td:nth-child(5) input[type=checkbox]")
        checked_states = [cb.is_checked() for cb in second_row_checkboxes]
        print("Rule-2 (loose preset) override checkbox states [trim, ignoreCase, alnum, leadingZero]:", checked_states)
        assert checked_states == [True, True, True, False], checked_states

        page.click("#btn-reconcile")
        page.wait_for_selector("#step-results:not([hidden])")
        page.wait_for_timeout(300)

        sb = page.inner_text("#scoreboard")
        print("\nSCOREBOARD:", sb.replace("\n"," | "))

        # ---- 3. weak findings section present and collapsed by default ----
        weak_section = page.query_selector(".weak-findings")
        if weak_section:
            is_open = page.eval_on_selector(".weak-findings", "e => e.hasAttribute('open')")
            print("Weak findings section present, open by default?", is_open)
            assert not is_open, "weak findings should be collapsed by default"
            summary_text = page.inner_text(".weak-findings summary")
            print("Weak findings summary:", summary_text)
        else:
            print("No weak findings surfaced on this dataset (acceptable — not guaranteed to exist every run)")

        # ---- 4. recon certificate export ----
        with page.expect_download() as dl_info:
            page.click("#btn-export-certificate")
        dl = dl_info.value
        cert_path = "/tmp/trueup_certificate.html"
        dl.save_as(cert_path)
        with open(cert_path) as f:
            cert_html = f.read()
        print("\nCertificate size:", len(cert_html), "bytes")
        assert "Reconciliation Certificate" in cert_html
        assert "internal_ledger.csv" in cert_html
        assert "bank_statement.csv" in cert_html
        assert "Match rate" in cert_html
        assert "sample data" in cert_html  # sha256 field should note sample data, not a real hash
        print("Certificate contains expected sections: OK")

        # ---- 5. apply a data correction, re-export certificate, confirm it reflects the correction ----
        df_buttons = page.query_selector_all(".datafix-box .df-btn")
        clicked = False
        for btn in df_buttons:
            if "Correct File B to match A" in btn.inner_text():
                btn.click(); clicked = True; break
        assert clicked
        page.wait_for_timeout(200)
        page.click(".df-preview button:has-text('Apply to selected rows')")
        page.wait_for_timeout(300)

        with page.expect_download() as dl_info2:
            page.click("#btn-export-certificate")
        dl2 = dl_info2.value
        cert_path2 = "/tmp/trueup_certificate_after_correction.html"
        dl2.save_as(cert_path2)
        with open(cert_path2) as f:
            cert_html2 = f.read()
        assert "Data corrections applied this session" in cert_html2
        assert "correction" in cert_html2.lower()
        assert "None — results reflect the files exactly as loaded." not in cert_html2
        print("Certificate after correction correctly lists the applied correction: OK")

        real_errors = [e for e in errors if "ERR_TUNNEL_CONNECTION_FAILED" not in e and "xlsx" not in e.lower()]
        print("\nPAGE ERRORS (real):", real_errors or "NONE")
        assert not real_errors, real_errors
        browser.close()
        print("\nALL ROUND-6 CHECKS PASSED")

if __name__ == "__main__":
    main()
