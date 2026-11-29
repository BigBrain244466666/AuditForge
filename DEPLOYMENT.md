> **New: free Render judge demo:** see [HOST_FREE.md](HOST_FREE.md) for the one-service deployment. The launcher generates synthetic records and never opens the configured company workspace.

# V4.2 judge preview

For public passwordless access, deploy the isolated synthetic preview described in [V42_GUIDE.md](V42_GUIDE.md). Do not expose the company workspace through passwordless access. The original private deployment instructions follow.

# Deployment & submission

Do not publish the Avonbrook archive or derived private records to the public internet. The organizer slide asks for a published website, GitHub repo, a 2–3 minute video and easy admin/client login. A published **login page** can be public; the private workspace should be available only to approved judges. Confirm hosting/data handling with the organizer. Do not put judge passwords in a public README or video.

## Local validation first

Use README instructions. Test both roles. Confirm that an anonymous browser cannot access `/api/assessment`. Refresh the public website, optionally configure Spur and test one coach call and a scan. Check the exact preliminary interview time in the participant portal.

## Git repository

```powershell
git init
git add .
git status --short
```

Review every staged path. Never stage the supplied ZIP, `.env`, `private/`, `data/`, original records, generated reports, credentials or screenshots containing the private data. Then `git commit -m "Build AuditForge v3 quality intelligence"`. Create a private GitHub repository; use the GitHub instructions to add the remote and push. If a public code repository is required, verify the entire commit history contains no private information before publishing; deleting a file later is insufficient to remove it from history. Do not invent authorship or conceal AI assistance. This code was generated with AI assistance; inspect and own the implementation.

## Host using Docker

Docker is optional; no need to install it just for local testing. Copy the original ZIP into `data/fabieworks.zip`. The compose file uses a read-only archive mount and a private named volume. Run `docker compose up --build` for a local container test. The default binds only to 127.0.0.1:8000. Docker build/run was not verified in the development environment.

For a remote environment, use a host approved by the sponsor that can keep the original ZIP and private state outside the public source repository, such as an approved VPS with private volumes. Upload the ZIP through its protected storage channel, not GitHub. Build the image from the source repo. Attach the dataset read-only at `/data/fabieworks.zip` and a writable persistent volume at `/app/private` (UID 10001 for the image). Run one worker. Set environment variables in the host's secret settings. Use HTTPS via its reverse proxy or managed TLS. Do not expose the raw Uvicorn port directly to the internet. Configure a firewall and limit access to judges where practical.

Required remote configuration:

- `AUDITFORGE_PRODUCTION=1`
- `AUDITFORGE_PUBLIC_URL=https://YOUR-ACTUAL-HOST` (no trailing slash)
- `AUDITFORGE_ADMIN_PASSWORD` and `AUDITFORGE_CLIENT_PASSWORD`: distinct strong random passwords, minimum 12 characters.
- `AUDITFORGE_SECRET`: persistent random string, minimum 32 characters. Generate with `python -c "import secrets; print(secrets.token_hex(32))"` locally and keep it secret.
- `AUDITFORGE_DATA=/data/fabieworks.zip` and `AUDITFORGE_STATE=/app/private`.
- Optional Spur variables only if approved, including `SPUR_VISION_API_KEY` and optional `SPUR_FALLBACK_MODEL` / `SPUR_FALLBACK_API_KEY`. The default Compose named volume is a new state store; to preserve existing scan transcriptions and reviews, copy your backed-up private state into the host’s private persistent volume with appropriate permissions before starting the deployment.

The app refuses production startup with default or weak passwords or missing secret. It uses signed expiring HttpOnly cookies, secure cookies in production, same-site protection, JSON-only writes, role checks, private original source access, and login throttling. It does not provide enterprise tenant isolation, MFA, external identity management, encryption-at-rest, formal penetration testing, per-person accounts, or a tamper-proof audit log. Limit to a single authorized challenge workspace and rotate credentials after the event. Do not use it with real company information without a proper security review. A managed host may need to configure request limits, TLS forwarding and disk permissions. Check the public URL from a different browser before submission; remote deployment is the team's responsibility and has not been performed here.

## Submission verification

- Published, HTTPS-protected site opens for judges.
- Anonymous `/api/assessment` returns 401; client cannot approve closures; reviewer login works.
- Original private ZIP and generated records are absent from repository history.
- Share temporary reviewer/client credentials through the private participant portal or another organizer-approved channel.
- Test sample source links, graph, budget optimization, review workflow, and optional AI calls from the deployed site.
- Record a 2–3 minute YouTube demo (unlisted/private if approved; redact dataset content as organizers require). Do not redistribute the original source files.
- Submit title, description, published URL, video URL, GitHub URL and login instructions in the K-Dub Hacks portal. Check current deadline and preliminary interview instructions in the portal.

## V3 additions
Production startup also requires an exact `https://` public origin; browser writes with an Origin header must match it. HSTS is enabled in production. Preview and PDF routes require login. Test them on the real HTTPS URL. The new ReportLab dependency is installed by `requirements.txt`; Docker copies `reports.py` and `product.py`. Server-side benchmark and user-entered measurements are private, not public certification claims. Docker and remote hosting remain unverified in this environment.
