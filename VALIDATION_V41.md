# V4.1 validation — November 28, 2026

## Regression suite

`AUDITFORGE_DATA=/mnt/data/fabieworks.zip AUDITFORGE_STATE=<temporary directory> python -m unittest discover -v`

**73 tests ran in 52.195 seconds; all passed.** This includes the 67 previous tests and six new lifecycle/session/report regressions. Tests used the supplied archive and independent synthetic fixtures, temporary SQLite state, and mocked external responses where applicable. No user's live private state or keys were accessed.

New tests: binary import/archive/restore with checkpoint comparison and byte retention; archive of approved text reopens finding and restoration cannot revive approval; supersession; reviewer and workspace permissions; cookie/signature isolation between state directories; maintenance PDF subject/action/date deduplication. Archived evidence is unavailable through ordinary evidence/source routes, retained for reviewer download, and cannot be reactivated by identical upload.

## Browser validation

All 16 existing workspaces passed `browser_test.py` using Chromium and an in-process HTTP bridge to FastAPI. Reviewer and operator navigation passed; no uncaught JS errors reported. `browser_lifecycle_test.py` separately passed synthetic banner, confirmed text submission, archive, restore, readable review history and no uncaught JS errors. Node syntax check passed. The new UI was visually inspected in Chromium. These are not remote deployment tests.

## Original archive cleanup rehearsal

A separate temporary instance of the original archive (no saved transcriptions or website evidence) returned 55 candidate findings, 31 structured assertions and 26 deadline alerts. Importing the exact synthetic maintenance CSV structure increased assertions to 32. Archiving it restored 31 assertions and 26 deadline alerts, with zero net changes relative to the saved initial evidence checkpoint. The archive event remains in review history. The supplied ZIP SHA-256 was identical before and after the experiment; the imported record was excluded from normal retrieval and retained privately. The user's actual live state still requires verification. Their action draft may add an independent deadline alert.

## Report verification

Generated the original archive EQ-04 general investigation PDF and rendered both pages. The title is `EQ-04 / Maintenance due`, maintenance-specific response is present, and the date mention duplicate is reduced from three events to two, keeping the recorded deadline and source provenance. Both pages visually inspected; no overlap observed.

## Boundaries

Only uploaded evidence is mutable by lifecycle. The original supplied archive is immutable. Archiving is not physical deletion, nor retrospective evidence replay; older reports and checkpoints are historical. Clause review decisions are conservatively invalidated on archive/supersession. Roles are shared, not individual employee identities. This is a local prototype, not an independently audited multi-tenant system. Existing user state, process-restart behavior on the user's machine, live Spur and website connectivity, HTTPS hosting and human comparison experiment remain to be confirmed. Do not downgrade source alone after using lifecycle functionality: v4.0 does not honor the new metadata.
