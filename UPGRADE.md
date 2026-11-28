# Upgrade to v3.0 (from your working v2 installation)

1. Stop Uvicorn (Ctrl+C) and any scan processing. Back up the **entire existing project folder** to a separate private location. If `AUDITFORGE_STATE` points elsewhere, back that location up too.
2. Extract `AuditForge_v3.0.zip` directly into the existing folder, replacing source files. Do not create a nested project. `app.py`, `product.py`, `reports.py`, `static/` and `requirements.txt` should be at the project root. The ZIP contains no `.env`, `private/`, `data/` or `.venv/`.
3. Keep the existing `.env` and both API keys. Do not copy `.env.example` over it. Keep `SPUR_MODEL=spur-chat-large` and `SPUR_VISION_MODEL=spur-vision` as previously tested.
4. From the existing PowerShell project directory:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app:app --host 127.0.0.1 --port 8000
```

5. Open http://127.0.0.1:8000/ and press Ctrl+F5. Log in again if needed. Sidebar should show v3.0. Overview should show 42 transcriptions, with the verified count reflecting actual reviewer decisions. If the count differs, check your data/state paths before doing anything else. **Do not rerun the scans.**
6. Test Investigations → CC-26-007 → Trace connected entities → click a node. Download the PDF. Open Evidence vault → search `Traveller_J-26-0412` → Compare original + AI transcription. Verify only after checking the actual scan.
7. Test AI Workspace using the same complaint question as v2. It should display the deterministic checks and include traveller, oven log and calibration register among the retrieved sources. Submit the same question again to test caching.
8. Evidence vault → Compare claims (uses your existing saved snapshots); refresh public pages if necessary. Confirm providers; do not claim WebRouter worked unless it explicitly appears.
9. Demo & validation → Measure server reconstruction. Save a timed comparison only after actually measuring comparable tasks.

See V3_GUIDE.md for technical explanation and demo. DEPLOYMENT.md covers approved, access-controlled hosting. V2_GUIDE.md and older validation documents are retained for background. Do not publish the dataset or private records.

Rollback: stop the application and restore your separate private backup. Restore the old private database only if necessary, because doing so also reverts new review decisions.
