# AuditForge v5.1.1 — streamlined AI

Extract this patch over the working v5.1 installation. It includes the prior AI authorization fix. It does not change the Vercel startup configuration, private data, or Python dependencies.

On Vercel, retain `AUDITFORGE_DATASET_SPUR_KEY`, `AUDITFORGE_DATASET_SPUR_MODEL=spur-chat-large`, `AUDITFORGE_DATASET_VISION_KEY`, and `AUDITFORGE_DATASET_VISION_MODEL=spur-vision`. The old `AUDITFORGE_DATASET_AI_CODE` is no longer used; remove it if desired. Redeploy the latest commit after changing variables.

Visitors with a company session can use configured server AI without credentials. First use requires a single explicit consent button before sending excerpts to Spur. API keys remain server-side. The separate optional sample walkthrough remains accurately identified as synthetic. Company analysis is still temporary and not a persistent account.

Public AI consumes the deployment owner's credits. Set provider-side spending limits or use a dedicated limited key. The server limits shared-key requests to 20 per session and 60 per process in a rolling 10-minute window; this is only best effort because cloud instances and restarts do not share counters. Vision retries may cause additional provider calls. Set `AUDITFORGE_DATASET_PUBLIC_AI=0` and redeploy to disable shared-key calls; personal credentials remain optional. No change to private workspace authorization.

Validation: two targeted cloud configuration/session tests; five dataset regression tests each in simulated Vercel and local configuration (12 total test executions); Chromium company onboarding, one-click AI consent, repeated AI, navigation and separate walkthrough tests via an HTTPS TestClient bridge. AI calls mocked, not actual Spur or live Vercel. The full historical suite was not rerun.
