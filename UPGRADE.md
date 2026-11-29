# V4.2 upgrade

Overlay v4.2 after stopping all servers and backing up your project/state. Keep `.env`, `.git`, `data/`, `.venv/`, and `private*/`. No new dependencies. Restart normally; one-click access is available only in the separate synthetic judge launcher. See [V42_GUIDE.md](V42_GUIDE.md). The older v4.1 migration details below remain relevant.

# Upgrade to AuditForge v4.1

1. Stop **both** Uvicorn servers (ports 8000 and 8001), scan processing and the optional monitoring worker. Privately back up your existing project and any external state directories. Do not delete or replace your data or state.
2. Extract `AuditForge_v4.1.zip` directly into the existing project root, replacing source and documentation files. Preserve `.env`, `data/`, `private/`, `private-synthetic-v4/`, `.venv/` and `.git/`. If you customized `.gitignore`, preserve your additional exclusions. The release contains no real credentials, dataset, database or saved scans.
3. No new dependencies are required relative to v4.0. The SQLite records table is reused. The session cookie format is intentionally changed: sign in again in each workspace. Start the original server in a fresh PowerShell terminal without synthetic environment overrides.

```powershell
Select-String -Path .\static\index.html -Pattern 'v4.1' -Quiet
.\.venv\Scripts\python.exe -m uvicorn app:app --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000/ and Ctrl+F5. Confirm the version is v4.1 and the company is Avonbrook. Restart the synthetic server in a separate PowerShell using the **existing** synthetic archive/state (see V4_GUIDE.md; do not recreate or delete them).

## Remove the accidental synthetic import from Avonbrook

In the **Avonbrook** workspace at port 8000, log in as reviewer/admin. Evidence vault → Manage imported evidence. Select the file ending in `__synthetic-maintenance.csv` (the observed name is `9ad66b5a8d4a__synthetic-maintenance.csv`). Select **Archive incorrect / obsolete record**. Reason: `Synthetic stress-test record accidentally imported into Avonbrook; excluded from company evidence.` Confirm the company and record name, then record the lifecycle decision. Do not archive the matching file in Synthetic Works. Do not archive any original dataset file.

Close the modal, check Change monitor, and search the active evidence for `synthetic-maintenance`. The file and PRESS-X2 deadline should no longer be in Avonbrook's active evidence. At the previously tested assessment date (2026-11-27), absent other changes, structured assertions should fall from 32 to 31. The January 1 synthetic deadline is outside the 30-day horizon on November 27, so the displayed alert count can remain 27; the real AV-CAL-008 action target remains. The old checkpoint may still show the valid action-draft change. Archiving retains the file and a reasoned event in private state. Verify 42 scans and your action draft remain. Save a new checkpoint only after inspection.

See V41_GUIDE.md for the remaining acceptance tests and caveats. Do not use an old server to access v4.1 state: old code does not honor lifecycle metadata. For rollback, stop all servers and restore the private backup of both source and state. A source-only rollback can reactivate archived records.

Before pushing source, review `git status --short` and `git ls-files`. Do not commit private state, sponsor documents or exports. Keep repository visibility compliant with organizer permission.
