# AuditForge v5.0 — Dataset Studio

**New:** upload a company ZIP directly from the browser, analyze supported records, inspect evidence and opt into Spur AI. See [Dataset Studio guide](DATASET_STUDIO.md) and [v5 validation](VALIDATION_V5.md). Existing company workflows remain available below.

> **Judge hosting & responsive polish:** [Free Render deployment guide](HOST_FREE.md). Use `python public_judge.py` for an isolated HTTPS read-only cloud demo; never deploy the private dataset publicly.

> **Cross-platform app update:** see [CROSS_PLATFORM.md](CROSS_PLATFORM.md) for installable browser access on Android, Windows, Linux, macOS and iOS.

# AuditForge v4.2 — Living Quality Intelligence

**K-Dub Hacks 2026, Track 3 / Track B: Audit-Ready, Faster**

AuditForge turns a small manufacturer's scattered files into a traceable quality-management workspace. It combines deterministic checks, a relationship graph, a constrained remediation planner and human review. It is not a certification system. It uses original summaries of ISO 9001:2015 topics and does not reproduce the copyrighted standard.


## Competition release: v4.2

V4.2 introduces a simplified task-first dashboard, guided walkthrough, searchable tools, and explicitly isolated passwordless synthetic judge preview. See [V42_GUIDE.md](V42_GUIDE.md) and [VALIDATION_V42.md](VALIDATION_V42.md). V4.1 adds reviewer-controlled evidence archiving, restoration, supersession, workspace-scoped sessions, readable review targets and report refinements. See [V41_GUIDE.md](V41_GUIDE.md) and [VALIDATION_V41.md](VALIDATION_V41.md). V4.0 introduced portable structured assertions and event ledgers for independent manufacturers, deadline/change checkpoints, guided corrective work with editable DOCX export, and a three-arm manual/GPT/AuditForge comparison workflow. See [V4_GUIDE.md](V4_GUIDE.md) for the exact demonstration and limitations, [UPGRADE.md](UPGRADE.md) for safe installation, and [VALIDATION_V4.md](VALIDATION_V4.md) for measured tests. Earlier design and validation documents remain as historical records. No sponsor dataset or keys are distributed. Keep the repository private until sharing permission is confirmed.

## Upgrading an existing installation: read this first

Read **UPGRADE.md**. Overlay this release on your existing source directory without overwriting `.env`, `data/`, or `private/`. Your completed vision processing and review history are retained. The current workflows are documented in **V41_GUIDE.md** and **V4_GUIDE.md**, and current regression results in **VALIDATION_V41.md**. V2_GUIDE.md and VALIDATION_V2.md describe the preceding release. Older ARCHITECTURE.md/VALIDATION.md provide baseline context and may describe earlier results.

## Start on Windows (recommended)

Requirements: Python 3.11–3.13, an internet connection for dependency installation, and the authorized **original** `fabieworks.zip` (not included). VS Code is optional. Node.js, a PostgreSQL server and an AI key are not needed for local operation.

