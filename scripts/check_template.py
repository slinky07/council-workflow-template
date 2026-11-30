"""Check the bundled skills, role definitions, core quality files and committed trial read scope."""

import io
import json
from pathlib import Path
import subprocess
import sys
import tarfile

try:
    from check_results import CheckArgumentParser, CheckResult, make_report, print_report, requested_format
except Exception as error:
    # The shared helper can be absent or broken during adoption.
    reason = f"Check support could not be loaded, so no checks ran: {error}"
    json_output = any(
        argument.startswith("--f") and "--format".startswith(argument.partition("=")[0])
        and (argument.partition("=")[2] == "json" or ("=" not in argument and sys.argv[index + 1:index + 2] == ["json"]))
        for index, argument in enumerate(sys.argv)
    )
    print(json.dumps({"checks": [], "exit_code": 64, "error": reason}) if json_output else f"COULD NOT RUN: {reason}")
    raise SystemExit(64)


ROOT = Path(__file__).resolve().parents[1]
TRIAL_FILES = {
    "AGENTS.md",
    "docs/evidence.md",
    ".codex/agents/chief_auditor.toml",
}


def check_skills():
    for name in ("council", "project-workflow", "project-init"):
        path = ROOT / ".agents" / "skills" / name / "SKILL.md"
        if not path.is_file():
            raise ValueError(f"{path}: required skill file is missing")
        lines = path.read_text(encoding="utf-8").splitlines()
        if not lines or lines[0] != "---" or "---" not in lines[1:]:
            raise ValueError(f"{path}: missing skill header")
        header = lines[1 : lines.index("---", 1)]
        if f"name: {name}" not in header or not any(
            line.removeprefix("description: ").strip()
            for line in header if line.startswith("description: ")
        ):
            raise ValueError(f"{path}: expected skill name and description")


def check_roles():
    """Role briefs, generated Claude Code agents, council routes and the names guide match."""
    sys.path.insert(0, str(ROOT / "scripts"))
    from council_agents import load_roles, problems

    # Preserve decoding errors before the roster helper converts ValueError to findings.
    try:
        load_roles(ROOT)
    except UnicodeError:
        raise
    except ValueError as error:
        raise ValueError(f"council roster: {error}") from error
    found = problems(ROOT)
    if found:
        raise ValueError("council roster: " + "; ".join(found))


REQUIRED_TEXT = {
    "AGENTS.md": ("## Quality rules", "docs/quality.md"),
    ".github/pull_request_template.md": (
        "## Problem", "## Change", "## Checks", "CI run", "regression check",
        "failing test result before the change", "Tests removed, skipped or loosened",
    ),
    "docs/quality.md": ("## Test-driven development", "## Regression checks", "## When checks run", "## Keep tests honest", "## Check results"),
    "docs/release.md": ("| Revision |", "| Regression corpus |", "| Open checks |", "| Tests removed or loosened |"),
    "docs/learning.md": ("## Regression checks", "quality.md#regression-checks", "regressions/README.md"),
    "docs/regressions/README.md": ("## Rules", "## Entry fields", "## Entries"),
    "docs/findings.md": ("## Rules", "## Acceptance scope", "## Worked example", "## Known accepted risks", "| Scope |", "## Entry fields", "## Entries"),
    "docs/run.md": ("## Known accepted risks",),
    ".agents/skills/council/SKILL.md": ("**Known accepted risks**",),
    "docs/council-names.md": ("## Rules for the coordinator", "## Spawn guard", "## Change a name"),
    "docs/project-brief.md": ("| Source of truth |", "| Regression corpus |", "| Human review |"),
}


def check_required_text():
    for relative, phrases in REQUIRED_TEXT.items():
        path = ROOT / relative
        if not path.is_file():
            raise ValueError(f"{relative}: missing file")
        text = path.read_text(encoding="utf-8")
        for phrase in phrases:
            if phrase not in text:
                raise ValueError(f"{relative}: missing '{phrase}'")


# Every tracked file in these folders reaches a project through init, unless it is template-only.
INIT_SCOPE = (".agents", ".claude", ".codex", "docs", "scripts", "fixtures")
TEMPLATE_ONLY = {"scripts/check_template.py"}


def check_init_sources():
    """Every file that init_project.py copies must exist in the template."""
    import importlib.util
    source = ROOT / "scripts" / "init_project.py"
    if not source.is_file():
        raise ValueError("scripts/init_project.py: required installer is missing")
    spec = importlib.util.spec_from_file_location("init_project", ROOT / "scripts" / "init_project.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    listed = list(module.CORE_FILES) + list(module.GUARD_FILES)
    for files in module.MODULE_FILES.values():
        listed.extend(files)
    missing = [relative for relative in listed if not (ROOT / relative).is_file()]
    if missing:
        raise ValueError(f"init_project.py lists missing template files: {missing}")
    tracked = [
        path.relative_to(ROOT).as_posix()
        for folder in INIT_SCOPE
        for path in (ROOT / folder).rglob("*")
        if path.is_file() and "__pycache__" not in path.parts
    ]
    unlisted = sorted(set(tracked) - set(listed) - TEMPLATE_ONLY)
    if unlisted:
        raise ValueError(f"init_project.py does not copy these template files. List them, or add them to TEMPLATE_ONLY: {unlisted}")


def check_trial_export():
    tracked = subprocess.check_output(["git", "ls-tree", "-r", "--name-only", "HEAD", "--", *sorted(TRIAL_FILES)], cwd=ROOT, text=True)
    missing = TRIAL_FILES - set(tracked.splitlines())
    if missing:
        raise ValueError(f"Required learner files are missing from HEAD: {sorted(missing)}")
    command = ["git", "archive", "--format=tar", "HEAD", *sorted(TRIAL_FILES)]
    archive = subprocess.check_output(command, cwd=ROOT)
    with tarfile.open(fileobj=io.BytesIO(archive)) as snapshot:
        members = [member for member in snapshot if not member.isdir()]
    if {member.name for member in members} != TRIAL_FILES:
        raise ValueError("The trial export must contain exactly the three learner files")
    if not all(member.isfile() for member in members):
        raise ValueError("The trial export must contain regular files")


def main(argv: list[str] | None = None) -> int:
    arguments = list(sys.argv[1:] if argv is None else argv)
    output_format = requested_format(arguments)
    parser = CheckArgumentParser(description=__doc__)
    parser.add_argument("--format", choices=("text", "json"), default="text")
    try:
        args = parser.parse_args(arguments)
        results = []
        for check_id, run_check in (
            ("template.skills", check_skills),
            ("template.roles", check_roles),
            ("template.required-text", check_required_text),
            ("template.init-sources", check_init_sources),
            ("template.trial-export", check_trial_export),
        ):
            try:
                run_check()
            except UnicodeError:
                raise
            except ValueError as error:
                results.append(CheckResult(check_id, "fail", f"The template needs repair before it can be used: {error}"))
            else:
                results.append(CheckResult(check_id, "pass"))
        report = make_report(results)
        output_format = args.format
    except Exception as error:
        report = make_report([], error=f"The template check could not run to completion: {error}")
    print_report(report, output_format)
    return report["exit_code"]


if __name__ == "__main__":
    sys.exit(main())
