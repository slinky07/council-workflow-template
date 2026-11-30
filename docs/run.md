# Review run record

Copy the fields below into the owning PR or a dated run file. Record only the fields that apply. Store synthetic inputs and sanitized receipts.

## Problem

- Question, issue, decision owner and allowed actions
- Source revision and branch
- Owner and privacy restrictions, effective read access and available tools
- Expected outcome, time or attempt budget, acceptance checks and stop rule

## Change

| Role | Actual dispatch mode, label and child ID | Skill file loaded or unavailable | Input and output receipts |
| --- | --- | --- | --- |
| <role> | <named agent, standard child with brief, or parent only; label; child ID> | <path or reason> | <links or hashes> |

- Each original first report, its cited findings and source revisions. Flag coordinator steering. Link the fresh review to the original.
- For each reviewer who proposes or reviews an issue or PR, record the tracker search and the links and states of related items. State which item to use and what work remains. Record a search with no match or an unavailable source.
- For restricted access, record the reviewer's requested queries and results or the export date and coverage. Mark new or completed work unverified if the search was incomplete.
- Material disagreement, source checked and unresolved questions
- Decision, accountable person and next action

## Known accepted risks

- Each accepted finding touched: ID, accepted severity and scope, current state and current evidence. Include findings that reopened. Write "None touched" when none apply. Follow [acceptance scope](findings.md#acceptance-scope). This report does not grant or renew acceptance.

## Checks

- Exact commands, expected and observed results, tested revision
- Client, model and effective access where relevant
- Baseline and candidate revisions, identical prompt and allowed inputs for a trial
- Missing checks, limits and release state
- Review value: findings that changed the work, findings without a detecting check, and each reviewer's input and output tokens when the client reports them. Use these counts to decide where optional review helps.

Save the prompt, input manifest and complete answers for a retrieval trial. Keep the answer key outside the learner's scope. A parent-only answer supplies no evidence of child dispatch.
