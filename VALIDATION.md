# AuditForge v1.0 — Validation report

**Assessment date:** 2026-11-27. **Environment:** Python 3.13.5, Chromium in restricted development container. The actual private sponsor ZIP was used for the native parsing and integration tests; original ZIP remained unmodified. AI responses in the tests were simulated fixtures, explicitly not live provider outputs. No real audit decisions were created in the submitted app state. The distributable contains no sponsor records, no populated database and no API credentials.

## Measured native engine results

| Metric | Actual result |
|---|---:|
| Company archive files, excluding two sponsor guidance PDFs | 191 |
| Native text-indexed records | 147 |
| Scan / vision review needed (including mixed/footer-only PDF detection) | 42 |
| Exact duplicate | 1 |
| Restricted file excluded | 1 |
| Parser exceptions | 0 |
| Candidate findings | 42 |
| Rule categories represented | 14 |
| Graph entities | 238 |
| Graph relationships | 299 |
| ISO preparation topics | 29 |
| Cold native build runtime (benchmark run) | 2.255 s |
| Action-group solver runtime | 0.051 s |
| Example plan under $1,500 and 40 h | $1,440 / 39 h |

The example plan uses illustrative preparation estimates and heuristic priority weights. It is not a verified economic outcome or quote. Native runtime is a development-environment measurement, not a promise for the user's laptop. No manual consultant baseline or ground-truth precision/recall benchmark was available.

## Generalization test

A temporary copy of the archive was built without the November summary memo and with the key source tables renamed (calibration, supplier approval, purchase order log, drawing register, ERP BOM export, training matrix, and internal audit schedule). All 42 original finding subjects were retained. Cold build: 2.012 s. This shows that the core rules do not depend on the summary memo or those table filenames. It does not show exhaustive accuracy across all possible companies, files or planted traps.

## Final automated tests — 18/18 passed

The command `python -m unittest -v test_engine test_v1` ran in 14.709 seconds. Tests covered:

1. Budget constraint baseline.
2. Real archive v0.1 regression, including citation resolution.
3. Renamed calibration sheet and date-sensitive findings.
4. Real archive inventory, extended readiness and rule families.
5. Authentication, client permissions and restricted file exclusion.
6. Every referenced finding, clause and graph source locator resolves to a source block.
7. Instrument → complaint → lot graph association.
8. Budget/effort limits and topological dependency order over four scenarios.
9. Operator submission, reviewer approval, persisted state and audit log.
10. Local coach / draft mode and evidence retrieval.
11. Private report export.
12. Public claim comparison using a synthetic website fixture.
13. Spur API request/response contract with mocked response.
14. Future assessment date triggers more overdue calibration findings.
15. Clause-review role and active-finding restrictions.
16. Cross-origin write denial.
17. New binary evidence import detects conflicting calibration records and preserves SHA-256 of the original archive.
18. AI candidate extraction rejects a quote not present in the source.

## Browser verification — passed with ASGI bridge

The development environment blocked Chromium navigation to a localhost HTTP address. The same real HTML/CSS/JS was loaded into Chromium and its fetches were routed in-process to the actual FastAPI app via TestClient. The following passed: reviewer login and dashboard, ISO readiness, findings and source drill-down, company graph, roadmap and zero-budget scenario, evidence vault, AI local workspace, crosswalks, reviewer history, client navigation permissions, and no uncaught JS errors. This validates rendering and the exercised UI/backend flows; it is not a live network/TLS deployment test. The normal `browser_test.py` mode supports testing against a local Uvicorn server on the user's machine.

## Outstanding validation and limitations

- 42 files require visual review. Batch and single-page vision processing are implemented, but live vision was not run without authorized Spur credentials. The application does not mislabel these as extracted.
- Live Spur AI, exact account model IDs, and Nimble WebRouter/provider response shape were not verified with credentials. Direct site crawling is implemented; network behavior must be tested on the user's machine. Claim checks were tested with a synthetic fixture. Use local mode or direct website fallback if external services fail.
- Actual quality manager review, all planted issue coverage, real-world cost reductions, exhaustive ISO conformity, OCR/vision accuracy and French language interpretation are unverified.
- No deployed endpoint, remote host, Docker runtime, Windows installation, security penetration test or multi-user load test has been verified here.
- Current action group costs, hours, severity and dependencies are prototype assumptions. Crosswalks are partial candidate relationships, not full additional standard support. Native graph is an evidence model, not a physical simulation.
- The app uses shared role credentials in one workspace. The event log is not tamper-proof; no enterprise security audit. Keep data private.
- New evidence imports trigger reassessment, but contradictory inputs need human review; no fabricated approval or certification is automatic.
