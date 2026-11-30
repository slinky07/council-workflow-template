# Regression corpus

The corpus lists each defect that reached a release, a review or the owner. Each entry points to a check that reproduces it. CI runs the fast corpus checks on every pull request. Follow the [regression procedure](../quality.md#regression-checks) to add an entry.

## Rules

- Add one entry per distinct defect. Use a stable ID, for example `R-0001`.
- Do not delete or weaken a corpus check without owner approval in a review PR. Mark a retired entry as superseded and give the reason.
- A corpus check uses synthetic inputs. Keep private records, credentials and logs out of the corpus.
- A check that needs a person, a device or a live system stays an open check. List it on the [release record](../release.md).
- Run the fast corpus checks in CI on every pull request and every push to the default branch. Run checks that need a simulator, an emulator or a device on the nightly schedule. Run the whole corpus before a release. Name each command in the [project brief](../project-brief.md). See [when checks run](../quality.md#when-checks-run).

## Entry fields

| Field | What to record |
| --- | --- |
| ID and status | Stable ID. Active, open check or superseded. |
| Symptom | What the user saw, in their words. |
| Engine or device | The engine, simulator, device or service where the failure appeared. |
| Failing input | The input sequence or data that reproduces the failure. |
| Check | Test path and command. |
| Results | Baseline failure and candidate pass, with revisions and receipts. |
| Fix | Issue, PR and fix revision. |
| Found by | Test, CI, reviewer, owner or user. |

## Entries

These regression checks are carried into the initial public snapshot. Historical tracker links, private revision references and raw receipts are excluded. This catalogue identifies what the bundled tests cover. It does not claim that the historical red runs can be reproduced from this repository's new history.

| ID | Symptom | Engine or device | Check | Fix | Found by | Status |
| --- | --- | --- | --- | --- | --- | --- |
| R-0001 | A failed required check must return the failure exit. | Python CLI, synthetic project | `tests/test_init_project.py::NewProject.test_check_fails_until_the_brief_is_filled` | Present in initial snapshot; planned contract change | Contract check | Active |
| R-0002 | Missing required template or learner files must not look like a run error. | Python CLI, synthetic template | `tests/test_check_template.py::DeliberateDefects.test_missing_council_skill_exits_two` and `test_missing_committed_learner_file_exits_two` | Present in initial snapshot | Regression checks | Active |
| R-0003 | Unreadable inputs and missing check modules must return run error 64. | Python CLI, synthetic fixtures | Missing-module and invalid-text checks in `tests/test_check_template.py` and `tests/test_init_project.py` | Present in initial snapshot | Regression checks | Active |
| R-0004 | Unreadable text must not produce a pass or a partial result. | Python CLI, synthetic fixtures | Invalid-text, later-rule and locale-default checks in `tests/test_cli_contract.py` | Present in initial snapshot | Regression checks | Active |
| R-0005 | Failure reasons must explain the consequence and preserve roster context. | Python CLI, synthetic fixtures | `test_failure_reasons_explain_the_user_consequence` and `test_roster_validation_failure_keeps_its_context` in `tests/test_cli_contract.py` | Present in initial snapshot | Regression checks | Active |
| R-0006 | Accepted JSON argument abbreviations must retain JSON on argument or import failure. | Python CLI, synthetic fixtures | Abbreviated-format and missing-helper checks in `tests/test_cli_contract.py` | Present in initial snapshot | Regression checks | Active |
| R-0007 | A public snapshot must exclude internal records and machine-specific paths and include its reuse license. | Repository files | `tests/test_public_snapshot.py` | Publication cleanup | Publication regression checks | Active |
| R-0008 | Installed template files must include their full MIT notice without replacing project terms. | Python CLI, empty and existing synthetic targets | `tests/test_template_notice.py` | Template notice delivery | Security review | Active |
| R-0009 | Setup writes must not follow symlinks into existing data or leave partial setup files after rejection. | Python CLI, disposable synthetic targets | `tests/test_installer_boundaries.py` | Preflight write-path validation | Security review | Active |

### Run the checks

From the public template checkout, run `python3 -m unittest discover -s tests -v` and `python3 scripts/check_template.py`. Those scripts and tests belong to the template. They are not all copied into an adopting project. The template corpus uses disposable synthetic projects.

In an adopting project, use that project's fast, nightly and release commands from its project brief. Replace the carried template catalogue with that project's own regression entries. Do not run template-only commands from an adopter directory unless those files were separately installed there.

For a new defect, record a public baseline failure and candidate pass under the rules above. Keep only sanitized receipts. Never infer an adopter's CI, device or production acceptance from these template tests.
