# Task and decision guide

## Problem

Use the owner's approved decisions to define what should happen. Use pinned source and tests to describe the implementation. Verify claims about a running system with dated observations from that system. If those sources disagree, record the conflict in the owning issue. Resolve it with the decision owner before changing the affected behavior.

## Change

1. Check existing issues and PRs before proposing work. Use the existing item when it covers the goal. Link partial matches and state what remains. Record the goal, owner, prerequisites, authorized changes and tools, expected user outcome, check commands and stop rule in the owning issue. Note any change to the normal user path. Wait for a missing decision before starting work that depends on it.
2. Start a task branch from the current default branch. Use an isolated checkout if other work is present. Keep one implementer responsible for integration.
3. Route the task through the [workflow skill](../.agents/skills/project-workflow/SKILL.md). Follow the [quality rules](quality.md) at the testing level the owner set in the brief: test changed behavior and failure cases, and reproduce a defect before the fix when the level requires it. Run the project's applicable lint, type, test and build checks.
4. Use a [council review](../.agents/skills/council/SKILL.md) before merging changes to access, permissions, retained evidence, data migration, backup, restore or deployment. Routine edits can use the normal PR checks. Escalate unresolved disagreements that affect acceptance.
5. Open a focused PR. Record the problem, change, tested revision, results and unrun checks. Review the diff and relevant checks at the final revision. CI must check the final revision with the required checks from the [project brief](project-brief.md). An implementer's own test report supports CI results; it does not replace them. Merge through the PR under the owner's authority. A change on the brief's human-review list waits for the owner. Other changes can merge when the required checks pass, if the owner granted that authority. Update the clean default checkout after merge.

Track work as proposed, ready, running, verifying or done. Use blocked with the missing prerequisite and next action. Record a failed attempt before a retry. Close the task when its acceptance checks pass. Leave deferred acceptance visible.

### Decision record

For a change to an accepted rule, open a decision record on the task branch. Give it a stable ID. Record the question, options, chosen behavior, consequences, verification, status and decision owner. Link the issue and any earlier decision. Keep it **Proposed** until the owner accepts it. Record acceptance and its date. If a newer decision replaces one, link both and mark the old one **Superseded**.

### Edge cases

Describe the situation, the user's expected outcome, options, recommendation and likelihood. Use a reversible default for a rare case only if it preserves existing user data, schema, accepted decisions and the normal user path. For other cases, use a specific existing approval or ask the owner about the affected choice.

### Unknowns and open questions

- An unknown blocks only the actions that depend on it. Work that records the unknown and does not rely on it can continue. Name the blocked action and the evidence that would unblock it.
- An open owner question can affect a PR's changed paths. If the brief's source of truth answers the question, apply that behavior as a reversible default under the edge-case rule above. Record the question, the default and its source in the PR. The owner can reverse it later. If the source of truth does not answer it, wait for the owner before merging that part.

## Checks

- For a data change, identify the target and the recovery point. Verify restore or rollback on an isolated target before a live change. Preserve original evidence. Check the result and the behavior of a retry.
- Record authorization for live requests, external writes and release in the task or the [project brief](project-brief.md). Check target identity, revision and recovery before release. Verify health and the running revision afterward.
- Use the [release record](release.md) for each release. Report issue, PR, merge and release status separately. The review record establishes what reviewers saw. An acceptance claim requires the corresponding execution or user check.
