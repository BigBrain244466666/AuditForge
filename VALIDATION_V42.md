# AuditForge v4.2 validation

## Regression results
- `AUDITFORGE_DATA=/mnt/data/fabieworks.zip python -m unittest discover -q`: **77 tests passed**, 43.540 seconds, including all 73 prior tests and four new judge-mode tests. Original authorized archive was used locally; not distributed.
- `AUDITFORGE_DATA=/mnt/data/fabieworks.zip AF_ASGI_BROWSER=1 CHROMIUM_BIN=/usr/bin/chromium python browser_test.py`: all 16 workspaces and reviewer/client navigation passed; no uncaught JavaScript errors.
- `CHROMIUM_BIN=/usr/bin/chromium python browser_lifecycle_test.py`: passed after fixing collapsed evidence tools losing their expanded state on reload. Archive, restore, import confirmation and readable history exercised.
- `CHROMIUM_BIN=/usr/bin/chromium python browser_judge_test.py`: passed one-click role selection, initial collapsed advanced navigation, four-step walkthrough, source dialog, public read-only controls, time advancement and reset, tool search, role switching, 390px mobile overflow check, logout; no uncaught JS errors. Desktop login, overview, tour and mobile screenshots were captured.

## Security and access checks
New regression tests exercise: private instance denying `/api/judge-login`; generated fixture replacing configured dataset path; synthetic isolated state path; role-based review log restrictions; no public upload, archive, closure, checkpoint or benchmark writes; denied external processing; permitted planning simulation; secure cookies and origin checking in production; production forcing read-only despite training flag; optional local synthetic training writes. The preview and training state directories are distinct. This is not a formal security audit or penetration test. Do not deploy the ordinary private challenge data to a publicly accessible no-password endpoint.

## Remaining acceptance checks
Windows launcher, user's private database migration, live Spur behavior, actual HTTPS deployment, remote judge access, and comparative human timing are not verified by this release. The public preview uses only synthetic data and does not prove conformity. No measured human time or cost savings are claimed. Browser smoke tests were executed via in-process ASGI bridge; external services were not contacted.
