# AuditForge v2.0 — validation

## Measured native baseline

Private Avonbrook archive: 191 inventoried files (147 indexed, 42 scan-dependent, one duplicate, one restricted). No parsing exceptions. Native assessment: 43 candidate findings, 14 check families, 29 preparation topics, 239 graph entities and 300 evidence-linked edges. Measured native build time in the development container: 1.178 s; optimizer 0.049 s. Timings are machine-specific, not service guarantees. A USD 1,500 / 40-hour illustrative scenario selected USD 1,440 / 39 hours.

The held-out benchmark removed the status memo and renamed key source files. All 43 original finding subjects remained. This checks robustness to those transformations, not precision/recall against all planted traps.

## Temporal reasoning validation

The native archive and three short synthetic transcription fixtures modeled on the user's live test produced 45 findings, including two additional review candidates for the coating-record window and shipment-date reconciliation. The complaint case reconstructed the June 19 production operation, June 22 earliest available oven-log entry, prior calibration due date, later reported shipment dates, complaint and investigation. The system calculated 37/500 = 7.4% reported rejects, did not infer the other units were defective, and did not assign a proven root cause. When the fixture dates were changed, the corresponding flags disappeared. When the scan fixture was rejected, its evidence no longer appeared in assessment or retrieval. The Alumarel contradiction is derived from native records even without vision. Actual full saved scans on the user's PC were not accessible to this validation environment.

## Browser validation

Chromium/Playwright exercised the reviewer login and all 12 screens, source drill-down, graph, investigations, scenario comparison, audit rehearsal, roadmap, evidence vault, local coaching, crosswalks, history and client navigation restrictions. No uncaught JS errors in the tested flow. A browser-to-FastAPI in-process bridge was used because direct localhost navigation is restricted in this environment. This does not replace testing the deployed website.

## Automated tests

Final combined suite: **41 passed, zero failures** (53.648 s). This includes the original regressions, all 42 real scan payload encodings, retrieval, temporal findings, reviewer permissions, rejected-scan closure invalidation, scenario constraints, evidence paths, rehearsal, cache, and mocked provider/fallback contracts. Browser smoke suite passed separately.

## Reproduce

From the project directory, point to the original private dataset. Test code uses temporary state for review and upload tests; **back up your workspace first and do not run against a live server**.

```powershell
$env:AUDITFORGE_DATA = (Resolve-Path 'data\fabieworks.zip').Path
.\.venv\Scripts\python.exe -m unittest -v test_engine test_v1 test_retrieval test_vision_size test_v2
.\.venv\Scripts\python.exe benchmark.py
```

For optional browser verification, install `playwright`, install Chromium using `python -m playwright install chromium`, then run `python browser_test.py` on your local machine with `AUDITFORGE_DATA` set. It launches a temporary server and state directory. Set `AF_ASGI_BROWSER=1` only for the bridge test. Browser checks are smoke tests, not exhaustive interaction or accessibility tests.

## External and deployment limitations

Live text and vision succeeded on the user's v1 installation and the 42 scans were saved there. The merged code retains those working model and key settings; v2 changes to prompt, cache and fallback are mock-tested. Live v2 model calls, WebRouter and direct HTTPS, the actual 42 saved transcriptions, Windows overlay and remote Docker/HTTPS deployment remain to be confirmed locally. WebRouter's public API and typed response convention were checked against https://github.com/Nimbleway/webrouter; its alpha integration is optional and falls back to direct HTTPS. No complete ISO certification, human time/cost savings, penetration test, enterprise multi-tenant security, or full coverage of planted errors has been proven. All automated findings, mappings and AI candidates are subject to human review.
