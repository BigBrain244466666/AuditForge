# AuditForge 5.1 — Company-first hosted workspace

Apply this patch to the working v5 Vercel hotfix installation (including the two Dataset Studio frontend files). The patch does not contain keys, sponsor data, database files or ZIP uploads.

## Hosted experience
- `/` opens company setup. Enter a company name, select a supported ZIP and confirm processing permission. No judge login needed; the app starts an isolated temporary company session.
- The overview, findings, investigations, deadlines, action planner, evidence vault, ISO readiness, mappings and AI assistant are separate views within that session. All use the uploaded dataset. Company setup replaces the dataset; export first.
- Help & walkthrough opens instructions and links to `/demo` in a separate tab. The old synthetic judge walkthrough remains there, with its own login cookie and read-only synthetic records. Role switching or signing out of that demo does not invalidate the uploaded company's packets.
- `/dataset` remains a supported direct link. The normal local private workspace at `/` remains unchanged; access the upload workspace through its existing link. Local judge servers still default to the demo, with `/dataset` available.
- This is session-based analysis, not a durable multi-company account service. Reloading or closing clears the browser's uploaded data. PDF and JSON exports are supported; persistent review history, individual accounts and real corrective-work approvals remain in the local private workspace, not the uploaded cloud session.

## AI setup (one time by administrator)
In Vercel Settings > Environment Variables (Production), keep AUDITFORGE_VERCEL_MODE=1, AUDITFORGE_VERCEL_SECRET and AUDITFORGE_PUBLIC_URL. Configure:
- AUDITFORGE_DATASET_SPUR_KEY: actual authorized text key
- AUDITFORGE_DATASET_SPUR_MODEL: spur-chat-large
- AUDITFORGE_DATASET_VISION_KEY: actual authorized separate vision key
- AUDITFORGE_DATASET_VISION_MODEL: spur-vision
- AUDITFORGE_DATASET_AI_CODE: randomly generated private access code (16+ characters)

Redeploy after changing variables. Generate an access code locally using `python -c "import secrets; print(secrets.token_urlsafe(24))"`. Share only the code with trusted authorized users. Never commit credentials. Organization AI is presented as available only if the key and access code are configured. AI is optional: open AI assistant, ask a question, enter the access code once in the dialog and confirm processing consent. Advanced personal keys are optional; never distribute organization keys to visitors. Text and vision use separately configured credentials. The code remains in page memory and is sent with requests; it is not a durable account or quota mechanism. Rotate it when access is no longer required. Do not make the code public.

## Deploy
Extract this patch over the existing project. Preserve .env, private/, data/ and .venv/. Stage only app.py, general_dataset.py, pyproject.toml, static/index.html, static/dataset.html, static/dataset.js, test_company_workspace.py, browser_company_workspace_test.py, browser_dataset_test.py, and V51_WORKSPACE.md. Check `git status --short` before committing. The TOML includes all ten Python dependencies, preserving the previous Vercel install fix. Push to main and open the new production deployment. Test `/`, `/dataset`, `/demo` and `/api/session`. Existing Vercel variables stay unchanged. No new dependencies or dataset migration.

## Validation and limitations
Ten targeted Python regression cases passed (dataset, Vercel demo, startup, separate company/demo session). Two Render/public-judge cases also passed. Browser upload, conflict, source review, date reassessment, investigation, plan and nine views at 320/390/768/1440 px passed using a backend bridge. Real Vercel hosting, actual live Spur calls, and the full historical suite were not tested for this patch. Upload limits and supported record schemas are unchanged. Do not upload sensitive data unless authorized, and do not treat this as a production-grade multi-tenant account system.
