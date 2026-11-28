# AuditForge v3.0 | Judge-ready product guide

This is a consolidated source release, extending v2 rather than replacing its core. The original dataset, both Spur keys, 42 stored transcriptions, and prior review decisions remain in your existing private workspace. No new database schema is required. Nothing in this archive is an ISO certificate or a substitute for qualified review.

## Start with the product story

1. Overview: original file count (excludes derived transcripts and website records), open candidate findings, verified transcription count, and evidence relationships. The readiness bars represent topics with active findings, not compliance percentages.
2. Investigations: CC-26-007 reconstructs source-bound dates and shows why the later oven log cannot prove the affected batch's curing temperature. The reported rejects are distinct from the total quantity. Alumarel shows an expired supplier certificate, dated notice and a planned renewal month. A planned January event is not a completed renewal or an exact appointment date.
3. Trace connected entities: direct case links first, with clickable nodes and expandable edge provenance. Relevant entity associations and wider network modes add longer paths; these are not confirmed exposure or causal propagation. The original Company graph remains available for broader exploration.
4. Download PDF report: a private printable investigation brief with executive summary, rejection statistics when available, observations, response, chronology, direct relationship references, source index and blank reviewer fields. Markdown export is retained.
5. Evidence Vault: originals and derived transcriptions are grouped; select the paired transcription to view an original page beside its extracted text. Use the original download for high-resolution inspection. Verify only what you have checked. Rejection excludes the candidate from the engine and may invalidate prior closures.
6. AI Workspace: recognized case questions reserve prompt slots for sources supporting deterministic checks before filling the remaining slots with ranked search results. A check is passed to Spur only if every referenced block is included. Those checks are displayed separately from model prose; clickable [E#] references navigate to source blocks. This reduces missing-source errors but cannot guarantee that AI interpretation is correct. Live calls are still opt-in and depend on your existing permissions and keys. Optional fallback and memory-only caching are retained.
7. Website claims: refresh pages and select Compare claims. Actual extraction providers and content-deduplicated page counts are shown. The raw snapshot history is retained, including duplicate URL snapshots. Public and internal source references are separated for each rule-generated contradiction. The optional WebRouter adapter is unchanged; direct HTTPS is a supported fallback, not evidence of successful Nimble use.
8. Audit rehearsal: source dropdown prioritizes the original finding references, with other eligible records below. A rehearsal is not a completed internal audit.
9. Scenarios: compare modeled budgets, staff hours, dependencies and remaining candidate findings. Costs and hours are planning assumptions, not consultant quotes. No simulation closes a finding.
10. Demo & validation: a guided presentation route, a measured server reconstruction endpoint and persistent user-entered manual-versus-assisted comparisons. Server time excludes human review, setup and remediation. Enter comparable end-to-end timings and actual observed API cost; no cost saving is filled in automatically.

## Technical changes

- `product.py`: exact source-key deduplication, case-first evidence selection, all-source check inclusion, focused relationship paths, normalized website-content deduplication.
- `reports.py`: private ReportLab PDF generation with flowing tables, repeating page chrome, source numbering and unsigned reviewer disposition fields. Uses built-in fonts and does not send data to an external service.
- `app.py`: private PDF/preview/focused graph/website claims/benchmark endpoints, stricter production HTTPS-origin check and HSTS, same SQLite records table. Original previews are raster images rather than executable inline PDFs.
- `investigation.py`: extract a planned renewal month from a matching certificate notice. January 1 is only an internal sorting value; UI and PDF display the month and disclose the placeholder.
- `integrations.py`: stronger grounding prompt; working separate text and vision keys, size-bounded image handling, source-quote validation and optional fallback retained.
- `static/index.html`: grouped navigation, focused graph with source cards, grouped evidence viewer and paired scan preview, separate deterministic AI observations, improved report and demo workflow.
- `test_v3.py`: eight new API/algorithm regression tests; `browser_test.py` covers new demo and graph flows.

## Fair cost and time benchmark

Ask two teammates, ideally of similar familiarity with the dataset, to complete the same case-preparation task using either ordinary file search or AuditForge. Use the same source set and output criteria: identify the lot and reported rejects, coating date, log coverage, calibration due date, shipping discrepancy, uncertainty and next actions. Require citations and original-scan verification in both arms. Time the complete task and note accuracy/missed claims. If using the same operator twice, disclose order/learning bias, or counterbalance across cases. Note whether pre-indexing was included or separately amortized. Use an assumed hourly labour rate explicitly labeled as such, and observed AI cost for that specific task (zero for local deterministic reconstruction). Enter the results in Demo & validation. This comparison is a task-level estimate, not a complete certification-cost measurement. Do not equate a sub-second or one-second server computation with total audit readiness time.

## Demo sequence (2–3 minute recording)

- 0:00–0:20: show real inventory, explain the cost and evidence problem.
- 0:20–0:55: reconstruct the coating complaint, show June 19 versus June 22, 37 of 500 and the overdue instrument; open both sources.
- 0:55–1:15: direct graph and relationship provenance; show why this is not causal proof.
- 1:15–1:35: French renewal notice plus supplier register and scanned certificate.
- 1:35–1:55: scenario comparison and human review (do not fabricate evidence or close a real finding for show).
- 1:55–2:15: private PDF and measured task benchmark if completed; otherwise state server runtime only and the validation plan.
- 2:15–2:30: human approval, privacy, and certification limitation.

Do not expose private records, credentials or derived reports in a publicly accessible video or repository. Confirm the permitted demonstration format with the sponsor. The actual video, live hosted website and judge account handoff must be completed by the team.
