# AuditForge v4.0 — from audit preparation to living quality management

## What changed and why

A chatbot can answer a question once. AuditForge stores a reproducible preparation workflow: ingest source records, detect candidates, reconstruct cases, allocate resources, assign corrective work, verify originals, approve evidence, and watch for changes. The new modules are deterministic and do not require Spur. The previous live text and vision integrations remain optional; they are not new models.

### 1. Change monitor

- Open Change monitor as reviewer. Click **Save checkpoint** once. The checkpoint contains document hashes, finding fingerprints/review states, structured deadlines, and action draft hashes. It does not duplicate source excerpts.
- Change the assessment date, import a new genuine record in Evidence vault, or save a draft. Return to Change monitor → Check current evidence. Review added, changed, removed/no-longer-detected and reopened items. A missing finding is not a closure decision.
- The date horizon displays overdue, due today and due within 30 days; assigned action target dates are also included. Calendar-month review dates are conservatively interpreted as month-end. A date listed in a register is not proof of non-completion.
- Save checkpoint to commit a new baseline and history. Prior observations remain in the history. A historical preview cannot replace a newer baseline. The optional 60-second browser watch saves changes while this screen is open. Leaving the page or signing out stops it. It is not a hosted monitoring service.
- For a local workstation worker, leave Uvicorn running and use a second PowerShell window in the project directory:

```powershell
.\.venv\Scripts\python.exe monitor.py --as-of 2026-11-27
.\.venv\Scripts\python.exe monitor.py --interval 300
```

The first is a single checkpoint using the challenge assessment date. The second uses the computer's actual local date every five minutes, and stops with Ctrl+C. Use only on the local HTTP server; the production HTTPS deployment needs a configured external scheduler. Do not advance the real baseline past a date you want to demonstrate without a backup. The worker does not fetch websites or automatically send documents to AI. Changes in an external folder are not seen until imported; the original configured ZIP is checked on reload when its file timestamp changes.

### 2. Generalized structured records and event ledgers

`continuous.py` reads recognized native register schemas (calibration, maintenance, supplier certificates and supplier review dates) and two portable table types. File names and hard-coded entity IDs are not required for these new rules. Download blank CSV headers from Change monitor and fill them from verified business records; XLSX works too.

**Record table:** `Entity ID,Field,Value,Scope,Effective from,Effective to`

Supported fields: `calibrationdue`, `certificateexpiry`, `supplierreviewdue`, `maintenancedue`, `auditdue`, `qualificationexpiry`, `approvedrevision`, `supplierapproval`, `equipmentcapacity`. Use ISO YYYY-MM-DD dates (YYYY-MM supported as a month-end deadline in date values). Effective dates are inclusive; rows outside the selected date are excluded. Missing effective dates do not establish current authority, but keep a supplied assertion eligible for review. Keep scope precise (plant, certificate, released configuration, etc.). Comparisons use exact normalized entity/field/scope and normalized date values. Different text values are flagged as candidate conflicts, not automatically resolved; unit conversion, synonyms and real-world validity still require review.

**Event table:** `Case ID,Event type,Event date,Entity ID,Scope,Note`

Supported event types: `production`, `shipment`, `complaint`, `logstart`, `logend`, `calibrationdue`, `investigationopened`, `correctiveaction`, `effectivenessreview`. Use explicit full dates. An arbitrary case ID creates an investigation. Conflicting declared production/shipment dates within matching entity and scope are flagged; a unique production date outside a unique declared start/end log interval is flagged. Different scopes are not compared. These are declared records, not verified occurrences. Multiple production or shipment events may be legitimate, so verify scope.

Every existing finding also has a generic investigation entry, with primary evidence and labeled date mentions (no guessed date meaning), editable actions and private report export. Specialized Avonbrook complaint and supplier investigations remain available. The generic event ledger provides a reusable temporal method for other manufacturers; the original free-text extraction rules and website crawler remain challenge-specific. Unrecognized unstructured documents are searchable but are not guaranteed to be automatically understood. V4 is not a universal autonomous ISO audit system.

### 3. Guided preparation and editable documents

Choose a finding. Read its original source; enter a real owner and deadline. Fill containment/correction, investigation plan, verified cause (if known), actual implementation, and effectiveness criteria/results. Save action draft. Move from planning to investigating to implementing to effectiveness review. Required fields prevent empty stage advances. A draft is not an action or closure.