1. Extract `AuditForge_v4.2.zip` to a folder, e.g. `C:\Projects\AuditForge`.
2. In that folder make a `data` directory and copy the sponsor's **unextracted** `fabieworks.zip` into it. Keep the dataset private.
3. Open PowerShell in the project folder. Run:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app:app --host 127.0.0.1 --port 8000
```

Or use the optional launcher: `powershell -ExecutionPolicy Bypass -File .\start.ps1` (only run this script if you trust and have reviewed the provided code). If the archive is elsewhere, set `$env:AUDITFORGE_DATA = "C:\path\fabieworks.zip"` before starting Uvicorn. A different port can be passed to Uvicorn if 8000 is already in use.

4. Go to **http://127.0.0.1:8000/**. Choose a role:

| Role | Local password | Purpose |
|---|---|---|
| Quality reviewer / admin | `local-admin` | Review findings, approve closures, assess clauses, refresh public website, opt-in AI extraction, review log |
| Operator / client | `local-client` | Browse evidence, investigate, submit records and corrective work for review |

**Local default passwords are not safe for a published website.** Configure distinct strong passwords before remote use. Stop the server with Ctrl+C. State persists in `private/state.db` and private imported files; keep those out of GitHub.

On Linux/macOS, use `python3 -m venv .venv`, `.venv/bin/python -m pip install -r requirements.txt` and `.venv/bin/python -m uvicorn app:app --host 127.0.0.1 --port 8000`. `bash start.sh` is also provided.

## How to use the application

1. **Overview:** review actual inventory, candidate findings, source-processing limitations and graph size. The assessment date defaults to the event date (2026-11-27). Change it to simulate time-dependent expiration; don't present future scenarios as current compliance.
2. **ISO readiness:** 29 preparation topics spanning clauses 4–10. Evidence located means that relevant material was located, not that the requirement is met. An administrator records a justified review decision. The app refuses to mark a topic supported when active linked findings remain.
3. **Findings:** select a finding, read its underlying source page/row/paragraph and inspect the suggested actions. Filter by subject, severity or review state.
4. **Company graph:** search for an instrument, product, supplier, order, batch or issue. Trace relationships at 1–4 hops. Click nodes to change focus; click source links to inspect evidence. For example, search for `thermocouple`, select the instrument and trace two hops. The graph displays an explicit possible investigation association, not a proven cause.
5. **Roadmap:** enter a preparation budget and available staff hours. Optimize, then adjust individual action costs and effort in the table and optimize again. All costs and risk weights are planning assumptions, not quotes or a compliance score. The model selects whole action groups; it does not schedule individual staff calendars or model actual physical repair costs.
6. **Evidence vault:** search existing files, view native extracted text and download the original privately if authorized. Import real new evidence in supported formats (15 MB/file, at most 40 additions and 100 MB total). The original ZIP is unchanged; the engine uses a private combined copy. New conflicting calibration dates are flagged, not automatically accepted. Alternatively submit text with a title. Reviewer-only public website refresh uses direct HTTPS and optional WebRouter. An AI transcription is an unverified derivative, not the original.
7. **AI workspace:** choose coach, draft or mock auditor. Select a finding and ask a question or enter an answer to an audit question. Local mode returns rule-based guidance and evidence candidates. Spur mode sends selected evidence excerpts only after configuration and explicit opt-in. Model output is a draft, not an approval. Use the Evidence Vault to request a selected document's source-linked AI facts; exact source quotes are validated before a candidate is stored. Quote validation establishes that the quote exists, not that the model's interpretation is correct.
8. **Crosswalks:** inspect proposed partial reuse of evidence across other standards. These are versioned candidate mappings, with provenance and unknown confidence (not a fabricated numeric probability). No additional standard is implemented or certified.
9. **Review history:** administrator sees state changes and review decisions. Export a private Markdown report from Overview. Never publish reports containing the dataset without organizer authorization.

### Human approval workflow

An operator investigates a finding, imports actual supporting evidence, sets `Submit evidence`, selects the record, and provides a justification. The reviewer signs in separately, checks source material and selects `Approve closure` with the same evidence. A closure is a human review decision, not a change to the original data; changed finding content invalidates its previous review fingerprint. A reviewer can reopen a finding. Only the reviewer can record a clause assessment. Do not create fake inspection, audit, or training records to make the dashboard look ready. Tests use explicitly marked temporary fixtures and never mutate the sponsor archive.

## Configure Spur AI (optional, strongly recommended for the final demo)

Claim the hackathon credits and create a key in your account at https://ai.spuric.com/. The API base URL is `https://ai.spuric.com/v1`; see https://ai.spuric.com/docs and https://ai.spuric.com/models. The exact model IDs must be confirmed from your account. Do not use a guessed display name. **Never send the key in chat or commit it.**

```powershell
Copy-Item .env.example .env
notepad .env
```

In the file set `SPUR_API_KEY`, `SPUR_MODEL`, and `SPUR_VISION_MODEL` (a model that accepts images), plus `AUDITFORGE_ALLOW_AI=1` if the sponsor permits sending relevant data to the provider. Restart the app. `AI workspace` will show configured status. The backend alone handles the key. Requests are to the fixed Spur endpoint; no API keys are exposed to browser code. Test a small request first; token usage is displayed when the provider reports it. A Canadian-hosted provider does not eliminate the need for authorization and review of privacy terms.

