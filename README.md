# TrueUp

**Reconciliation software that identifies not only where two datasets disagree, but why.**

![TrueUp interface](trueup_demo.gif)

---

## Overview

TrueUp is a browser-based reconciliation tool for comparing two tabular datasets — a general ledger against a bank statement, a vendor feed against an internal system, or any two record sets that should agree but do not. It runs entirely as a single, self-contained HTML file: no installation, no server, no account, and no data transmission of any kind. All processing occurs locally, in the browser.

Where conventional reconciliation tools report *that* two records disagree, TrueUp classifies *why* they disagree — distinguishing a currency-formatting difference from a sign-convention error, a settlement-timing convention from a duplicate-key defect, and a rounding artifact from a foreign-exchange conversion. Each classification is derived from an explainable, deterministic rule rather than a statistical or machine-learning estimate, so that every finding can be independently verified.

## The Problem

Manual reconciliation is a recurring operational burden in finance and accounting functions. The tooling landscape available to address it splits into two categories, each with material shortcomings:

| Category | Representative products | Limitation |
|---|---|---|
| Enterprise reconciliation platforms | BlackLine, Trintech, ReconArt | High cost, extended implementation timelines, and IT provisioning requirements that are disproportionate for a single team or a single recurring task. |
| Generic file-comparison tools | Text-diff utilities, spreadsheet formulas | Compare text rather than records. A single differently formatted date, currency symbol, or reordered row produces a false discrepancy. |

No widely available tool occupies the space between these two extremes: record-level reconciliation with a genuine transformation layer applied before comparison. TrueUp is built to fill that gap, informed directly by the operational experience of performing this reconciliation manually, on a weekly basis, in a banking environment.

The more consequential observation from that experience is that identifying a discrepancy is the straightforward part of the task; determining its root cause is where the majority of manual effort is spent. A report of one hundred and eighty-seven discrepancies is not, by itself, actionable. A report stating that one hundred and forty-two of them share a common two-day settlement convention is.

## Getting Started

TrueUp requires no installation or configuration.

1. Open `trueup.html` in any modern web browser (Chrome, Firefox, Safari, or Edge).
2. Load two files using the upload controls, or select **Try it with sample data** to load a preconfigured demonstration dataset.
3. Supported file formats: `.csv`, `.xlsx`, `.xls`, `.tsv`, `.txt`.
4. A light/dark theme toggle is available in the header; the selected preference is retained across sessions.

No data is transmitted to any server at any point in this workflow. All parsing, matching, and diagnostic computation occur within the browser's JavaScript runtime.

## Suggested-Workflow Coverage

This project was built as a Path B submission — a custom application rather than the Path A Streamlit clone — so the table below maps the assignment's suggested workflow to what TrueUp actually implements, item by item, including the one item deliberately left out and why.

| Suggested step | How TrueUp addresses it |
|---|---|
| Load a CSV dataset into your application | Direct CSV/TSV/plain-text loading via drag-and-drop or file picker, with XLSX/XLS support layered on top. Two ready-to-use sample files (`internal_ledger.csv`, `bank_statement.csv`) are included for a live walkthrough. |
| Use AI coding tools to generate a Streamlit UI | Built with AI-assisted, prompt-driven development throughout — the same underlying practice, applied to a self-contained HTML/CSS/JS interface instead of a Streamlit app. This was a deliberate substitution, not an omission: Path B explicitly permits a custom application, and a zero-install, zero-backend, single-file deliverable is a better fit for a reconciliation tool whose entire value proposition is that a user's files never leave their machine. |
| Add charts, filters, tables, and visualizations | All four are present: a match-rate ring, a bucket-breakdown chart, and a "breaks by field" chart (three charts total, each color-checked for colorblind-safe separation and contrast); a free-text filter above the results table, scoped to whichever tab is active; and structured tables throughout — the results table, the corrections table, and the field-mapping table. |
| Improve the UX through iterative prompting | The entire application was built this way — directed rounds of scope, build, and verification against an automated regression suite, documented turn by turn in the submitted project documentation. |
| Experiment with additional analysis workflows | Several analysis modes beyond a basic diff: many-to-one matching (one payment against several invoices), rule-based waterfall matching (a priority-ordered fallback list of match rules), and a diagnosis engine that separately detects sign-convention flips, digit transposition, constant offsets, constant ratios, settlement-lag timing, and formatting-only differences. |
| Optionally add AI-powered interactions or summaries | Addressed in spirit, not literally: the diagnosis panel opens with a one-line plain-English synopsis, generated by ranking the findings that are already on screen. It is deliberately a deterministic summary rather than a live model call — the application's central design constraint is that every finding must be independently verifiable by a finance user, and a network-dependent AI call would also break the "your files never leave the browser" guarantee that is the rest of the tool's core pitch. This tradeoff is discussed further in `TECHNICAL_DOCUMENTATION.md`. |

