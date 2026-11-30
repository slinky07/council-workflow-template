# Project brief

Fill this in during adoption. The [project init skill](../.agents/skills/project-init/SKILL.md) asks the owner for each field. Keep it short. Link each rule to the document or command the project maintains. Mark an unknown with its owner and the next check. Mark an unused item as inapplicable.

| Field | Project entry |
| --- | --- |
| Purpose and audience | What should a user accomplish? Who uses the project? |
| Owner and authority | Who decides product direction? Who may merge, release, change data or grant access? Where is each approval recorded? |
| Normal user path | What should stay simple? Which behavior must a change preserve? |
| Decisions and contracts | Link accepted decisions, amendments, public interfaces and design rules. |
| Code and workspace | Name the default branch, working directory, task checkout convention and sources of local-only work. |
| Data and trust | Name the synthetic fixtures, protected inputs and permitted external calls. Describe retry and recovery requirements where applicable. |
| Skill routes and roles | Record approved optional skill names, sources and applicable lanes. Name extra specialists only when needed. |
| Source of truth | Name what defines correct behavior when sources disagree, for example accepted decisions or a shipped upstream app at a pinned commit. State which sources are read-only. |
| Checks | Give the working directory, exact commands, expected results and any manual acceptance checks. Name the CI checks that must pass before merge. |
| Testing level | The TDD level (`strict`, `standard` or `advisory`) and the regression level (`required` or `recommended`) the owner chose. Record the date, the reason and any exception to [Keep tests honest](quality.md#keep-tests-honest). See [testing level](quality.md#testing-level). |
| Engines and devices | List the engines, simulators and devices to check for user-facing changes. Mark which ones only the owner can run. |
| Regression corpus | Give the corpus location. Give the fast command that CI runs on every PR, the nightly command and the release command. See [regressions](regressions/README.md) and [when checks run](quality.md#when-checks-run). |
| Adoption | Record how the project adopted this template: new or existing project, the date, the init report (`docs/init-report.md`) and the owner's precedence answers. |
| Human review | List the changes that wait for the owner, for example first live backend connection, credentials, policy or judge changes and signing. Everything else merges on the required checks. |
| Delivery and recovery | Link the release procedure. State how to identify the target, verify a backup or rollback and confirm the running revision. |
| Current work | Link the issue tracker, active milestone and decision index. |

Use the owning issue to record temporary state. Keep credentials and private infrastructure details in the project's approved private store.
