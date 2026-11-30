---
name: project-init
description: Use when a project starts, adopts this template, or needs a check that its agent rules, quality rules and CI gate are still in place.
---

This skill installs the core workflow in a target repository. The core is the
agent rules, the [quality rules](../../../docs/quality.md), the regression
corpus, the release record and a CI gate. The council and learning modules are
optional. One implementer runs this skill. The owner answers the questions.

## Access boundary

Use only a local target the owner controls. Review symlinks before planning or
applying. They must stay inside the intended checkout. Use owner-reviewed TOML
answers and CI commands. This setup tool does not sandbox untrusted repositories.
Do not change the target concurrently while the command runs. Apply refuses
symlinked, redirected or hard-linked setup destinations before creating files.
The installed template notice must be a standalone local file, not a link.
Preserve any existing `docs/init-report.md` and `docs/init-proposals/` before
another apply. It refreshes the report and can replace a generated proposal.

## 1. Inspect (read-only)

Run the planner from this template checkout. It writes nothing.

    python3 scripts/init_project.py TARGET

It reports the mode, the detected stacks and commands, the existing
instruction files, CI, tests and each planned action. Read the report with
the owner.

- **New project.** The target has no agent instructions, no CI and no tests.
- **Existing project.** The target has any of them. Application files stay
  unchanged. Conflicting template versions go to `docs/init-proposals/`.
  Generated proposals and the init report can be refreshed on a later apply.

Use `--mode new` or `--mode existing` only when the owner decides that the
detection is wrong.

## 2. Ask the owner

Ask each question that the report lists as open. Record the answers in an
answers file, for example `init-answers.toml` at the target root. Do not
guess an answer. An open answer blocks only the actions that depend on it.

For every project:

- Purpose, users and the normal user path to protect.
- The source of truth when sources disagree.
- Who may merge, release, change data and grant access.
- The exact test, lint and build commands. The fast corpus command for each
  PR. The nightly command for simulators, emulators or devices.
- The engines and devices to check. Which ones only the owner can run.
- The changes that wait for human review.
- The optional modules: `council`, `learning`, both or none.

For an existing project, also ask which source wins. Record each answer under
`[precedence]`:

| Key | Question | Choices |
| --- | --- | --- |
| `rules` | An existing instruction conflicts with a template rule. Which wins? | `existing`, `template`, `ask` (decide each conflict) |
| `instruction_file` | Which file holds the canonical agent rules? Other files point to it. | `AGENTS.md` or the existing file name |
| `ci` | The repository has CI. What happens to the quality workflow? | `keep` (report gaps only), `add` (new workflow next to the old one), `replace` |
| `pr_template` | The repository has a PR template. | `keep`, `merge`, `replace` |
| `legacy_tests` | Much existing code has no tests. | `characterization` (test the code a task touches), `backfill` (plan tests for existing behavior) |
| `failing_tests` | Some existing tests fail today. | `fix-first`, `quarantine` (open check with an issue, owner and date) |

Ask every owner for the testing level. Nothing is forced. Record the answers
under `[quality]`, with a reason:

| Key | Question | Choices |
| --- | --- | --- |
| `tdd` | How strict is test-first development? | `strict`, `standard`, `advisory` |
| `regression` | Must each defect fix start with a failing regression check? | `required`, `recommended` |
| `reason` | Why this level? | free text |

See [testing level](../../../docs/quality.md#testing-level). The precedence
answers do not change the testing level. Record the level in the project
brief. The owner can change it later through a review PR.

When the owner selects the `council` module, ask about the spawn guard.
Record the answer under `[council]`:

| Key | Question | Choices |
| --- | --- | --- |
| `guard` | Block a reviewer spawn that does not use the formal name? | `on`, `off` |

The guard hook files are added only for `on`. Until the owner answers, they
are not added. See [council names](../../../docs/council-names.md#spawn-guard).

## 3. Apply

    python3 scripts/init_project.py TARGET --apply --answers TARGET/init-answers.toml

In a new project the script creates the core files, the CI workflow and the
init report. In an existing project it creates only missing files. It writes
proposals for conflicts and adds the CI workflow only when `ci` is `add` or
`replace`. A command that the owner has not given becomes a CI step that
fails with a message. The gate stays red until the owner fills it.

The full template notice is copied to `docs/template-license.txt`. Keep it with
redistributed template files. Do not replace the application's root license.

Then merge each proposal by hand under the owner's `rules` answer. Keep the
owner's existing rules that do not conflict. Fill the
[project brief](../../../docs/project-brief.md). Remove links to modules that
the owner did not select. The report lists them.

## 4. Prove the gate

The setup is not done until CI has caught a failure.

1. On a task branch, add one test that fails on purpose. Push it. CI must go
   red on the PR.
2. Make the test pass. CI must go green.
3. Record both runs as corpus entry `R-0000` with status Active.

If CI stays green on step 1, the gate does not work. Fix the workflow before
any other task.

## 5. Owner steps

The script prints these. It cannot do them.

- Turn on branch protection for the default branch. Mark the quality
  workflow jobs as required checks.
- Add the secrets and signing that CI needs.

Record each step as done or pending in the project brief.

## 6. Check later

    python3 scripts/init_project.py TARGET --check

Use `--format json` for machine-readable results. The text summary uses the
same results. Exit codes are 0 (pass), 1 (warning, inconclusive or required
skip), 2 (failed check) and 64 (could not run). See
[check results](../../../docs/quality.md#check-results).

The check fails when a core file, the complete template notice, the quality link,
the PR template lines, a workflow text mention of `pull_request`, or the filled
brief rows are missing. The workflow text check is a static hint. A comment can
match it. It does not prove valid YAML or an actual CI run. Use the real PR gate
proof above. A repeated apply may refresh the report and generated proposals.