## Core Capabilities

### File Handling and Privacy

CSV, TSV, and plain-text files are parsed using a dependency-free, hand-written parser and function with no external network access under any condition. XLSX and XLS files are parsed using the SheetJS library, loaded from a public content delivery network at runtime; this is the only external dependency in the application, and its behavior in constrained network environments is addressed under **Scope and Limitations**.

No uploaded file, in any format, is transmitted off the local machine at any point.

### Composite Key Matching and Field-Level Transformation

Records are matched using a composite key composed of one or more mapped columns, so that matching is independent of row order. Column mapping is proposed automatically on file load and is fully user-editable.

Each mapped field — key or comparison — supports an independent set of transformations, applied before comparison and never applied to the underlying data:

| Transformation | Effect |
|---|---|
| Trim | Removes leading and trailing whitespace. |
| Ignore case | Performs a case-insensitive comparison. |
| Numeric | Parses the value as a number, tolerant of currency symbols, thousands separators, and parentheses notation for negative values. |
| Strip leading zeros | Normalizes numeric identifiers such as account or reference numbers. |
| Date normalization | Parses common date formats into a canonical representation for comparison. |
| Alphanumeric only | Removes all non-alphanumeric characters, for comparing identifiers that differ only in punctuation. |

A configurable numeric tolerance allows near-equal values (for example, sub-cent rounding differences) to be treated as matching without being flagged.

Date parsing defaults to a month-first interpretation. When a date value is genuinely ambiguous under both common conventions — for example, `03/04/2026`, where both day-first and month-first readings are valid calendar dates — TrueUp displays a warning identifying the affected field and the ambiguous values, and allows the interpretation to be switched to day-first for that field only, without affecting any other field. This check applies to fields used in the match key as well as fields used only for comparison.

### Result Classification

Every record is classified into one of five categories following a reconciliation pass: matched, value break (matched on key, but one or more compared fields disagree), many-to-one group, present only in File A, or present only in File B. A live scoreboard, a match-rate indicator, and a per-category breakdown chart summarize the result set.

Duplicate keys are identified explicitly rather than resolved silently. Any record whose composite key occurs more than once within its source file is labeled accordingly in the results view and in the corresponding export, since a duplicate key in a reconciliation context is frequently indicative of an underlying data-quality issue rather than an expected condition.

### Diagnostic Engine

Rather than presenting an undifferentiated list of discrepancies, TrueUp groups value breaks by underlying cause. Each detector is a closed-form, deterministic rule, chosen deliberately over a probabilistic or model-based approach so that every finding is independently verifiable by inspection.

| Pattern | Example finding |
|---|---|
| Settlement lag | Four of four breaks in this field are exactly two days later in File B, consistent with a T+2 settlement convention rather than a data error. |
| Constant offset | Three of ten breaks are each higher by exactly 2.50, consistent with a single fixed fee rather than three independent discrepancies. |
| Constant ratio | Three of ten breaks are consistently 1.180 times the compared value, consistent with a foreign-exchange conversion, a tax rate, or a currency-unit mismatch. |
| Sign convention | Two of ten breaks are equal in magnitude and opposite in sign, consistent with a debit/credit convention mismatch between systems. |
| Digit transposition | Two of ten breaks share an identical set of digits in a different order (for example, 1234 compared with 1243) — the most common manual data-entry error in financial records. |
| Orphaned pair | Two records, one unmatched in each file, share an identical key once punctuation and case are normalized, indicating a formatting mismatch rather than a genuinely missing record. |
| Format noise | A field-level difference (whitespace, case, leading zeros, number formatting, or date formatting) that a one-click transformation resolves and immediately re-verifies. |
| Rounding noise | All breaks fall within a specified small tolerance, consistent with floating-point or sub-cent rounding rather than a substantive discrepancy. |

