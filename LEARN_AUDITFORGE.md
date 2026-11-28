# AuditForge: operator and developer walkthrough

This guide explains the actual v3.1 code and how to carry out the quality investigation manually. It is preparation support, not certification, and no simulated action counts as completed work. Keep the challenge records private.

## 1. The job a quality coordinator performs

A quality management system (QMS) is the set of processes and records a manufacturer uses to ensure its products meet requirements, detect problems and improve. ISO 9001 certification is performed by an independent certification body; AuditForge does not certify a company. An evidence gap is a reason to investigate, not automatically a nonconformity. A nonconformity (NCR) is a recorded failure to meet a requirement. A corrective action (CAR) investigates and addresses causes so recurrence can be prevented. Calibration helps establish whether a measuring device can be relied upon; an overdue date raises a measurement-validity question, not proof every reading is wrong.

## 2. Walk through CC-26-007 without AuditForge

Open the sponsor archive locally. For this practice exercise you can use the file names below. Search using the complaint ID, job number and equipment ID, not generic words like "quality". Use a sheet of paper or a text file to record each statement, source, date and uncertainty.

| Original record | What to look for |
| --- | --- |
| Complaint_CC-26-007_coating_adhesion.eml | Customer, product, lot, reported rejected quantity, requested containment and 8D |
| Traveller_J-26-0412.jpg | Powder-coating date, temperature notation, shipment date, other operations |
| Oven_Log_Jun-Jul2026.jpg | Date range, setpoint, readings, blank entries, whether a row explicitly identifies this lot |
| Calibration_Register_2026.xlsx | TC-01 / AV-CAL-008, equipment EQ-12, last calibration, due date, status (Register row 12) |
| NCR_Log_2025-2026.xlsx | NCR-26-014 / row 42, shipment date, disposition and open status |
| CC-26-007_investigation_notes.docx | Hypothesis versus demonstrated cause, investigation start and remaining evidence |

Practice answer (check against originals): the customer reported 37 rejected out of 500 shipped for lot J-26-0412; that is a reported 7.4%, not proof of the condition of the remaining units. The traveller transcription shows June 19 coating and an uncertain reading `oven 185?`. The available log starts June 22, so its later low measurements do not prove the cure temperature of this lot. The register records TC-01 as overdue, with due date December 31, 2025. The traveller and NCR record different shipping dates (June 29 and 30). The investigation notes suspect the oven ran cold but do not establish that cause. Verify the originals, containment, relevant cure specification, actual batch records and calibration before closing the NCR. Do not create missing measurement records.

You already know many of these facts from debugging; your timing on this case is useful as practice but not an unbiased novice baseline. For the competition, give a previously unexposed teammate the task without the practice answer. Let another comparable participant use AuditForge, or disclose the learning advantage of repeating a task. Both must verify sources. Time from opening the supplied records/app to finishing an evidence-backed response. Record setup/ingestion separately, compare correctness using the same rubric, and include human review time. Do not equate server reconstruction time with human preparation time.

## 3. How to use the app from the perspective of the quality coordinator

1. Overview: understand the inventory and candidate gaps. Counts are not a certification probability.
2. ISO readiness: inspect the topics in clauses 4–10 and their evidence. Review support only after assessing actual implementation.
3. Findings: select a problem and open the source references. Assign corrective work; submit actual evidence for review. The reviewer approves, not the model.
4. Investigations: select CC-26-007, reconstruct the case, inspect dates and sources. Use the graph to navigate relationships, not infer causation. Download the PDF for review.
5. Evidence vault: compare original image with transcription. Check the entire record, including annotations and blank/signature fields. Reject or leave pending if anything material is wrong. No invented approvals.
6. AI workspace: optional plain-language explanations, drafts or mock audit questions. The separately displayed deterministic checks are the primary case output; model suggestions are a draft.
7. Scenarios/Roadmap: edit assumed costs and hours, compare constrained plans. This is planning, not actual closure or a quoted consulting price.
8. Audit rehearsal: practice defending a finding using objective evidence, and inspect saved responses.
9. Crosswalks: candidate mappings for reusing evidence across standards, not independently verified compliance.
10. Demo & validation: time the actual manual and assisted human tasks. Server reconstruction timing measures only the algorithm. Save notes on participants, method, quality, and limitations.

## 4. How the software works (the actual code)

The browser loads `static/index.html` from a local FastAPI server. The HTML defines the UI, CSS styles it, JavaScript sends HTTP requests to Python and renders returned JSON. Uvicorn runs the server; `127.0.0.1:8000` is local to your computer. SQLite (`private/state.db`) saves transcriptions, uploaded evidence, review records, snapshots, rehearsal sessions and benchmark entries. The original ZIP is not modified. Most extracted records and the graph are rebuilt/cached in memory.

Trace the application:

