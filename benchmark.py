import time
from playwright.sync_api import sync_playwright

def run(n):
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width":1400,"height":1000})
        page.goto("http://localhost:8934/index.html")

        t0 = time.time()
        page.set_input_files("#file-a", f"/tmp/bench_a_{n}.csv")
        page.set_input_files("#file-b", f"/tmp/bench_b_{n}.csv")
        page.wait_for_selector("#step-configure:not([hidden])")
        t_parsed = time.time()

        page.click("#btn-reconcile")
        page.wait_for_selector("#step-results:not([hidden])")
        page.wait_for_timeout(50)
        t_reconciled = time.time()

        sb = page.inner_text("#scoreboard")
        browser.close()
        return {
            "n": n,
            "parse_s": round(t_parsed - t0, 2),
            "reconcile_s": round(t_reconciled - t_parsed, 2),
            "total_s": round(t_reconciled - t0, 2),
            "scoreboard": sb.replace("\n", " | ")
        }

for n in [150000]:
    r = run(n)
    print(f"n={r['n']:>6}  parse={r['parse_s']:>6}s  reconcile={r['reconcile_s']:>6}s  total={r['total_s']:>6}s  | {r['scoreboard']}")
