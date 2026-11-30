# Release record

Copy these fields into the release issue, the release PR or a dated file. Fill each field before the owner decides to release. Mark a field that does not apply as inapplicable.

| Field | What to record |
| --- | --- |
| Release and owner | Version or tag. The person who decides to release. |
| Revision | The full commit that CI checked and that the release uses. |
| Required checks | The CI run for this revision. List each required check and its result. |
| Regression corpus | The command and its result at this revision. The number of entries that ran. |
| Device and engine checks | The simulators, emulators, devices and engines checked. Give the date and the result for each. |
| Open checks | Each check that needs a person, a device or a live system and did not run. Each flaky check under repair. Give the owner and the next step for each. |
| Tests removed or loosened | Each test that this release removes, skips or loosens since the last release. Link the reason and the approval. |
| Recovery | The rollback or restore path and the evidence that it works. |
| After release | The running revision and the health check result. |

Follow the [quality rules](quality.md) and the delivery checks in the [task and decision guide](governance.md).