- `app.py`: `/api/login` creates a signed role session; `/api/assessment` calls `current()`, which builds and caches the evidence assessment for the selected date. `decorate()` combines findings with saved reviewer decisions. `get()` and `save()` read/write SQLite records.
- `engine.py`: `extract()` reads ZIP entries without unpacking them into the repository. Native PDFs are read using PyMuPDF, XLSX rows using openpyxl, DOCX paragraphs/tables using python-docx, emails using Python's parser. Each block retains a document ID and original location. Hashes detect exact duplicates. A designated restricted record is excluded. `analyze()` checks structured rows; for example a calibration due date earlier than the assessment date creates a candidate finding.
- `process_scans.py` + `integrations.py`: images and scanned PDFs are resized/compressed, then optionally sent to Spur vision. Responses are stored as candidate transcriptions; human review is still required. Separate text/vision keys are supported. The 85 KB JPEG cap is an empirically successful workaround, not a documented provider limit.
- `intelligence.py`: `build()` adds more rule families, clause mapping, and typed entity/edge records, based on identifiers, document structures and source references. It is a rule-based, challenge-oriented system, not a universally trained manufacturing expert. The graph is represented by lists/dictionaries, not a dedicated graph database.
- `investigation.py`: `reconstruct()` chooses the applicable case engine. `complaint()` joins the complaint, NCR, exact lot traveller, log and instrument register. It compares the earliest/latest log dates with the coating date, extracts uncertain notes and mismatching dates. `trace()` traverses the graph breadth-first to give short paths; proximity is not causality. These checks depend on record formats and identifiers and need extending/testing for other companies.
- `retrieval.py` and `product.py`: weighted text and identifier retrieval, then `case_evidence()` reserves context for primary case sources and `grounded_checks()` maps the observations to supplied source IDs. This is retrieval-augmented generation (RAG), not model training.
- `integrations.py`: `assist()` constructs the prompt and calls Spur via its OpenAI-compatible HTTP endpoint. It sends selected excerpts only when enabled and opted in. It parses citations, but does not prove every AI statement is correct. V3.1 labels suggestions separately, normalizes grouped citation IDs, and explicitly tells the model to preserve recorded status and scan uncertainty. `website()` independently retrieves public pages using HTTPS or optional WebRouter; it retries transient failures and stores source metadata. Private ZIP content is not sent to the web crawler.
- `intelligence.py` `optimize()`: groups open findings into action families, enumerates combinations of these groups, rejects combinations above cost/hour budgets or missing prerequisites, then maximizes modeled weighted priority benefit. For the current number of groups this is feasible. Complexity grows exponentially with the number of groups. Costs and benefits are assumptions, not proof of business savings. Simulations do not alter review state.
- `reports.py`: uses ReportLab to assemble printable reports from deterministic case facts and sources, no external AI required.

The end-to-end data flow is: file -> extracted block -> structured rule/relationship -> evidence-linked candidate -> recommended action -> human evidence and decision. AI assists with extraction and explanation; it isn't the source of truth.

### See the browser/backend boundary for yourself

With the server running, open the browser's Developer Tools (F12), Network tab, then reconstruct a case. Select the `/api/case` request. Inspect the JSON response: events, flags, actions, facts and evidence. The browser is displaying that JSON. The Python backend produced those checks; it did not ask the language model. Next use the AI coach and look for `/api/assist`. The server calls Spur, not the browser, so keys must stay in `.env` on the server. Don't show cookies, headers or your private data in public screenshots.

## 5. Explain the system to a judge in your own words

- Why not just upload the ZIP to a chatbot? Chatbots can miss dates, omit sources and confuse causal links. A repeatable structured rule can compare those dates and cite the primary evidence; the model can explain the result.
- How is the graph created? Exact identifiers and structured records create typed, source-backed links. Document-level co-mentions and suspected associations are labeled weaker than direct relationships.
- What happens if the AI is unavailable? Native rules, saved evidence, timeline reconstruction, graph, optimization and reports still run; live AI explanations do not.
- Are 45 findings the same as 45 proven violations? No, they are candidates, and counts change when new evidence or website pages are added.
- Did we prove a 90% cost reduction? No. The sponsor's $1,500 is a preparation target. Server runtime and hypothetical cost scenarios are different from an actual human-work benchmark.
- Are the algorithms universal? No. They are generalizable within tested record shapes and identifiers; current benchmark retained findings after renaming selected files and removing one memo. That is not proof of all-company coverage or perfect accuracy.
- How did the project get built? Explain honestly that AI assisted in writing and testing the code, and identify your product decisions, live testing, verification and presentation contributions.

## 6. V3.1 local re-test

Back up the project with server stopped. Extract the code update into the same directory, preserving `.env`, `private`, `data`, and `.venv`. Start normally. Confirm v3.1 in the sidebar. In Investigations reconstruct CC-26-007; check the register's recorded status, graph colours, and PDF heading. In Evidence Vault inspect the oven scan and table rendering. In AI Workspace ask the same complaint question and inspect the separate deterministic conclusion and citations. In Website claims, refresh first with WebRouter unchecked; check Compare claims > Last refresh / Connection diagnostics. If unavailable, compare the last successful snapshots (not live data). No API keys are needed for the direct crawler.

To troubleshoot network on Windows (no private records sent):

```powershell
Resolve-DnsName avonbrook.fabieworks.com
curl.exe -I https://avonbrook.fabieworks.com/quality.html
```

If DNS/connection fails, try another authorized network or speak with organizers. If HTTP 403/429 appears, do not bypass access controls; wait or use the saved snapshot and ask the sponsor. An optional WebRouter installation is separate from the main requirements. Never disable TLS validation.

Validation for this release: 56 automated tests passed (real archive for native checks, synthetic scan fixtures, mocked provider calls); 13-screen Chromium bridge smoke test passed. Direct live site connection from the development container failed DNS; public site was readable through an independent web retrieval service. The actual laptop's refresh and model answers must be re-tested. No production deployment or independent security audit has occurred.
