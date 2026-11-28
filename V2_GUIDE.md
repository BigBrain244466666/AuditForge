# AuditForge v2 — architecture and competition guide

## Purpose

Track 3, Audit-Ready, Faster: prepare a small manufacturer for independent ISO 9001:2015 assessment using its existing files. AuditForge is a decision-support prototype, not an accredited assessment or a guarantee of certification.

## How the system works

1. `engine.py` extracts native PDF, spreadsheet, Word, email and text records. It preserves file IDs and block/row locations, filters restricted records, deduplicates content, and identifies scan candidates. `process_scans.py` uses the separate vision key and bounded JPEG encoding that worked in the live Windows tests. Saved AI transcriptions remain evidence candidates, not verified measurements.
2. `intelligence.py` builds deterministic findings, a 29-topic preparation framework, exact-identifier relationship graph and candidate crosswalks. Native records are now parsed once per build instead of twice. It also attaches limited explicit traveller and BOM associations from unverified scan transcriptions; it does not infer cause from co-occurrence.
3. `retrieval.py` ranks blocks by rare terms, exact IDs, explicit requested source types and linked identifiers. It supports selected French document terms. It is lexical/hybrid entity-aware retrieval, not a trained embedding model or universal multilingual search.
4. `investigation.py` reconstructs complaint and supplier certificate cases. It joins actual complaint/lot identifiers, dated NCRs, correspondence, investigation notes, calibration-register rows and supported scan-table shapes. It compares operation dates to the available log window, flags uncertain readings and conflicting shipment dates, and computes reported rejects divided by lot quantity. It labels partial scan dates with an inferred year. It distinguishes an observation, hypothesis, and possible association. Parsed coating-window/uncertain-reading gaps and conflicting shipment dates become separate review candidates linked to clauses 8.5 and 8.6, with the originating investigation accessible from each finding. It does not establish a physical root cause or assert that all units in a lot are defective.
5. `trace()` uses breadth-first traversal of graph edges to return shortest association paths with the source for each step, direction and confidence label. These are possible links, not a causal model or a quantitative probability of failure.
6. `optimize()` enumerates finite action-group subsets, filters by preparation budget, staff hours and prerequisite groups, maximizes heuristic priority benefit, then topologically orders the selected groups. The new scenario endpoint compares up to three independent plans, counts modeled findings addressed and remaining, and reports topics for which all modeled actions were selected. These are hypothetical benefits, not actual ISO readiness changes. The Roadmap page permits individual cost/hour edits; the Scenario Lab uses default estimates for its comparisons.
7. `app.py` retains the same SQLite state database and admin/client access. New record kinds save scan attestations, rehearsal transcripts and timestamped public website snapshots. Rejected transcriptions are excluded from future assessments and retrieval, and stale closures are invalidated. Verification is a reviewer attestation, not a computer proof of accuracy. Review and case reports are private downloads.
8. `integrations.py` uses existing text and vision keys, evidence excerpts and optional explicit fallback credentials. Interactive answers are shorter by default, normalize citations, and may receive deterministic temporal observations with matching source IDs. The in-memory 15-minute cache is keyed on the exact question, evidence, assessment date and model configuration. Cached results are marked and make no new request. The UI renders citations as source buttons. Exact citation existence is not semantic entailment. WebRouter is optional; direct HTTPS fallback is labeled.
9. `static/index.html` is a single-page frontend (no extra Node build). Its new modules are Investigations, Scenarios, and Audit rehearsal. Guided rehearsal asks three case-specific questions, flags missing evidence and unsupported absolute claims, and can request separate AI feedback with consent. It never grades ISO conformity.

## A three-minute demonstration

0:00–0:20 — Describe the problem: 191 files and a quality coordinator who must prepare a defensible audit plan. Open the dashboard; distinguish native findings from verified approvals.

0:20–1:00 — Investigations → CC-26-007. Show the original complaint (37 of 500 rejected), June 19 coating, the log starting June 22, and the overdue thermocouple. Click a source. Explain why later oven readings do not prove what happened to this lot. Show the shipment-date discrepancy and the unconfirmed cause hypothesis.

1:00–1:25 — Open evidence paths from the case or Company graph. Show the thermocouple association and production lot with provenance. Do not claim the graph proves causation.

1:25–1:45 — Investigations → Alumarel. Show the supplier register, French notice and original scanned certificate through the evidence vault. Explain the stale valid status and why an expired certificate is not automatic supplier disqualification.

1:45–2:10 — Scenarios. Compare Lean, Target, Accelerated and show the constraints and remaining risks. State that costs are editable assumptions and the simulator never changes actual review status.

2:10–2:35 — Evidence vault and AI workspace. Open the original scan, show verification workflow, then ask a real question using Spur (or deterministic offline case analysis). Cite actual sources. Show reviewer role and approved-vs-candidate distinction.

2:35–3:00 — Present reproducible measured processing time and the renamed-files/no-summary benchmark. If you time a human comparison, enter the measured times and actual usage costs in the economics calculator. No claim of verified 90% savings unless the comparison establishes it. Explain that actual audit and remediation remain human responsibilities.

## What to test locally before submission

- Confirm all 42 saved transcriptions still exist. Review the actual original certificate, traveller and oven log against the transcription (including the year and units). Verify only after personally checking them; reject inaccurate transcriptions. Do not fabricate closure evidence.
- Run the two investigation queries again. Their citations must open the right source. Check that the model explicitly recognizes the timing gap and does not claim that the later log proves the earlier batch temperature.
- Test offline mode (unchecked external opt-in) and the same query twice with AI (cache hit on the second). Test both roles. If external fallback is not configured, do not expect a second provider to run.
- Test optional website refresh. Report its actual provider; do not claim live Nimble usage if direct HTTPS is displayed.
- Run tests using a temporary test state, never on the production database. See VALIDATION_V2.md. The tests set temporary state themselves. Keep private files out of repository and publish only the login-protected workspace with organizer permission.

## Scope and known limitations

The app is a local-first, single-company hackathon prototype. Its timeline parser covers the supported complaint/certificate cases and recognized table structures; it does not understand every arbitrary date or document format. It does not implement a general causal inference system, true point-in-time historical reconstruction, embeddings, fully streaming output, external MCP serving, full additional ISO standards, or enterprise identity/security. Some website refreshes may fail because providers/network availability are external. No live Spur or WebRouter credential is bundled, and no external deployment is completed. Benchmark estimates cannot substitute for measured human preparation work. The UI intentionally exposes uncertainty and required reviewer decisions.