Every classification is computed at runtime from the actual result set; no pattern is hard-coded to any specific dataset, including the bundled demonstration data.

Two of the detectors above — constant ratio and format noise — apply a confidence threshold before reporting a finding in the primary list. Patterns that are detected but fall below that threshold are not discarded: they are retained in a separate, collapsed **Weaker Signals** section, clearly labeled as lower-confidence, so that a reviewer can access them deliberately without the primary findings list being diluted by borderline cases.

### Data Correction Workflow

Certain diagnostic findings — sign convention, digit transposition, constant offset, constant ratio, and settlement lag — support a second class of action beyond adjusting matching configuration: applying the correction directly to the underlying data.

Selecting a correction direction (for example, "Correct File B to match File A") opens a review interface listing every affected row, its current value, and its proposed value, with an independent selection control for each row. No correction is applied until the reviewer confirms the selection. Upon confirmation, TrueUp updates only the selected records in memory, records the change in a changelog, and re-executes the full reconciliation so the updated result set is immediately visible.

Three outputs are available following any correction:

- **Corrected file** — the working copy, with all applied corrections, exported in the original file format (XLSX uploads produce XLSX output; CSV uploads produce CSV output).
- **Original file** — an unmodified snapshot of the file exactly as uploaded, which corrections never modify.
- **Changelog** — a complete, independent record of every change applied, suitable for audit purposes.

This capability is deliberately distinct from a configuration-level fix. A configuration fix changes how two already-differing values are interpreted; a data correction changes the record itself, on the basis that the diagnostic engine has already established the correct value from the counterpart file. Because a diagnostic finding characterizes a cluster of records in aggregate rather than certifying each individual row, the review step exists specifically to allow exclusion of any row that does not warrant the correction, notwithstanding the aggregate pattern.

### Reconciliation Certificate

A single control generates a standalone, self-contained HTML summary suitable for retention or distribution as an audit record. The certificate includes: the identity of each source file, including a SHA-256 hash of the exact bytes uploaded (computed client-side, so it attests to the actual data processed rather than a filename or a claim); the complete matching configuration used, including every transformation, tolerance, rule, and rule-level override; the full result scoreboard; every diagnostic finding, including weaker signals; every correction applied during the session; a generation timestamp; and an explicit statement of scope describing what the certificate does and does not attest to.

### Many-to-One Matching

Disabled by default; enabled with a single control. This capability resolves cases in which a single record on one side corresponds to the sum of several records on the other side — for example, one payment covering several invoices, or several partial payments covering one invoice.

Many-to-one matching executes after standard key-based matching, operating only on records that remain unmatched. It performs a bounded, depth-first subset-sum search, constrained by a configurable maximum group size and a fixed search-step budget, to guarantee responsive behavior regardless of input size. The search may optionally be scoped to a shared grouping field (for example, a counterparty identifier), which both narrows the search space and reduces the likelihood of a coincidental numeric match. Results are presented in a dedicated view showing the anchor record, every matched group member, the target and actual sums, and the resulting difference.

### Rule-Based (Waterfall) Matching

Disabled by default. Production reconciliation processes typically apply a sequence of matching rules of decreasing strictness rather than a single rule — an exact match first, followed by progressively more permissive matching for whatever remains unmatched. TrueUp supports this pattern directly: an ordered list of rules may be defined, each specifying its own subset of key fields, its own tolerance override, and its own independently configurable key-transformation overrides (trim, ignore case, alphanumeric-only, strip leading zeros), applied only to that rule's key-construction step.

