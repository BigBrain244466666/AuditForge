# AuditForge v3.1 — stabilization update

Install over v3.0 with server stopped; keep .env, private, data and .venv. Backup first. No scan processing or database migration is required. Source only.

Changes: website retry, known public URL seeds, safe diagnostics, persisted latest refresh status and snapshot timestamp; retained old snapshots when unsuccessful; explicit calibration register status and deterministic case conclusion; better prompt for uncertainty and grouped citation IDs; escaped scan table formatting; consistent candidate relationship styling; scan review selector defaults to actual review state; report heading pagination. This mitigates AI mistakes but does not guarantee factual AI prose. The live website/network issue is not independently resolved; the crawler can now report why a request failed. The source zip is not included. See LEARN_AUDITFORGE.md.

Validation: 56/56 tests passed; all 13 screens passed the existing in-process Chromium walkthrough. No live Spur or Nimble credential calls in these tests. PDFs generated from scan fixtures, not the user's private database. Node syntax check passed. On Windows, run `\.venv\Scripts\python.exe -m uvicorn app:app --host 127.0.0.1 --port 8000` (prefix the executable with `.` as in the main README). Test local installation before deployment.
