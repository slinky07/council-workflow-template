# Quality rules

These rules apply to every task in every project that uses this template. They do not depend on a council review. The [project init skill](../.agents/skills/project-init/SKILL.md) installs them. The project brief names the commands that enforce them.

## Testing level

The owner chooses how strict testing is. No level is forced. The owner records the level, the date and the reason in the [project brief](project-brief.md) and can change it at any time. If the brief sets no level, ask the owner. Until the owner answers, use the `standard` TDD level and the `required` regression level.

| TDD level | New and changed behavior |
| --- | --- |
| `strict` | Follow the cycle below for every change. A test written after the code needs owner approval in the PR. |
| `standard` | Follow the cycle for logic, data, interfaces and failure paths. A test written after the code is allowed for layout, visual polish and short experiments. Label it in the PR. |
| `advisory` | Tests are encouraged, not required. The PR states which tests exist and which behavior is untested. |

| Regression level | Defect fix |
| --- | --- |
| `required` | Follow [Regression checks](#regression-checks) for every defect. |
| `recommended` | Follow it when practical. When skipped, the PR states the reason and the risk. |

The rules in [Keep tests honest](#keep-tests-honest) apply at every level unless the owner writes an exception in the brief.

## Test-driven development

At the `strict` and `standard` levels, use the cycle for new behavior and for changed behavior.

1. **Red.** Write a test for the expected behavior. Run it. It must fail for the expected reason. Save the result.
2. **Green.** Write the smallest change that makes the test pass. Run the test again.
3. **Refactor.** Improve the code with all tests green.

A test written after the code is useful, but it is not TDD. Label it "test written after" in the PR. Do not claim TDD without the red result.

For legacy code with no tests, write characterization tests first. They record what the code does now. Then change the code with the cycle above. Add tests only for the code that the task touches.

## Regression checks

At the `required` regression level, use this procedure for every defect fix. At `recommended`, use it when practical. A passing test count does not show that a reported failure is covered. The check must contain the input that failed.

1. Write the regression check before the fix. Run it on the baseline. It must fail for the reported reason. Save that result.
2. Fix the implementation. Run the same check on the candidate. It must pass. Save that result.
3. Keep one adjacent case that passed before and still passes, for example the same control with another key or pointer action. It shows that the fix did not break a neighbor.
4. Use the same input sequence and the same engine or device as the report. If that engine or device is unavailable, record an open check. Do not substitute a different engine in silence.
5. Add an entry to the [regression corpus](regressions/README.md). Link the check, both results and the fix revision.
6. For a critical handler, such as focus, keyboard, retries, save boundaries or migrations, test the check against at least one deliberate defect. The check must fail on that defect. Record each surviving defect as a missing check or give a reason.
7. If a check needs a person, a device or a live system, name it as an open check in the PR and the [release record](release.md).

## When checks run

| When | What runs | Gate |
| --- | --- | --- |
| Every pull request and every push to the default branch | Lint, type and build checks, the full test suite and the fast regression corpus | A red run blocks the merge |
| Nightly, or on a schedule the owner sets | Checks that need a simulator, an emulator, a device or a slow engine | A red run opens or updates an issue |
| Before a release | Everything above, plus the open checks on the release record | The [release record](release.md) lists each result |

The project brief names each command. CI runs them. An implementer's own test report supports CI results. It does not replace them.

## Keep tests honest

- Do not delete, skip or loosen a test to make a check pass. If a test is wrong, explain why in the PR. A change to a corpus check needs owner approval.
- List every test that a PR removes, skips or loosens. Give the reason and the approval.
- Do not retry a failed check until it passes. A flaky check gets an issue, an owner and a date. Mark it as an open check until it is fixed. Keep it on the release record.
- Keep the test inputs synthetic. Keep private records, credentials and logs out of tests and fixtures.

## Check results

Use this shared result model for check commands. Each check has one state and a stable ID. The run has one exit code.

| Check state | Meaning | Run exit | SARIF 2.1.0 kind |
| --- | --- | --- | --- |
| `pass` | The check ran and found no problem. | 0 when all required checks pass and no warning remains | `pass` |
| `warn` | The check ran and found a minor problem. | 1 | `fail`, level `warning` |
| `inconclusive` | The check ran but could not prove the result. | 1 | `open` |
| `skipped` | The check did not run. | 1 for a required skip or when every check skipped | `notApplicable` |
| `fail` | The check ran and found a problem. | 2 | `fail`, level `error` |
| `could not run` | Bad input, invalid config, a missing tool or an unreadable source prevented a run result. | 64 | Tool error, no results |

- Exit 0 is green. Every required check must pass. A required skip, an inconclusive result and a run error are never green.
- A result other than `pass` states the reason from the user's point of view. For example: "The simulator did not start, so no UI test ran."
- A skip records its approval: owner, date and reason. Without all three, report `warn` and explain the missing approval. Do not infer approval from this metadata.
- An approved optional skip can coexist with exit 0 only when another check passed. An empty run exits 1.
- A failure takes precedence over warnings and skips. Exit 64 takes precedence when the run cannot give a result. It means neither a pass nor a product failure.
- Keep check IDs stable across text and JSON output. Do not repeat an ID within a run.

### Output contract

`python3 scripts/init_project.py TARGET --check --format json` and `python3 scripts/check_template.py --format json` print one JSON object. The default text summary uses the same object.

| Field | Content |
| --- | --- |
| `checks` | One object for each check: `id`, `state`, `reason`, `required` and `approval`. |
| `exit_code` | The process exit code: 0, 1, 2 or 64. |
| `error` | `null` for a completed run. A user-facing reason for exit 64. |
| Check `approval` | `null` when absent. An approval has `owner`, `date` and `reason`. |

A run error has an empty `checks` array. Do not publish partial results as a completed run. `could not run` is a run error, not a check state. The SARIF column defines the mapping only; these commands do not emit SARIF.

The init check reports eleven required checks: `core.quality`, `core.release`, `core.regressions`, `core.license`, `pr.weakened-tests`, `pr.red-result`, `rules.quality-link`, `ci.pull-request`, `brief.exists`, `brief.regression-command` and `brief.testing-level`. `core.license` checks the complete notice, with line endings normalized. If the brief is missing, its two settings checks cannot run. They carry no inferred skip approval.

`ci.pull-request` is a static text hint. Any `pull_request` mention can match, including a comment. This check does not parse YAML or prove GitHub execution. Record an actual failing PR run and a passing run before relying on the gate. File checks do not establish required-check enforcement or production acceptance.

The template check reports five required checks: `template.skills`, `template.roles`, `template.required-text`, `template.init-sources` and `template.trial-export`. These checks inspect workflow files and exports. They do not execute an adopter's product tests or prove its CI gate.

This contract changes the old init failure exit from 1 to 2. Bad targets and the template itself now exit 64 instead of 2. Run-error messages now go to stdout in both text and JSON formats; the old init target errors went to stderr. Callers must update any exit-code comparisons and error-stream handling. A nonzero exit still blocks CI.

Inspected workflow text uses UTF-8. Unreadable text, including invalid encoding, produces no results and exits 64. The check must not replace invalid bytes and report a pass. Plan and apply keep their existing survey behavior. Argument errors preserve JSON output for the parser's accepted abbreviations of `--format`, including when the shared helper is unavailable.

## Learn from escaped defects

When a defect reaches a release, a review or the owner, add a regression check and a corpus entry. If an agent rule or skill allowed the defect, update that rule or skill in the same task or in a linked task. Use the [learning loop](learning.md) when the cause is not clear.