A record is matched by the first rule in sequence for which it finds a corresponding record; unmatched records fall through to subsequent rules and, ultimately, to the standard unmatched categories. Every matched record and value break is labeled with the rule that produced the match, preserving a complete audit trail of match strictness across the result set.

### Workflow Utilities

- **Saved configuration profiles** — the complete matching configuration (column mapping, key fields, transformations, tolerance) can be saved and reloaded in a single action, for reconciliations performed on a recurring basis. Profiles are stored in browser local storage.
- **Sample dataset generator** — produces a ledger-and-bank-statement pair with a comprehensive set of programmatically constructed discrepancies (settlement lag, currency formatting, constant fee offset, constant foreign-exchange ratio, sign convention error, whitespace and case noise, digit transposition, rounding noise, a duplicate key, punctuation-only mismatches, genuinely unmatched records, and a many-to-one payment group), used for demonstration and for the primary automated test suite.

## Design

The interface implements a complete light and dark theme system, applied consistently across all views, with the active preference retained between sessions. The visual language is deliberately restrained: a neutral ink-and-surface palette, a single accent hue, flat fills with no gradients or decorative shadows, and system typography throughout — chosen so the interface reads as a considered product rather than a template. Color is treated as encoding, not decoration: every categorical, status, and accent value is drawn from a single validated palette checked by an automated script against colorblind-safe separation (simulated protanopia and deuteranopia), minimum contrast, and lightness-band thresholds, so no hue is chosen by eye.

Results are presented through three coordinated visualizations rather than raw counts alone: a match-rate ring, a per-bucket breakdown (matched, value breaks, many-to-one, only-in-A, only-in-B), and a "breaks by field" chart that ranks which mapped columns concentrate the disagreements — turning the diagnosis from a flat list into a picture of where the problem actually lives. Iconography is implemented as inline vector graphics rather than emoji, and status coloring (matched, break, unmatched, many-to-one) follows the same accessible color system consistently throughout the interface, including diagnostic severity indicators.

## Validation and Testing

### Automated Regression Testing

The application is verified using a headless-browser (Playwright) test suite covering file loading, column mapping, all matching modes, the diagnostic engine, the correction workflow, export functionality, and theme behavior. This suite is executed after every functional change and must pass in full prior to any release.

### Blind Adversarial Stress Test

Beyond functional testing against the demonstration dataset — which was constructed to exercise every diagnostic pattern by design — the application was validated against an independently constructed adversarial dataset. This dataset (approximately 320 records) was generated using randomized, per-field distortions from a random seed fixed prior to any review of the application's output, and the corresponding ground-truth answer key was consulted only after the application had produced its results.

Result: eight of nine finding categories achieved zero false positives and zero missed detections against this uncurated dataset, including successful identification of all four many-to-one groups present in the data. This test identified one genuine defect — the constant-ratio detector could, in rare cases, be triggered by unrelated records whose ratio coincidentally rounded to the same value near 1.0 — which was corrected by requiring additional corroborating records specifically within that range. Full methodology, dataset construction logic, and results are documented in `stress_test/STRESS_TEST_REPORT.md`.

### Performance Benchmark

End-to-end performance (file parsing, matching, and diagnosis) was measured using Playwright-timed headless-browser execution against synthetic datasets of up to 150,000 records per file: approximately 2.7 seconds for the full pipeline at that scale. The matching engine is implemented as a hash join and exhibits linear scaling behavior across all tested sizes, with no observed performance cliff. For a client-side application with no backend, the practical constraint at scale is available browser memory rather than algorithmic complexity.

## Repository Structure

```
trueup.html                      Application (identical to index.html; canonical entry point)
index.html                       Application source (working copy)
README.md                        This document
TECHNICAL_DOCUMENTATION.md       Engineering design rationale and architecture notes
internal_ledger.csv / .xlsx      Sample dataset, File A
bank_statement.csv / .xlsx       Sample dataset, File B
bundle_xlsx_offline.py           Utility to embed the XLSX parsing library for fully offline use
benchmark.py                     Performance benchmark script
make_demo_gif.py                 Demonstration recording script
test_new_features.py             Automated regression suite
test_round5.py                   Automated regression suite
test_round6.py                   Automated regression suite
stress_test/                     Blind adversarial validation package and report
```

