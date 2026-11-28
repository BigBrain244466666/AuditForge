# AuditForge v4.1 — Evidence lifecycle and stabilization

## What changed

- Reviewers can archive, restore or supersede imported binaries and submitted text. The supplied ZIP is immutable. No destructive delete button. Archived bytes/saved text remain available to the reviewer in the lifecycle dialog; active analysis, normal evidence search, graph, report and retrieval exclude archived records and their dependent transcriptions. Older exports/checkpoints/events remain historical. The original file for an archived binary is retained byte-for-byte; text submissions download the saved indexed text, not a guarantee of verbatim reconstruction of every blank line or truncated block.
- Supersession links an old imported record to a different active indexed imported replacement. It does not edit the old bytes, make any automatic claim that the new record is correct, or support overwriting base ZIP files. Import the replacement first, inspect both and then supersede the old record. If the old record is restored, both can become active and disagree. Archive/restoration applies to current working evidence regardless of selected assessment date, not a full point-in-time evidence replay.
- Each decision requires a meaningful reason and an expected revision. Reviewers can download retained evidence and inspect the lifecycle history. Re-upload of an exact archived item is rejected rather than silently reactivating it. Stored closure evidence and related findings may become invalidated; a restored file does not silently restore those invalidated approvals. Existing clause decisions are conservatively invalidated when an active import is archived or superseded. Re-review them. The underlying event records remain.
- Each workspace is scoped by its configured private state directory. Cookie names and signatures are scoped to the directory, so a login for one workspace does not authenticate another even if both use the same secret. Different state directories are mandatory. This is separate-session behavior, not a hosted multi-tenant account system. Demo mode is identified by the configured company label containing `synthetic` or `demo only`. Banner and confirmation show the destination workspace before uploads. The fixed Avonbrook public website refresh is blocked in the synthetic workspace.
- Review history resolves current evidence, stored review subjects and checkpoint targets where possible; legacy or unresolvable events retain their IDs. The original ID remains visible. No individual employee identity is inferred from a shared role. Individual accounts and account administration are intentionally deferred to a separately designed and audited feature.
- General finding PDF titles use the human-readable finding subject. Maintenance recommendations explicitly address schedule reconciliation, actual service records, equipment condition, production impact and verified completion. Generic date mentions are suppressed if the same source and date already establish a recorded deadline; unclassified dates remain qualified. These are not proof of actual work.

## Test A — clean the accidental Avonbrook record

Follow UPGRADE.md exactly. Verify the active evidence and counts, the archive reason and the original bytes. Never restore the accidental test file in Avonbrook. Do not change the actual findings or claim closure merely because a file was removed.

## Test B — synthetic supersession and restoration

Use port 8001, with the existing `private-synthetic-v4` state. In the synthetic workspace only, import a clearly named new supported CSV or text record, inspect it, then use Manage imported evidence to archive it. It disappears from active search. Review history records the action; the lifecycle list retains the file. Restore it and confirm it reappears. To test supersession, import a second distinct reviewable record, choose the first active record and select the second as replacement. Both files remain privately retained, but only the new record is active. Record the actual synthetic reason. This deliberately exercises software behavior rather than making real quality decisions.

## Test C — reviewer authority and stale approvals

Operators can still submit evidence but cannot manage lifecycle. On a synthetic-only reviewed finding, archive its supporting submitted text as reviewer. Check that it reopens and that the history records `review_invalidated`. Restore the text and confirm it does not become reviewed closed until resubmission and reviewer approval. A missing finding is not automatically closed.

## Test D — persistence and workspace boundaries

Stop and restart both servers using the same state paths. Sign in again if needed. Confirm your archive event, uploaded originals, original scans, action draft and both checkpoint histories remain. Confirm the two workspace banners and role sessions independently. No real records should enter the demo workspace, and no synthetic records should enter the real company workspace.

## Test E — final live checks

Run a Spur query using the existing credentials and verify deterministic checks separately from model suggestions. Retry website retrieval and read diagnostics; a network failure must preserve the previous snapshot. Perform a real manual/GPT/AuditForge comparison using permitted evidence; do not substitute server reconstruction time for human task completion time. Test remote deployment using separate strong role credentials and HTTPS. The app is preparation-only, not certification or a fully audited production QMS.
