# Findings log

The log keeps each council finding that needs action until it is closed. A finding in a report can be lost after its PR merges. A row here stays.

## Rules

- The coordinator or evaluator writes the log in a task branch and PR. Reviewers stay read-only and do not edit it.
- Search the log before you add a row. Look for the same behavior under other names. Update the existing row instead of adding a duplicate.
- Give each new row the next ID: `F-0001`, `F-0002`, and so on. Never reuse an ID.
- Use one status:
  - `open`: the problem exists, or it is not yet checked.
  - `fixed`: a named check passed on a named revision. For a defect, the regression check also goes into the [regression corpus](regressions/README.md).
  - `regressed`: a fixed finding failed again. Keep the same ID.
  - `accepted`: the owner accepts the risk. Record the owner, the date and the reason. Only the owner sets this status.
- A finding that no current evidence supports stays `open` with the gap in its summary. Do not close it on a guess.
- Keep secrets, private data and real customer data out of the log.

## Acceptance scope

`accepted` holds only for the same finding, at the same or lower severity, in the same or narrower scope. Preserve the severity and scope covered by the owner's decision in Updated. Compare new evidence with that decision, not with a later observation.

A higher severity or a wider scope sets the status back to `open`. Keep the original ID. Record the old acceptance, the new evidence and the reason it reopened in Updated. Only the owner sets `accepted`. An agent may record the owner's decision but never proposes or renews it.

For a finding tied to one file, Scope can name the path and a content fingerprint, such as `sha256` of the affected lines. Record which lines or content the fingerprint covers. A separate instance in that file gets a new ID. A worse recurrence of the original instance keeps its ID and reopens.

## Known accepted risks

Every council report includes **Known accepted risks**. List each accepted finding the review touched. Give its ID, accepted severity and scope, current state, and the evidence for any change. Include a finding that reopened during the review. Write "None touched" when none apply. A report does not grant or renew acceptance.

## Worked example

This example is synthetic. It is not an accepted project risk. The two rows show one entry before and after it reopens. In the real log, update that entry's row instead of adding a duplicate.

| ID | Status | Severity | Scope | Summary | Found | Check | Updated |
| --- | --- | --- | --- | --- | --- | --- | --- |
| EXAMPLE-1 | `accepted` | P3 | Settings help text at narrow widths | The help text wraps awkwardly. | Synthetic review at revision example-a | Inspect Settings at 320 px. | 2026-11-28: Example owner accepted this P3 in Settings help text because it stayed readable. |
| EXAMPLE-1 | `open` | P2 | Settings help text at narrow widths | The help text now covers the Save button. | Synthetic review at revision example-b | Inspect Settings at 320 px. | 2026-11-29: Reopened the same ID. The prior owner acceptance covered P3 wrapping only. The recurrence is P2 because Save is blocked. |

## Entry fields

| Field | Content |
| --- | --- |
| ID | `F-` and four digits |
| Status | `open`, `fixed`, `regressed` or `accepted` |
| Severity | The project's severity scale, or P1 (wrong, harmful or blocking), P2 (clearly worse) and P3 (polish) |
| Scope | The affected screen, file, endpoint or behavior. Include a content fingerprint when useful. |
| Summary | One sentence, from the user's point of view |
| Found | Reviewer title, run record or PR, and revision |
| Check | The check that shows the problem or proves the fix |
| Updated | Date, revision and the reason for the last status change |

## Entries

This public template starts a new findings history. Historical project records are not included. The known implementation limit below remains open. Reproduce it before claiming a runtime failure or a fix.

| ID | Status | Severity | Scope | Summary | Source | Check | Disposition |
| --- | --- | --- | --- | --- | --- | --- | --- |
| F-0008 | `open` | P3 | Roster `sync` under non-UTF-8 write defaults | The reader uses UTF-8, but `sync` still writes in the locale encoding. A non-UTF-8 run may fail or produce a file the checker cannot read. | Bundled `scripts/council_agents.py`; source review, runtime outcome unverified | Run `sync` with a controlled non-UTF-8 write default and a non-ASCII role fixture. | Open. No risk acceptance or writer change is included in this publication. |
