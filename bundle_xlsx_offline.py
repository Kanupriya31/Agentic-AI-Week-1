#!/usr/bin/env python3
"""
bundle_xlsx_offline.py
-----------------------
TrueUp loads its XLSX/XLS parser (SheetJS) from a CDN:

    <script src="https://cdnjs.cloudflare.com/ajax/libs/xlsx/0.18.5/xlsx.full.min.js"></script>

That's a deliberate choice for a single-file, no-build-step app — but it
means XLSX support needs internet access the first time the page loads.
CSV/TSV/TXT never need it.

If you want a copy of TrueUp that works fully offline, including XLSX,
run this script *once*, from a machine with internet access:

    python3 bundle_xlsx_offline.py trueup.html trueup_offline.html

It downloads the exact pinned SheetJS build and splices it directly into
the HTML in place of the <script src="..."> tag, producing a single file
with zero external dependencies. Nothing else about the app changes.

Why this isn't done for you automatically: the sandbox this app was built
in has no outbound access to npm or cdnjs (both return 403 there), so the
library genuinely cannot be fetched and embedded server-side as part of
this submission. This script is the honest way to close that gap — on
your own machine, where the fetch will actually succeed.
"""
import re
import sys
import urllib.request

XLSX_URL = "https://cdnjs.cloudflare.com/ajax/libs/xlsx/0.18.5/xlsx.full.min.js"
SCRIPT_TAG_RE = re.compile(
    r'<script src="https://cdnjs\.cloudflare\.com/ajax/libs/xlsx/[^"]+"></script>'
)


def main():
    if len(sys.argv) != 3:
        print("Usage: python3 bundle_xlsx_offline.py <input.html> <output.html>")
        sys.exit(1)

    src_path, out_path = sys.argv[1], sys.argv[2]

    with open(src_path, "r", encoding="utf-8") as f:
        html = f.read()

    if not SCRIPT_TAG_RE.search(html):
        print(f"Could not find the SheetJS <script src> tag in {src_path}.")
        print("Has this file already been bundled, or is it a different version of TrueUp?")
        sys.exit(1)

    print(f"Fetching {XLSX_URL} ...")
    with urllib.request.urlopen(XLSX_URL, timeout=30) as resp:
        lib_code = resp.read().decode("utf-8")
    print(f"Downloaded {len(lib_code):,} bytes.")

    inline_tag = f"<script>\n{lib_code}\n</script>"
    new_html = SCRIPT_TAG_RE.sub(inline_tag, html, count=1)

    with open(out_path, "w", encoding="utf-8") as f:
        f.write(new_html)

    print(f"Wrote {out_path} — fully offline, XLSX included, single file, no other changes.")


if __name__ == "__main__":
    main()
