# Validation | AuditForge v3.0

## Completed tests

Final command: `python -m unittest -q test_engine test_v1 test_retrieval test_vision_size test_v2 test_v3` with `AUDITFORGE_DATA` pointing at the actual supplied ZIP. Result: **49 tests passed in 50.175 seconds**, including 41 pre-existing regression tests and 8 new v3 tests. No failures or skips were reported. Real native files were used; the three scan texts used in integration tests are explicitly synthetic fixtures representing the earlier live results. No live Spur calls were made in the v3 tests; provider contracts were mocked. All 42 actual scan/image candidates passed the size encoder regression test (maximum encoded JPEG 84,741 bytes).

New assertions:
- Case source priority reserves actual calibration register, traveller and oven log; full source coverage required before deterministic check is sent to model.
- Incomplete observations are not forwarded as fully supported.
- Focused direct paths, wider network and supplier root resolution; anonymous route blocked.
- Private PDF response, content and source index; anonymous export blocked.
- Original image/PDF raster preview, restricted-file and unauthorized-access denial, invalid page handling.
- Planned renewal month extracted without treating it as completed.
- Website content deduplication while preserving snapshot history; comparison against a mocked public claim.
- Saved benchmark calculations, validation and reviewer permission checks.

Chromium smoke test: 13 application screens (overview, readiness, findings, company graph, investigations, scenarios, rehearsal, roadmap, vault, AI, crosswalks, demo, review history), including focused graph scope changes, benchmark entry, client login and no uncaught JavaScript errors. Used an in-process bridge to the actual FastAPI app because direct local HTTP navigation was restricted in the prior development environment. This is not a deployed website test. Preview/API and PDF generation were separately tested; the paired viewer was not independently exercised with the user's actual stored scans. The sample PDF produced from the real native records and three scan-text fixtures was rendered using Poppler and inspected. The final sample has 3 pages with the reviewer disposition kept together.

## Native benchmark (measured in development environment)

| Metric | Original archive | Renamed key tables, summary memo removed |
|---|---:|---:|
| Assessment runtime | 1.460 s | 1.309 s |
| Optimizer runtime | 0.056 s | 0.053 s |
| Candidate findings | 43 | 43 |
| Graph nodes | 239 | 239 |
| Graph edges | 300 | 300 |
| Assessment topics | 29 | 29 |
| Parsing errors | 0 | 0 |
| Original finding subjects retained | 43/43 | 43/43 |

Original archive inventory: 191 company files: 147 native indexed, 42 vision needed, 1 duplicate, 1 restricted. This run does not include the user's saved vision results or website snapshots. Runtime is hardware-dependent; it excludes human review, vision calls and corrective work. Robustness test measures retained finding subjects, not a complete independently adjudicated precision/recall score. Example native planning assumptions select $1,440/39 h within a $1,500/40 h constraint; not actual expenses.

## Remaining acceptance and limitations

- Upgrade on the user's Windows machine and confirm all 42 previously saved transcriptions and reviews remain available. No local user state was available to this test environment.
- Verify original scans against the candidate transcriptions. Review flags do not establish ISO nonconformity, and certification is independent.
- Live v3 Spur response and caching with the user's configured keys; prior v2 live integration succeeded, but the updated prompt has not been exercised against the live provider here.
- WebRouter remains optional and unverified live. The user observed successful direct HTTPS fallback in v2. V3 comparison logic was tested using fixtures; no live external site refresh in this validation run.
- Production HTTPS deployment, Windows upgrade, Docker image execution, and external security audit are not performed. Use approved hosting, role passwords, persistent state, and private judge access.
- Human preparation time and cost savings require a real comparable timed task with source verification. The benchmark form contains no pre-populated measured savings.
- Graph paths describe associations; no causal or physical simulation. Case-specific temporal parsers support the observed record formats and are not a general guarantee of extraction correctness. Historical assessment dates change calculations, not the entire document collection to an exact historical snapshot.