The worksheet has optimistic revision protection: two users editing the same version cannot silently overwrite one another. Source changes mark an existing draft stale; reread the originals before saving. Download editable DOCX generates a private, clearly marked draft with source register and unsigned reviewer fields. It can be edited in Word, but external edits are not automatically synced into the app. Use **Open evidence approval** to attach actual evidence and request reviewer sign-off. The existing reviewer role is still required for closure. New closure records hash their supporting document, so changed evidence invalidates approval. Elapsed overdue days alone no longer change new finding fingerprints; older date-specific approvals may require re-review. No physical corrective work or certification is performed by the application.

### 4. Comparative validation: manual vs GPT vs AuditForge

Select a case. Use the same approved source set, task wording, scoring rubric and time limit across the three methods. Use comparable participants (random assignment) or counterbalanced tasks; the same person doing the same case repeatedly has a learning advantage. Do not send restricted or unauthorized records to any external service. If necessary, use the synthetic archive below for the GPT arm. Record model/version and what documents each participant can access. Start timing before evidence discovery and stop only after source verification and a final answer. Have an independent reviewer mark each correct rubric item. Enter actual seconds, AI cost, participant code, notes and protocol. The app computes per-method score and modeled labour + AI cost. It flags repeated participant codes. It does not run a GPT benchmark automatically or manufacture results. Report accuracy and time together; do not claim total certification savings from one task.

### 5. Separate-company demonstration (safe, synthetic)

Do **not** import fabricated records into Avonbrook. Make a temporary alternate workspace in a second PowerShell session. Keep your existing `.env` and your running original server untouched. This example makes a new synthetic ZIP and state folder, on port 8001:

```powershell
.\.venv\Scripts\python.exe synthetic_demo.py synthetic-v4.zip
$env:AUDITFORGE_DATA = (Resolve-Path .\synthetic-v4.zip).Path
$env:AUDITFORGE_STATE = "$PWD\private-synthetic-v4"
$env:AUDITFORGE_COMPANY = "Synthetic Works (demo only)"
$env:AUDITFORGE_ALLOW_AI = "0"
$env:AUDITFORGE_PRODUCTION = "0"
.\.venv\Scripts\python.exe -m uvicorn app:app --host 127.0.0.1 --port 8001
```

Open http://127.0.0.1:8001/ in an **incognito window** or separate browser profile (cookies are host-based, not port-based). Login with your local configured reviewer password. Do not refresh the Avonbrook website from this synthetic workspace. At November 27, 2026 expect 4 findings: conflicting revision for ASSEMBLY-X7; PRESS-X2 maintenance due; INCIDENT-NEW production outside log window; conflicting shipment dates. METER-Z9 is not overdue. Investigations → INCIDENT-NEW · event ledger should show five dated events and two checks. Save a checkpoint, change assessment date to December 2, 2026, check changes: METER-Z9 becomes a new overdue calibration candidate. Use Guided preparation to assign a synthetic owner and export an editable draft. Restore the original server at port 8000 in your original browser. The synthetic data never goes into Avonbrook or GitHub. Stop the synthetic server and close its terminal when finished. The generator refuses to overwrite existing ZIPs.

### 6. How the code works

- `engine.py`: parser, native checks, source-block extraction.
- `intelligence.py`: clause links, native reasoning, graph, optimizer; invokes portable checks.
- `continuous.py`: canonical field comparison, explicit event-date joins, snapshots and diffs.
- `investigation.py`: specialized and general investigations.
- `workflow.py`: Word drafts and rubric cost/accuracy computations.
- `app.py`: authenticated endpoints, SQLite records and persistent workflows.
- `static/index.html`: browser interface, server requests and formatting.
- `monitor.py`: optional local polling client; not a cloud agent.
- `synthetic_demo.py`: independent reproducible demonstration data.
- `test_v4.py`: tests of new behavior using separate synthetic records.

### 7. Demo pitch

Start with the complaint case and direct evidence. Then show **Change monitor** before and after a changed assessment date, **Guided preparation** and a draft, and the **Comparative validation** protocol/results if actually measured. Demonstrate the synthetic company separately to prove the portable rules are not dependent on Avonbrook IDs. Be transparent about AI-assisted code development, limitations, and the fact that the rules support preparation rather than certification.
