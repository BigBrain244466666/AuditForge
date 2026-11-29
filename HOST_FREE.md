# AuditForge v4.2 — free public judge hosting

The public cloud launcher `public_judge.py` serves the entire application (HTML, Python/FastAPI, generated synthetic records, PWA assets) as a single web service. It deliberately creates a new temporary state directory, disables external AI, requires HTTPS origin configuration, forces read-only public judge mode, and ignores existing private data/state settings. No sponsor files or Spur keys are necessary. It is not a persistent company deployment.

## Upgrade locally

1. Stop your Uvicorn and judge processes. Back up your existing project/state.
2. Extract the polish patch into the existing project folder, replacing matching files. It also includes the previous cross-platform/PWA patch. For a new install, use the full release and install requirements.
3. On Windows, from the project folder, start the preview using `.\.venv\Scripts\python.exe mobile_judge.py`. Open `http://127.0.0.1:8002/`. For the usual password-protected Avonbrook workspace, use `.\.venv\Scripts\python.exe -m uvicorn app:app --host 127.0.0.1 --port 8000` in a fresh terminal.
4. Press Ctrl+F5 in the browser. Test login, guided tour, evidence dialog, mobile menu and exports.

## Deploy on Render (free demo tier)

Official docs: https://render.com/docs/free ; https://render.com/docs/web-services ; https://render.com/docs/blueprint-spec

1. From the existing Git project, run `git add .` and `git status --short`. Inspect ALL staged files, and `git ls-files` for existing tracked files. Never push `.env`, keys, original or derived sponsor data, databases, private directories, real reports, or screenshots of private information. Keep the source repo private unless the sponsor authorizes public distribution and you have audited the entire history. The generated synthetic test data and PWA branding icons are intended for distribution; source/tests/docs may still reference challenge details. Confirm organizer permission.
2. Commit and push the inspected files to the existing GitHub repository. In particular, `public_judge.py`, `render.yaml`, `requirements.txt`, `app.py`, all its imported modules and `static/` must be present.
3. Sign in to https://dashboard.render.com/ using GitHub; authorize access to the repository. Choose **New > Blueprint**, select the repo and root `render.yaml`. Review the configuration: ONE web service, Python, Free ($0), no paid resources/disks/databases. Deploy.
4. Alternatively choose **New > Web Service**, select the repo, branch main, runtime Python, instance Free. Build command `pip install -r requirements.txt`; start command `python public_judge.py`; health check path `/api/session`; optional Python version `3.12.10`. No API keys, password or dataset variables needed. Render supplies `PORT` and `RENDER_EXTERNAL_URL` automatically.
5. Open the generated HTTPS URL shown by Render (e.g. `https://auditforge-judge.onrender.com` if assigned; do not assume this exact name). Test in an incognito browser and from a phone on cellular data. Judges select either role without a password. Try all four tour steps, source links, PDF export and the install button. A cold start after inactivity can take about a minute; open it before the live demonstration.
6. A free `onrender.com` subdomain and TLS are included. A custom domain may be connected if you own one; registration is normally paid. If using a custom hostname, set `AUDITFORGE_PUBLIC_URL` to its exact HTTPS origin and use that hostname consistently. The origin check intentionally rejects writes (including login) from other hostnames.

The free tier has ephemeral local storage and sleep/restart behavior. This is appropriate for this read-only synthetic demonstration because the fixture is recreated automatically and no persistent state is promised. It does NOT preserve Avonbrook's 42 transcriptions, decisions or private data across restarts, and the public demo cannot perform live Spur calls. Keep the real challenge workspace on your laptop; show it privately only as permitted. If organizers require remote original-data access, obtain explicit authorization and use a separate authenticated deployment with persistent storage. Do not enable unrestricted passwordless access on Avonbrook.

Vercel can run FastAPI but is serverless, not a persistent SQLite/filesystem server. Separating the frontend and backend would add unnecessary session/origin complexity for this project. Render is the simpler approach. Free plans and conditions may change. No remote deployment was performed by the author of this patch.
