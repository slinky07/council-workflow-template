# Council workflow template

Use this template to give a project a working set of agent instructions, formal skills, specialist reviews and a way to test what agents learn. The core workflow runs from files in the repository. External skill packs are optional.

## Start a project

The template has a core and two optional modules.

| Layer | Contents | Required |
| --- | --- | --- |
| Core | Agent rules, [quality rules](docs/quality.md) (TDD and regression checks at the testing level the owner chooses), [regression corpus](docs/regressions/README.md), [release record](docs/release.md), [project brief](docs/project-brief.md), [governance](docs/governance.md), PR template and a CI gate | Yes |
| Council | [Council skill](.agents/skills/council/SKILL.md), [reviewer roles](.codex/agents/) and [run record](docs/run.md) | Optional |
| Learning | [Learning loop](docs/learning.md), [evidence ledger](docs/evidence.md), [trials](docs/trial.md) and the [harness program](docs/harness/program.md) | Optional |

Use the [project init skill](.agents/skills/project-init/SKILL.md) for a new project and for an existing one. Run it only on a local target you control, with owner-reviewed TOML answers and CI commands. Inspect target symlinks before planning or applying. They must not point outside the intended checkout. Apply refuses symlinked, redirected or hard-linked setup destinations before writing files. The template notice must be a standalone local file. Do not modify the target concurrently. This tool is not a sandbox for untrusted repositories.

Before applying again, preserve any existing `docs/init-report.md` and `docs/init-proposals/`. Apply refreshes the report and can replace a prior generated proposal. From this checkout, with Python 3.11 or later:

1. Inspect the target. Nothing is written: `python3 scripts/init_project.py TARGET`
2. Ask the owner the open questions in the report. For an existing project, the owner also decides which source wins when its rules conflict with the template. Save the answers in a TOML file.
3. Apply: `python3 scripts/init_project.py TARGET --apply --answers TARGET/init-answers.toml`. In an existing project the script preserves application files and writes conflicts to `docs/init-proposals/` for a person to merge. Generated reports and proposals can be refreshed as described above.
4. Prove the gate. Push a test that fails on purpose and see CI go red. Make it pass and see CI go green. Record both runs as corpus entry `R-0000`.
5. Check later: `python3 scripts/init_project.py TARGET --check`. This inspects core files and workflow text. A `pull_request` mention can be a comment. Only the real red-to-green PR run proves CI execution.

Run `python3 scripts/check_template.py` and `python3 -m unittest discover -s tests` from this root for changes to the template itself.

## Use the workflow

For a council review, the owner sets the question and access rules. The coordinator selects the reviewers. Each reviewer chooses which leads to follow and which authorized sources to inspect. Each checks existing issues and PRs before proposing more work. The coordinator collects cited findings and records unresolved decisions for the owner.

```mermaid
flowchart TD
    accTitle: Who does what in a council review
    accDescr: The owner sets the question and access rules. Each reviewer chooses sources and checks related work. The coordinator records the findings.
    owner[Project owner] -->|Sets scope| coordinator[Coordinator]
    rules[Repository rules] -->|Guide review| coordinator
    coordinator -->|Shares the full question| reviewers[Selected reviewers]
    reviewers -->|Choose and check evidence| sources[Authorized sources]
    reviewers -->|Return cited findings| coordinator
    coordinator -->|Records findings and open decisions| record[Run record]
```

| Need | Where to start |
| --- | --- |
| Start or adopt a project | [Project init skill](.agents/skills/project-init/SKILL.md) |
| Pick a skill for a task | [Workflow routes](.agents/skills/project-workflow/SKILL.md) |
| Get independent findings | [Council skill](.agents/skills/council/SKILL.md), [reviewer roles](.codex/agents/) and [run record](docs/run.md) |
| Set scope, approve a decision or ship a change | [Governance](docs/governance.md) and [project brief](docs/project-brief.md) |
| Turn a recurring failure into a tested improvement | [Learning loop](docs/learning.md) and [evidence ledger](docs/evidence.md) |
| Write tests first and keep a fixed defect from coming back | [Quality rules](docs/quality.md) and [regression corpus](docs/regressions/README.md) |
| Try the method with synthetic data | [Fresh-chat retrieval trial](docs/trial.md) |

## Public template

This repository starts with a clean source snapshot and fresh Git history. It contains reusable rules, skills, roles, scripts, synthetic fixtures and tests. Project-specific receipts, review reports, private tracker links and historical PDFs are excluded.

Use GitHub's **Use this template** button to create your own repository. Python 3.11 or later and Git are required. Fill in the project brief and prove the CI gate before relying on it for delivery. The bundled checks validate the workflow; they do not certify an adopter's product or production system.

Run `python3 -m unittest discover -s tests -p test_public_snapshot.py` to check the publication boundary. See the [regression catalogue](docs/regressions/README.md) and [open findings](docs/findings.md) for preserved checks and limits.

## License

[MIT](LICENSE). Keep the license notice with redistributed template files. The installer includes the full notice at `docs/template-license.txt`. It preserves an existing project's root license. Resolve any notice conflict through the generated proposal before redistributing the copied files.