To see available model IDs with PowerShell after setting a key in your own terminal:

```powershell
$env:SPUR_API_KEY = "YOUR_KEY" # local terminal only, never commit
(Invoke-RestMethod -Uri "https://ai.spuric.com/v1/models" -Headers @{Authorization="Bearer $env:SPUR_API_KEY"}).data | Select-Object id
```

Prefer editing `.env` securely over placing a key in command history. The model endpoint may vary by account; if it fails, use the provider dashboard. The code does not assume model IDs. The live provider was not callable during development because no credentials were supplied. API shape and quotation rejection were tested with mocked responses.

### Scans and French documents

Native French text is preserved; the vision prompt asks for faithful transcription, including French. The archive contains scanned documents and images requiring human review or an external vision model. Start with a few selected files via Evidence Vault → Transcribe with Spur vision. Or stop the running server and run the batch utility:

```powershell
.\.venv\Scripts\python.exe process_scans.py --limit 5
.\.venv\Scripts\python.exe process_scans.py --limit 5 --execute
```

First command is a dry run. Increase the limit after validating model output and cost. The batch skips saved transcriptions. Restart the server after the job. The original scan remains marked as requiring verification even when a candidate transcription exists. A failed call is reported rather than silently marked complete. AI facts currently process at most 35 extracted blocks per selected document; this is not an exhaustive all-document autonomous extraction service.

## Configure Nimble WebRouter (optional)

The direct HTTPS website ingestion works without a separate SDK in a network-enabled environment. To try the optional sponsor integration:

```powershell
.\.venv\Scripts\python.exe -m pip install "webrouter[extract]==0.12.0"
```

Use Evidence Vault → prefer Nimble WebRouter → Refresh public pages. It attempts WebRouter extraction, then safely falls back to direct HTTPS and records the actual provider used. Only the known public Avonbrook host is crawled; private documents are not sent to WebRouter. The optional integration is best-effort because package/provider response shapes may differ and it was not live-tested here. Use direct mode if it fails. Website pages are timestamped as public claims, not accepted as evidence of implementation. The app retains the last saved snapshot if retrieval fails.

## Testing and reproducibility

Run these from the project directory with the authorized ZIP available:

```powershell
$env:AUDITFORGE_DATA = (Resolve-Path "data\fabieworks.zip").Path
.\.venv\Scripts\python.exe -m unittest -v test_engine test_v1 test_retrieval test_vision_size test_v2 test_v3 test_v31 test_v4
.\.venv\Scripts\python.exe benchmark.py
```

Optional browser smoke test:

```powershell
.\.venv\Scripts\python.exe -m pip install playwright
.\.venv\Scripts\python.exe -m playwright install chromium
.\.venv\Scripts\python.exe browser_test.py
```

The normal browser script runs an actual local Uvicorn server and Chromium. Restricted development environments can set `AF_ASGI_BROWSER=1` to render the UI in Chromium with a bridge to the real ASGI backend. The bridge is for testing, not the deployed app. The tests use temporary state and synthetic records explicitly marked as test fixtures. Browser testing here used the ASGI bridge because local network navigation was blocked. No public deployment or live AI/Nimble calls were verified. See `VALIDATION.md` for measured output and limitations.

## Deploy and submit safely

Read `DEPLOYMENT.md` before exposing the app. You must obtain organizer approval for any remote hosting of the private sponsor archive. The public repository must not contain dataset, private DB, generated source extracts, `.env`, credentials or unrestricted access to private demo data. A secure deployment with judge-only credentials satisfies the published-website requirement without openly exposing the data, subject to the organizer's permission. The supplied app is a hackathon prototype, not a security-audited production system.

Read `ARCHITECTURE.md` for technical explanation and `DEMO.md` for the pitch, demo sequence, preliminary assessment checklist and judge questions. The implementation began from the previous v0.1 prototype and was expanded with AI assistance during the event. Review the source, test it yourself, and disclose AI assistance and any pre-existing work as required by the organizers.
