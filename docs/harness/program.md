# Harness improvement program

The owner edits this file. An agent never edits it.

The harness is everything around the model: rules, skills, routes, role briefs, guides, templates and check scripts. This program lets an agent improve the harness one small change at a time. Fixed judges decide what to keep. It follows the keep-or-discard loop of Karpathy's autoresearch (program.md, one editable file, a fixed judge, a results log), applied to the harness instead of model training.

## Objective

Improve these measures without making any of them worse:

| Measure | Judge | Direction |
| --- | --- | --- |
| Correct route and verified skill load | [Routing trial](../trials/skill-routing.md) | Higher |
| Correct answer or correct "unknown" from evidence | [Retrieval trial](../trial.md) | Higher |
| Regression checks that pass | The project's regression corpus, when present | All pass |
| Input and output tokens per fixed task | Client usage records for the same trial prompts | Lower or equal |

A project can add measures in its [project brief](../project-brief.md). Record the baseline for each measure before the first run.

## Sandbox

Each run may change **one** of these, in one file:

- One skill description or skill body under `.agents/skills/`
- One route row in the workflow skill
- One role brief under `.codex/agents/`
- One section of one guide under `docs/`

Each run must not change:

- This file, any judge, any trial question, answer key or rubric, or any check script
- `docs/evidence.md` or any regression corpus entry
- Owner policy: `AGENTS.md`, `docs/quality.md`, `docs/governance.md`, `docs/release.md`, `docs/project-brief.md` and `docs/regressions/README.md`. Propose a change to any of them in the run notes instead. The owner decides.
- Anything under `tests/`

## Inputs the agent reads

- Run records, PR check results and failed checks since the last run
- Routing and retrieval trial receipts
- Regression corpus entries and lessons marked superseded
- The [results log](results.tsv), including discarded runs

The agent does not read answer keys, rubrics or evaluator-held fixtures. If the session can read them, mark the run invalid.

## Loop

1. Read this file, the inputs and the results log. Do not repeat a hypothesis that the log shows as discarded, unless the run notes give a new reason.
2. Write one hypothesis in one sentence. Name the measure it should improve and the single file it changes.
3. Pin the baseline commit. Make the change on a task branch.
4. Run the judges at the baseline and the candidate with the same prompts, catalog, model and budget. The evaluator runs the judges, not the agent that made the change.
5. Keep the change only if its target measure improves and no other measure gets worse. Otherwise discard it.
6. Append one row to the results log for every run, kept or discarded.
7. Open a PR for a kept change. Link the results row and the receipts.

## Budget and stop rule

- One hypothesis per run. At most one run per week unless the owner sets another rate.
- Stop the run at the token or time budget set in the task. Record the partial result.
- Stop the program after three discarded runs in a row. Record the pattern and ask the owner for a new direction.

## Human review

- Every kept change goes through a review PR.
- A change to a policy, a rule that applies to every task, a judge or a check needs the owner's approval under the project's governance rules.
- Use the [council](../../.agents/skills/council/SKILL.md) when a change affects review, access or delivery.

## Known risks

- **Judge leakage.** An agent that sees the answer key can game it. Keep keys with the evaluator.
- **Overfitting to the trial.** A change that helps only the fixed prompts can hurt real tasks. Rotate in new prompts when the owner updates the trials, and keep the old ones as controls.
- **Lost negative results.** A discarded run is evidence. Always log it.
- **Small samples.** One pass on one prompt is weak. Prefer several prompts per measure and report numerator and denominator.