## Roadmap

1. **Date-window matching** — matching within a configurable day range, so that a settlement-timing pattern resolves at the match-key level rather than surfacing as a flagged value break.
2. **Duplicate-key drill-down and per-column break heatmap.**
3. **Per-field, per-rule transformation overrides** — extending the current per-rule override model to individual field granularity within a single rule.
4. **Validation against production data** — the adversarial stress test and the performance benchmark establish resilience to randomized synthetic conditions; validation against real production data, with its own correlations and irregularities, remains the appropriate next milestone.

Explicitly out of scope for this release: persistent storage, authentication, multi-user support, and live API connectivity. Each would introduce material implementation risk without a corresponding benefit to the tool's core use case as a single-session, local reconciliation utility.

## Scope and Limitations

TrueUp is provided as a functional prototype. The following limitations are stated explicitly and should be understood before relying on this tool for any process where the outcome has material consequence.

- **Diagnostic and confidence thresholds are heuristic.** Detection thresholds (for example, the proportion of a field's breaks a pattern must explain, or the number of corroborating records required near a ratio of 1.0) are engineering judgments informed by adversarial testing, not statistically derived guarantees. A finding based on a small number of records warrants independent review regardless of the confidence tier in which it appears.
- **Correction direction is a business judgment, not an automated inference.** The tool identifies which value differs and why, and copies a known value from the counterpart file when a correction is applied; it does not determine which system constitutes the authoritative source of truth. That determination remains the responsibility of the user.
- **Many-to-one matching is a bounded heuristic search, not an exhaustive solver.** The underlying subset-sum problem is NP-hard in the general case. The implementation processes one direction at a time, limits the candidate pool size, and applies a fixed search-step budget to guarantee responsiveness. It reliably identifies common cases and is not intended as a general-purpose combinatorial optimizer.
- **Rule-based transformation overrides apply at the rule level, not the individual-field level.** A rule's override configuration applies uniformly to every key field within that rule.
- **Result tables display up to 200 rows.** Complete result sets, regardless of size, are available through CSV or XLSX export.
- **XLSX and XLS support depends on a runtime library loaded from a public content delivery network.** CSV, TSV, and plain-text support has no external dependency and functions fully offline under all conditions. If the XLSX library fails to load — for example, due to a restricted network environment — the application displays this condition explicitly rather than failing without explanation; CSV-based workflows are unaffected. The included `bundle_xlsx_offline.py` utility allows the library to be embedded directly into the application file for a fully offline deployment, given a one-time run from a machine with internet access.
- **Certificate file hashing requires a secure browser context.** The SHA-256 hash used in the reconciliation certificate is computed via the browser's native Web Crypto API, which requires a secure context (satisfied by both a local file context and HTTPS). Where unavailable, the certificate states this explicitly rather than omitting the field silently. The hash attests to the bytes loaded into the browser session; it does not constitute an external chain-of-custody record.
- **Validation to date is synthetic.** The application has been validated through automated functional testing, an independently constructed blind adversarial dataset, and a large-scale synthetic performance benchmark. It has not yet been validated against production data, which may exhibit correlations and irregularities not represented in synthetic testing.

## Demonstration Script

A representative walkthrough, suitable for a live demonstration in approximately sixty seconds:

1. Load the sample dataset; enable many-to-one matching and rule-based matching; execute reconciliation.
2. Review the match-rate summary and the diagnostic panel.
3. Select a correction on the sign-convention finding; review the per-row selection; apply the correction and observe the scoreboard update immediately.
4. Export the corrected file and the original file, and review the applied changes.
5. Review the many-to-one matching result, illustrating automated resolution of a bulk-payment scenario.
6. Generate and review the reconciliation certificate.
7. Toggle the theme and save the current configuration as a profile.

## Technical Documentation

Detailed engineering rationale — including the design considerations behind the transformation layer, the diagnostic engine, many-to-one matching, rule-based matching, the data correction workflow, and the reconciliation certificate — is provided in `TECHNICAL_DOCUMENTATION.md`.
