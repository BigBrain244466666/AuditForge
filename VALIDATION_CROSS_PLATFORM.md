# Cross-platform validation

- Full Python regression suite: `AUDITFORGE_DATA=/mnt/data/fabieworks.zip python -m unittest discover -v` — 78/78 passed (44.582 seconds), including previous 77 and one new PWA route/auth test. Authorized source archive used in local tests, not distributed.
- PWA route test: manifest, PNG sizes, explicit allowlist, no-store headers, worker scope, private data paths unavailable, private judge-login denied.
- `node test_pwa_worker.js`: passed eight bypass cases, network-only navigation and offline fallback. This exercises the worker policy in a JavaScript VM, not a registered browser worker.
- `python browser_pwa_bridge_test.py`: passed installation help, judge login and sign-out, responsive widths 320/390/768/1440, simulated network status updates, no uncaught JS errors. Browser bridge uses actual running FastAPI HTTP backend and loaded installation script.
- `python browser_pwa_test.py`: direct Chromium navigation blocked by environment policy (ERR_BLOCKED_BY_ADMINISTRATOR). Actual browser service worker registration, native installation prompt and offline navigation therefore not verified here; test included for local reproduction.
- `git check-ignore`: tested that app icon exceptions allow the public PNGs while .env, private/state.db and data/fabieworks.zip are ignored.
- No new dependencies; no changes to private evidence or authorization. No sponsor data, credentials or databases in packages.
- Windows, Android, macOS, iOS and real-device installation are not independently tested. Linux Python backend and Chromium bridge were exercised. Public deployment and formal security audit remain pending.
