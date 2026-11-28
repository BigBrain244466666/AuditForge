# V4 validation report

Final regression command (original private sponsor archive, temporary test state):

```powershell
$env:AUDITFORGE_DATA = (Resolve-Path .\data\fabieworks.zip).Path
.\.venv\Scripts\python.exe -m unittest -v test_engine test_v1 test_retrieval test_vision_size test_v2 test_v3 test_v31 test_v4
```

**67 tests passed in 38.628 seconds** (56 previous, 11 new). The original archive was used for native parsing, citations, graph, assessment, prior case behavior, optimizer, review and import checks. Scan reasoning tests use explicit transcription fixtures, not the operator's saved live transcriptions. All 42 actual image candidates passed the size-encoding test; that is not a new live vision API test.

New independent synthetic tests: new-company IDs and scoped revision conflicts; temporal ledger gaps and shipment discrepancy; effective-date and scope filtering; deadline transitions; source references; stable fingerprints; checkpoint persistence and historical-date guard; new CSV import and contradiction; arbitrary finding case and private PDF/DOCX; optimistic revision conflict; admin/client/anonymous permission checks; three-arm rubric calculations; changed closure evidence reopening.

Browser smoke test: all 16 workspaces passed with Chromium using a real FastAPI TestClient in-process HTTP bridge. Reviewer/client login and permissions, old workflows, checkpoint save, action draft save, comparison save and no uncaught JavaScript errors confirmed. This is not a live deployed-browser security test. The Word output was rendered and visually inspected on a one-page synthetic draft. Dockerfile updated to include new modules; container deployment not executed.

Native benchmark at 2026-11-27 (before external AI or saved scans/web snapshots): 191 inventory entries (147 indexed, 42 vision needed, 1 duplicate, 1 restricted); 55 candidate findings, 254 graph nodes, 312 edges, 29 readiness topics, 0 parsing errors. Assessment 1.073 s and optimizer 0.084 s in this run. All 55 original finding subjects retained when key tables were renamed and summary memo removed. Renamed archive 0.920 s. Retention is not precision/recall or a proof of correctness on arbitrary inputs. 12 additional findings are maintenance-due review candidates. Example plan $1,410 and 39 h are illustrative estimates, not measured savings.

Synthetic generator produced four review candidates and five declared events on Nov 27. Advancing to Dec 2 produced the new METER-Z9 calibration candidate (five findings). No fabricated test record is bundled into the sponsor data. Synthetic fixture is not an independently sampled external manufacturer; it demonstrates supported-schema generalization, not universal unstructured parsing.

Pending real-world checks: Windows upgrade with the operator's existing state, live Spur and website connectivity, local polling worker under actual running server, HTTPS deployment and authentication, human timing and GPT comparison. No formal security audit or accreditation assessment. External model response quality, real preparation cost and current compliance remain unproven. No confidential archive, API keys, SQLite state or private reports are distributed.
