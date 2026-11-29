# V5 Vercel startup hotfix

The runtime error was an attempt to create /var/task/private. The app now recognizes an explicit cloud-mode flag, Vercel system markers, or the /var/task entrypoint path, and configures synthetic judge mode before creating directories. Scratch state goes to /tmp.

Apply the complete ZIP over the existing project after backing it up; it includes all v5 files. Keep .env, data and private state local. Inspect git status and tracked files before pushing.

In Vercel production variables set AUDITFORGE_VERCEL_MODE=1, AUDITFORGE_VERCEL_SECRET to a strong random secret (at least 32 characters), and AUDITFORGE_PUBLIC_URL to the actual production HTTPS origin without a path. Redeploy the latest commit. Optional Dataset Studio Spur variables remain unchanged.

Test the exact configured URL at /api/session: judge=true, production=true, judge_writes=false. Then open / and use the reviewer login. Dataset Studio remains available and can use authorized Spur credentials. Do not upload restricted evidence.

Local validation: nine tests passed (startup, session, dataset); actual Vercel deployment not tested. The supplied logs do not establish whether the old commit or missing cloud flag caused the original startup path.
