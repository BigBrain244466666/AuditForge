# Deploy AuditForge judge demo on Vercel

This patch is for AuditForge Polished Cloud Edition. It forces synthetic read-only judge mode when VERCEL=1, disables external AI, and uses temporary storage with a stable secret for login across cold starts. It is not a persistent production company workspace.

1. Back up your project. Extract this patch over its root. Review `git status --short` and `git ls-files`; never commit private data, real keys, company reports or private state. Use the latest .gitignore and obtain authorization for any challenge-specific source or fixtures. Push the patch to your repository.
2. On https://vercel.com/new import the GitHub repository. Select FastAPI if a framework preset is needed. Leave root at repository root, default build/install settings, no custom output directory or start command. Hobby is for noncommercial personal use; verify eligibility for your demo.
3. In Environment Variables add `AUDITFORGE_VERCEL_SECRET` (a new random secret, generated locally with `python -c "import secrets; print(secrets.token_hex(32))"`). Do not commit or share it. Ensure automatic System Environment Variables are enabled, including VERCEL and VERCEL_PROJECT_PRODUCTION_URL. Deploy production. If needed, set `AUDITFORGE_PUBLIC_URL` to the exact production HTTPS origin and redeploy. Use that exact origin; preview/alias domains won't accept cross-origin writes/login unless configured separately.
4. Visit the assigned production .vercel.app URL. Check `/api/session` reports judge=true, production=true, judge_writes=false, ai_configured=false. Enter as reviewer and operator, run walkthrough, download reports and test on a different device.

Do not add Spur keys or sponsor records to this Vercel project. Temporary storage may reset and is not shared between instances. The synthetic demo is regenerated; approval writes are blocked. Local company mode is unchanged when VERCEL is unset.

Local validation: two dedicated tests passed, including signing a judge session in one process, deleting its scratch state and validating the session in another process with a fresh synthetic fixture. They also test rejection of cross-origin login, anonymous assessment, persistent writes and missing secret. Vercel build, remote routing and actual cold starts have not been tested here.
