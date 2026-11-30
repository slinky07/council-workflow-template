---
name: project-workflow
description: Use when asked to list project skills, choose a workflow, or route a task to the guides and checks it needs.
---

A bare `$project-workflow` lists the routes below and their exact calls. For a
specific task, select the relevant row and explain the choice. For a request
to do the work, read the selected guide and perform its checks within the
task scope. A request for a route ends with the route.

Read [AGENTS.md](../../../AGENTS.md) and the [project brief](../../../docs/project-brief.md)
for local decisions and commands. The bundled calls are `$project-workflow`,
`$project-init` and `$council`. The `$ecc:…` calls below are optional examples. Use the exact
approved skill from the project's catalog when the project specifies one.
If an explicitly requested skill is missing, name it and use the manual steps
that fit the task. If a picker shows duplicate names, check the source path.
Record the guide actually read. Skill selection grants no tool access.

| Task | Skill to call when available | What to do with the project files |
| --- | --- | --- |
| Start or adopt a project | [`$project-init`](../project-init/SKILL.md) (bundled) | Inspect the target first. Ask the owner the open questions and precedence questions. Never overwrite an existing file. Prove that CI goes red on a failing test before other work. |
| Plan or triage | `$ecc:issue-review` | Check existing issues and PRs across all states before proposing work. Link matches and describe the remaining gap. Read accepted decisions. Define dependencies and a check the owner can repeat. |
| Change implementation or an interface | `$ecc:contract-first` for a shared contract | Find the current behavior and callers. Check one success case and the affected failure cases. |
| Review user interaction | `$ecc:accessibility` | Follow the affected path. Check input, feedback, focus, and recovery with the relevant interface. |
| Compare quality or performance | `$ecc:benchmark-methodology` | Pin the sample and baseline. Repeat the same measurement after the change. |
| Review access or private data | `$ecc:security-review` | Trace who can perform the operation and which data crosses the boundary. Check rejection as well as success. |
| Prepare release or recovery | `$ecc:deployment-patterns` | Identify the target, required authority, health check, and recovery proof. Use the project's release procedure. |
| Maintain decisions and lessons | `$ecc:living-docs-governance` | Find the document that owns the claim. Link its evidence. Test a durable lesson with the retrieval trial. |
| Verify and deliver | `$ecc:verification-loop` | Run the project's applicable checks. Record the revision, results, remaining limits, and PR status. |
| Improve the agent workflow itself | None; follow the [harness program](../../../docs/harness/program.md) | Change one skill, route, role brief or guide section per run. Run the fixed trials on the baseline and the candidate. Keep the change only if its measure improves and no other measure gets worse. Log every run, including discarded ones. |
| Get independent review | [`$council`](../council/SKILL.md) (bundled) | Give each selected reviewer the full question. Let reviewers choose their own sources and leads within authorized access. Collect their findings and checks on related work before synthesis. |

For example, `$project-workflow Compare the time needed for a clean build`
selects the measurement route. Use the project's build command on the same
inputs at the baseline and candidate revisions.
