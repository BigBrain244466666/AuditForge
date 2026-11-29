# AuditForge v4.2 — Judge experience

## What changed
Six main tools remain in the sidebar: Overview, Findings, Investigations, Guided preparation, Change monitor and Evidence vault. Expand **All tools** for the remaining ten workspaces. Search the sidebar by tool or common task (budget, audit, scans, approvals). Overview presents a four-step guided tour, three daily tasks, live counts and priority findings. Investigations has case search; imports and technical schema instructions are collapsible. The tour remains visible while navigating its four steps. No previous workflow was intentionally removed.

## Upgrade
Stop running servers. Back up your existing project and all private state folders. Overlay the release at the project root, keeping `.env`, `data`, `.venv`, `.git`, and `private*`. No new dependencies. Start the usual private server in a fresh PowerShell session:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app:app --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000/ and hard-refresh. This remains the full, password-protected Avonbrook workspace. Finish archiving the mistakenly imported synthetic CSV if you have not already done so; Evidence vault > Import evidence and website tools > Manage imported evidence. Never copy this private state into public hosting.

## Start a one-click judge preview locally
In a **second** PowerShell terminal, from the project folder:

```powershell
powershell -ExecutionPolicy Bypass -File .\start_judge.ps1
```

Open http://127.0.0.1:8002/. Click Explore as reviewer or Explore as operator. No password. Use Switch role in the header. This starts a separate process bound to localhost, generates an independent Synthetic Works fixture, and uses an isolated `private-judge/judge-preview-v42` directory. No sponsor data is needed or copied. External AI and website refresh are disabled in this sandbox.

The default public-preview behavior is read-only for persistent decisions. Judges can investigate, inspect source records, change the assessment date, compare budgets, use local templates, and export PDF/DOCX. The fixed synthetic November 27 baseline is computed for comparison without saved user state. To see the full *write* workflow locally on fictional records only, run a separate terminal:

```powershell
powershell -ExecutionPolicy Bypass -File .\start_judge.ps1 -Port 8003 -TrainingWrites
```

The training mode is shared within that local instance and uses `private-judge/judge-training-v42`, not preview state. Do not expose it remotely. The existing port 8001 synthetic instance remains separate and can be used for your previous stress tests.

## A two-minute judge route
1. Reviewer button > Start judge walkthrough. In Investigations compare October 10 production with the October 12–20 log and the conflicting October 21/22 shipment dates. Open one source reference.
2. Next step > open ASSEMBLY-X7 risk and explain the two active revision assertions. Show that the operator cannot approve closures (Switch role if desired; starts at Overview).
3. Next step > inspect the corrective-action worksheet and download the Word draft. Do not claim work has been completed.
4. Next step > Advance to Dec 2: METER-Z9 becomes overdue; the monitor reports the new finding and status transition. Return to Nov 27. No AI request is required.
5. Optional All tools > Scenarios to compare planning limits. For the full challenge case, use the separate password-protected Avonbrook instance only if organizers authorize judge access to those records. Do not expose the original challenge archive on a public no-password site.

## Deployment: separate public and private instances
Public judge service uses `AUDITFORGE_JUDGE_MODE=1`, `AUDITFORGE_PRODUCTION=1`, `AUDITFORGE_JUDGE_WRITE=0`, `AUDITFORGE_ALLOW_AI=0`, `AUDITFORGE_STATE` pointing to a dedicated writable volume (not your private data), `AUDITFORGE_PUBLIC_URL` set to the exact HTTPS origin, and strong distinct role passwords and a random stable secret of at least 32 characters to satisfy the production configuration guard. Do not set Spur credentials or mount the private sponsor archive. Judge mode creates and validates its own fixture; even if AUDITFORGE_DATA was set, it does not use it. Deploy with one worker behind HTTPS. Production forcibly disables judge writes, even if the training flag is mistakenly enabled. The ordinary password endpoint is disabled in judge mode. Public users may select either role for this synthetic preview; this is not a production identity system. Rate limiting, penetration testing and hosting configuration remain outside this release. See DEPLOYMENT.md for private server deployment. Only publish real challenge data when explicitly authorized, behind password access or an appropriate approved access gate.

## Remaining limitations
Live Spur responses may still misclassify unverified evidence; deterministic checks are authoritative only as source-bound candidates, not proof of compliance. No human savings experiment has yet been measured. Public judge preview is synthetic and read-only; use local training or a separately authenticated private instance to show saved actions. Browser tests use an in-process ASGI bridge; real HTTPS and the user's Windows machine still require acceptance testing. Individual accounts are not implemented.
