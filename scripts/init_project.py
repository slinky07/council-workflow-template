"""Install or check the core council workflow in a target repository.

Plan (default) writes nothing. --apply writes files in a trusted local target.
Existing application files are preserved. Generated reports and proposals may
be refreshed. --check inspects core files and static workflow text; actual CI
execution still needs the documented red-to-green proof.

Run from this template checkout with Python 3.11 or later:

    python3 scripts/init_project.py TARGET [--apply] [--answers FILE]
    python3 scripts/init_project.py TARGET --check
"""

from __future__ import annotations

import datetime
import hashlib
import json
import re
import sys
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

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

TEMPLATE_ROOT = Path(__file__).resolve().parents[1]
CHECKOUT_ACTION = "actions/checkout@11bd71901bbe5b1630ceea73d27597364c9af683 # v4.2.2"
WORKFLOW_PATH = ".github/workflows/quality.yml"
REPORT_PATH = "docs/init-report.md"
PROPOSALS_DIR = "docs/init-proposals"
TEMPLATE_NOTICE_SHA256 = "efaae8d2911b33fe89547fa044c71cf42e472cbc19c2ab3c95bb64fa98b6f6b6"

CORE_FILES = (
    "AGENTS.md",
    "docs/template-license.txt",
    "docs/quality.md",
    "docs/release.md",
    "docs/governance.md",
    "docs/project-brief.md",
    "docs/regressions/README.md",
    ".github/pull_request_template.md",
    ".agents/skills/project-workflow/SKILL.md",
    ".agents/skills/project-init/SKILL.md",
    "scripts/init_project.py",
    "scripts/check_results.py",
)

MODULE_FILES = {
    "council": (
        ".agents/skills/council/SKILL.md",
        ".codex/agents/chief_auditor.toml",
        ".codex/agents/cto.toml",
        ".codex/agents/operations.toml",
        ".codex/agents/security.toml",
        ".codex/agents/vp_design.toml",
        ".claude/agents/chief-auditor.md",
        ".claude/agents/cto.md",
        ".claude/agents/operations.md",
        ".claude/agents/security.md",
        ".claude/agents/vp-design.md",
        "scripts/council_agents.py",
        "docs/council-names.md",
        "docs/findings.md",
        "docs/run.md",
    ),
    "learning": (
        "docs/learning.md",
        "docs/evidence.md",
        "docs/trial.md",
        "docs/trials/skill-routing.md",
        "docs/harness/program.md",
        "docs/harness/results.tsv",
        "fixtures/export_api.py",
    ),
}

# The spawn guard hooks are added only when the owner turns the guard on.
GUARD_FILES = (".claude/settings.json", ".codex/hooks.json")
GUARD_QUESTION = "Turn on the council spawn guard: on or off? It blocks a reviewer spawn that does not use the formal name. See docs/council-names.md#spawn-guard."
GUARD_CHOICES = {"on", "off"}

INSTRUCTION_FILES = (
    "AGENTS.md",
    "CLAUDE.md",
    ".claude/CLAUDE.md",
    "GEMINI.md",
    ".cursorrules",
    ".github/copilot-instructions.md",
    "CONTRIBUTING.md",
)

PRECEDENCE_QUESTIONS = {
    "rules": "An existing instruction conflicts with a template rule. Which wins: existing, template or ask?",
    "instruction_file": "Which file holds the canonical agent rules? Other instruction files point to it.",
    "ci": "The repository has CI. Keep it and report gaps, add the quality workflow next to it, or replace it?",
    "pr_template": "The repository has a PR template. Keep, merge or replace it?",
    "legacy_tests": "Existing code lacks tests. Write characterization tests for touched code, or plan a backfill?",
    "failing_tests": "Some existing tests may fail. Fix them first, or quarantine each as an open check with an issue?",
}
PRECEDENCE_CHOICES = {
    "rules": {"existing", "template", "ask"},
    "ci": {"keep", "add", "replace"},
    "pr_template": {"keep", "merge", "replace"},
    "legacy_tests": {"characterization", "backfill"},
    "failing_tests": {"fix-first", "quarantine"},
}
# Agent rule files other than AGENTS.md. When one exists, it may be the canonical file.
OTHER_AGENT_FILES = ("CLAUDE.md", ".claude/CLAUDE.md", "GEMINI.md", ".cursorrules", ".github/copilot-instructions.md")
SKILL_DIRS = (".agents/skills", ".claude/skills", ".codex/skills")

# The owner sets the testing level. Nothing is forced.
QUALITY_QUESTIONS = {
    "tdd": "Testing level for new and changed behavior: strict, standard or advisory? See docs/quality.md#testing-level.",
    "regression": "Regression level for defect fixes: required or recommended?",
}
QUALITY_CHOICES = {
    "tdd": {"strict", "standard", "advisory"},
    "regression": {"required", "recommended"},
}


@dataclass(frozen=True)
class Stack:
    name: str
    markers: tuple[str, ...]
    runner: str
    setup: tuple[str, ...]
    test: str | None
    lint: str | None = None


STACKS = (
    Stack("swift-package", ("Package.swift",), "macos-latest", (), "swift test"),
    Stack("xcode", ("*.xcodeproj", "*.xcworkspace"), "macos-latest", (), None),
    Stack("gradle", ("build.gradle", "build.gradle.kts", "settings.gradle.kts", "gradlew"), "ubuntu-24.04", (), "./gradlew test"),
    Stack("cargo", ("Cargo.toml",), "ubuntu-24.04", (), "cargo test --all-targets", "cargo fmt --check && cargo clippy --all-targets -- -D warnings"),
    Stack("node", ("package.json",), "ubuntu-24.04", ("npm ci",), "npm test"),
    Stack("python", ("pyproject.toml", "setup.py", "requirements.txt"), "ubuntu-24.04", (), "python3 -m pytest"),
)

TEST_PATTERNS = (
    "**/*Tests.swift", "**/*Test.kt", "**/*Test.java", "**/test_*.py", "**/*_test.py",
    "**/*.test.ts", "**/*.test.js", "**/*.spec.ts", "**/*_test.go", "**/tests/*.rs",
)
IGNORED_PARTS = {".git", "node_modules", ".build", "build", "target", ".venv", "Pods", "DerivedData"}


@dataclass
class Survey:
    stacks: list[Stack] = field(default_factory=list)
    instruction_files: list[str] = field(default_factory=list)
    workflows: list[str] = field(default_factory=list)
    workflows_on_pr: list[str] = field(default_factory=list)
    test_files: int = 0
    pr_template: bool = False
    skills: dict[str, list[str]] = field(default_factory=dict)  # skill name -> SKILL.md paths

    @property
    def is_new(self) -> bool:
        return not (self.instruction_files or self.workflows or self.test_files)


@dataclass
class Action:
    kind: str  # create, skip-same, proposal, workflow, workflow-proposal
    path: str
    note: str = ""


def visible_files(root: Path, pattern: str):
    for path in root.glob(pattern):
        if not IGNORED_PARTS.intersection(path.relative_to(root).parts):
            yield path


def survey(target: Path) -> Survey:
    result = Survey()
    for stack in STACKS:
        if any(next(visible_files(target, marker), None) for marker in stack.markers):
            result.stacks.append(stack)
    result.instruction_files = [name for name in INSTRUCTION_FILES if (target / name).is_file()]
    workflow_dir = target / ".github" / "workflows"
    if workflow_dir.is_dir():
        for path in sorted(workflow_dir.glob("*.y*ml")):
            relative = path.relative_to(target).as_posix()
            result.workflows.append(relative)
            if re.search(r"\bpull_request\b", path.read_text(errors="replace")):
                result.workflows_on_pr.append(relative)
    seen: set[Path] = set()
    for pattern in TEST_PATTERNS:
        seen.update(visible_files(target, pattern))
    result.test_files = len(seen)
    result.pr_template = (target / ".github" / "pull_request_template.md").is_file()
    result.skills = skill_names(target)
    return result


def skill_name(path: Path) -> str | None:
    """Return the name in a SKILL.md front matter, or None."""
    lines = path.read_text(errors="replace").splitlines()
    if not lines or lines[0] != "---":
        return None
    for line in lines[1:]:
        if line == "---":
            break
        if line.startswith("name:"):
            return line.removeprefix("name:").strip() or None
    return None


def skill_names(root: Path) -> dict[str, list[str]]:
    names: dict[str, list[str]] = {}
    for directory in SKILL_DIRS:
        for path in sorted((root / directory).glob("*/SKILL.md")):
            name = skill_name(path)
            if name:
                names.setdefault(name, []).append(path.relative_to(root).as_posix())
    return names


def canonical_rule_file(survey_result: Survey, answers: dict) -> str | None:
    """Return another agent rule file the owner keeps as canonical, or None when AGENTS.md is canonical."""
    others = [name for name in survey_result.instruction_files if name in OTHER_AGENT_FILES]
    if "AGENTS.md" in survey_result.instruction_files or not others:
        return None
    choice = answers.get("precedence", {}).get("instruction_file")
    if choice == "AGENTS.md":
        return None
    return choice or others[0]


def load_answers(path: Path | None) -> dict:
    if path is None:
        return {}
    answers = tomllib.loads(path.read_text())
    for key, value in answers.get("precedence", {}).items():
        choices = PRECEDENCE_CHOICES.get(key)
        if choices and value not in choices:
            raise ValueError(f"{path}: precedence.{key} must be one of {sorted(choices)}")
    for key, value in answers.get("quality", {}).items():
        choices = QUALITY_CHOICES.get(key)
        if choices and value not in choices:
            raise ValueError(f"{path}: quality.{key} must be one of {sorted(choices)}")
    guard = answers.get("council", {}).get("guard")
    if guard is not None and guard not in GUARD_CHOICES:
        raise ValueError(f"{path}: council.guard must be one of {sorted(GUARD_CHOICES)}")
    unknown = set(answers.get("modules", [])) - set(MODULE_FILES)
    if unknown:
        raise ValueError(f"{path}: unknown modules {sorted(unknown)}")
    return answers


def selected_modules(answers: dict) -> list[str]:
    return answers.get("modules", sorted(MODULE_FILES))


def guard_on(answers: dict) -> bool:
    return "council" in selected_modules(answers) and answers.get("council", {}).get("guard") == "on"


def selected_files(answers: dict) -> list[str]:
    files = list(CORE_FILES)
    for module in selected_modules(answers):
        files.extend(MODULE_FILES[module])
    if guard_on(answers):
        files.extend(GUARD_FILES)
    return files


def open_questions(survey_result: Survey, answers: dict, is_new: bool) -> list[str]:
    questions = []
    commands = answers.get("commands", {})
    if not commands.get("test"):
        detected = [s.name for s in survey_result.stacks if s.test]
        hint = f" Detected: {', '.join(detected)}." if detected else " No stack detected."
        questions.append(f"commands.test: give the exact test command for CI.{hint}")
    if not commands.get("corpus_fast"):
        questions.append("commands.corpus_fast: give the fast regression corpus command for each PR, or the test command if the corpus runs inside it.")
    if "modules" not in answers:
        questions.append("modules: choose council, learning, both or none.")
    quality = answers.get("quality", {})
    for key, question in QUALITY_QUESTIONS.items():
        if key not in quality:
            questions.append(f"quality.{key}: {question}")
    if "council" in selected_modules(answers) and "guard" not in answers.get("council", {}):
        questions.append(f"council.guard: {GUARD_QUESTION}")
    if not is_new:
        precedence = answers.get("precedence", {})
        applies = {
            "rules": True,
            "instruction_file": bool(survey_result.instruction_files),
            "ci": bool(survey_result.workflows),
            "pr_template": survey_result.pr_template,
            "legacy_tests": True,
            "failing_tests": survey_result.test_files > 0,
        }
        for key, question in PRECEDENCE_QUESTIONS.items():
            if applies[key] and key not in precedence:
                questions.append(f"precedence.{key}: {question}")
    return questions


def plan(target: Path, survey_result: Survey, answers: dict, is_new: bool) -> list[Action]:
    actions = []
    precedence = answers.get("precedence", {})
    canonical = canonical_rule_file(survey_result, answers)
    for relative in selected_files(answers):
        source = TEMPLATE_ROOT / relative
        destination = target / relative
        if relative == "AGENTS.md" and canonical and not destination.exists():
            # Do not add a second rule file next to the owner's canonical one.
            note = f"canonical rules stay in {canonical}; the owner merges the template rules there, or answers instruction_file = \"AGENTS.md\""
            actions.append(Action("proposal", f"{PROPOSALS_DIR}/{relative}", note))
        elif not destination.exists():
            actions.append(Action("create", relative))
        elif destination.read_bytes() == source.read_bytes():
            actions.append(Action("skip-same", relative))
        else:
            actions.append(Action("proposal", f"{PROPOSALS_DIR}/{relative}", f"conflicts with existing {relative}"))
    existing_workflow = target / WORKFLOW_PATH
    if existing_workflow.is_file() and existing_workflow.read_text() == workflow_text(survey_result, answers):
        actions.append(Action("skip-same", WORKFLOW_PATH))
    elif is_new or not survey_result.workflows or precedence.get("ci") in {"add", "replace"}:
        note = "replace the existing CI after review" if precedence.get("ci") == "replace" else ""
        actions.append(Action("workflow", WORKFLOW_PATH, note))
    else:
        actions.append(Action("workflow-proposal", f"{PROPOSALS_DIR}/{WORKFLOW_PATH}", "existing CI kept until the owner answers precedence.ci"))
    return actions


def run_step(name: str, command: str) -> list[str]:
    return [f"      - name: {name}", "        run: |", *(f"          {line}" for line in command.splitlines())]


def failing_step(name: str, message: str) -> list[str]:
    return run_step(name, f"echo '{message}'\nexit 1")


def workflow_text(survey_result: Survey, answers: dict) -> str:
    commands = answers.get("commands", {})
    stack = next((s for s in survey_result.stacks if s.test), survey_result.stacks[0] if survey_result.stacks else None)
    runner = commands.get("runner") or (stack.runner if stack else "ubuntu-24.04")
    lines = [
        "name: Quality",
        "on:",
        "  push:",
        "  pull_request:",
        "  schedule:",
        "    - cron: '17 7 * * *'",
        "permissions:",
        "  contents: read",
        "",
        "jobs:",
        "  required:",
        "    if: github.event_name != 'schedule'",
        f"    runs-on: {runner}",
        "    steps:",
        f"      - uses: {CHECKOUT_ACTION}",
        "        with:",
        "          persist-credentials: false",
    ]
    for setup in (stack.setup if stack else ()):
        lines += run_step("Set up", setup)
    lint = commands.get("lint", stack.lint if stack else None)
    if lint:
        lines += run_step("Lint", lint)
    test = commands.get("test")
    if test:
        lines += run_step("Tests", test)
    else:
        lines += failing_step("Tests", "Set commands.test in the init answers and in docs/project-brief.md.")
    corpus = commands.get("corpus_fast")
    if corpus and corpus != test:
        lines += run_step("Fast regression corpus", corpus)
    elif not corpus:
        lines += failing_step("Fast regression corpus", "Set commands.corpus_fast in the init answers and in docs/project-brief.md.")
    lines += [
        "",
        "  nightly:",
        "    if: github.event_name == 'schedule'",
        f"    runs-on: {commands.get('nightly_runner', runner)}",
        "    steps:",
        f"      - uses: {CHECKOUT_ACTION}",
        "        with:",
        "          persist-credentials: false",
    ]
    nightly = commands.get("nightly")
    if nightly:
        lines += run_step("Device and slow checks", nightly)
    else:
        lines += failing_step("Device and slow checks", "Set commands.nightly, or remove the schedule if the project has no device checks.")
    return "\n".join(lines) + "\n"


def normalize(path: Path) -> str:
    parts: list[str] = []
    for part in path.parts:
        if part == "..":
            if parts:
                parts.pop()
        elif part not in {".", ""}:
            parts.append(part)
    return "/".join(parts)


def unselected_links(selected: list[str]) -> list[str]:
    """List links in the selected template files that point to files the target will not get."""
    chosen = set(selected)
    problems = []
    for relative in selected:
        if not relative.endswith(".md"):
            continue
        text = (TEMPLATE_ROOT / relative).read_text(errors="replace")
        for link in re.findall(r"\]\(([^)#\s]+)(?:#[^)]*)?\)", text):
            if "://" in link or link.startswith("mailto:"):
                continue
            linked = normalize(Path(relative).parent / link)
            if linked in chosen or any(item.startswith(linked.rstrip("/") + "/") for item in chosen):
                continue
            problems.append(f"{relative} -> {link}")
    return problems


def report_text(target: Path, survey_result: Survey, answers: dict, is_new: bool, actions: list[Action], questions: list[str], date: str, dangling: list[str]) -> str:
    stacks = ", ".join(s.name for s in survey_result.stacks) or "none detected"
    lines = [
        "# Init report",
        "",
        f"Date: {date}. Mode: {'new project' if is_new else 'existing project'}. Template: council-workflow.",
        "",
        "## Survey",
        "",
        f"- Stacks: {stacks}",
        f"- Agent instruction files: {', '.join(survey_result.instruction_files) or 'none'}",
        f"- CI workflows: {', '.join(survey_result.workflows) or 'none'}. On pull requests: {', '.join(survey_result.workflows_on_pr) or 'none'}",
        f"- Test files found: {survey_result.test_files}",
        f"- PR template: {'present' if survey_result.pr_template else 'none'}",
        "",
        "## Actions",
        "",
        "| Action | Path | Note |",
        "| --- | --- | --- |",
    ]
    lines += [f"| {a.kind} | `{a.path}` | {a.note} |" for a in actions]
    lines += ["", "## Open owner questions", ""]
    lines += [f"- {q}" for q in questions] or ["- None."]
    precedence = answers.get("precedence", {})
    if precedence:
        lines += ["", "## Owner precedence answers", ""]
        lines += [f"- {key}: {value}" for key, value in sorted(precedence.items())]
    quality = answers.get("quality", {})
    lines += ["", "## Testing level", ""]
    if quality.get("tdd") or quality.get("regression"):
        lines += [
            f"- TDD level: {quality.get('tdd', 'not set')}",
            f"- Regression level: {quality.get('regression', 'not set')}",
            f"- Reason: {quality.get('reason', 'not given')}",
        ]
    else:
        lines += ["- Not set by the owner. Agents use `standard` and `required` until the owner answers."]
    lines += ["- Record the level in `docs/project-brief.md`. The owner can change it through a review PR."]
    if "council" in selected_modules(answers):
        guard = answers.get("council", {}).get("guard")
        lines += ["", "## Council spawn guard", ""]
        if guard == "on":
            lines += ["- On. The hook files run `python3 scripts/council_agents.py guard` before each reviewer spawn."]
            lines += [f"- An existing `{name}` is never overwritten. Merge the hook entry from `{PROPOSALS_DIR}/{name}` by hand." for name in GUARD_FILES if (target / name).exists() and (TEMPLATE_ROOT / name).read_bytes() != (target / name).read_bytes()]
        elif guard == "off":
            lines += ["- Off. The hook files were not added. Reviewer names are a rule in the council skill, but nothing blocks a wrong spawn."]
        else:
            lines += ["- Not set by the owner. The hook files were not added. Answer `council.guard` to turn it on."]
        lines += ["- After a change to a role brief, run `python3 scripts/council_agents.py sync` and `check`."]
    canonical = canonical_rule_file(survey_result, answers)
    if canonical:
        lines += ["", "## Agent rule file", ""]
        lines += [f"- Canonical rules stay in `{canonical}`. AGENTS.md was not created. Merge the template rules from `{PROPOSALS_DIR}/AGENTS.md` into `{canonical}` if the owner agrees."]
    added = {}
    for relative in selected_files(answers):
        if relative.endswith("/SKILL.md"):
            name = skill_name(TEMPLATE_ROOT / relative)
            if name:
                added[name] = relative
    clashes = [
        f"- `{name}`: template `{path}`, also at {', '.join(f'`{p}`' for p in survey_result.skills[name] if p != path)}"
        for name, path in sorted(added.items())
        if any(p != path for p in survey_result.skills.get(name, []))
    ]
    lines += ["", "## Skill names", ""]
    lines += clashes or ["- No same-name skill found in this repository."]
    lines += [f"- This template adds: {', '.join(f'`{n}`' for n in sorted(added)) or 'none'}. Skills from a plugin or a user folder can share these names. Check the client's skill list. Call a skill by path, or rename one with the owner's approval."]
    if dangling:
        lines += ["", "## Links to unselected or missing files", ""]
        lines += [f"- {item}" for item in dangling]
    lines += [
        "",
        "## Next steps",
        "",
        f"1. Merge each file in `{PROPOSALS_DIR}/` by hand under the owner's `rules` answer. Delete the proposal after the merge.",
        "2. Fill `docs/project-brief.md`. Record the adoption, the commands and these answers.",
        "3. Prove the gate: push a test that fails on purpose, see CI go red, make it pass, see CI go green. Record both runs as corpus entry R-0000.",
        "4. Owner: turn on branch protection for the default branch and mark the quality jobs as required checks. Add the secrets CI needs.",
        "5. Run `python3 scripts/init_project.py . --check` until it passes.",
    ]
    return "\n".join(lines) + "\n"


def write(path: Path, text: str | bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(text, bytes):
        path.write_bytes(text)
    else:
        path.write_text(text)


def setup_path_problem(target: Path, relative: Path) -> str | None:
    """Return the reason a managed path is not a standalone local destination."""
    if relative.is_absolute() or ".." in relative.parts:
        return f"Setup path must stay inside the target: {relative}"
    current = target
    for part in relative.parts:
        current = current / part
        if current.is_symlink() or current.resolve() != current:
            return f"Refusing symlink or redirected setup path: {relative}"
    if current.is_file() and current.stat().st_nlink > 1:
        return f"Refusing hard-linked setup file: {relative}"
    return None


def validate_write_paths(target: Path, actions: list[Action]) -> None:
    destinations = [Path(REPORT_PATH), Path("docs/template-license.txt")]
    for action in actions:
        if action.kind not in {"create", "proposal", "workflow", "workflow-proposal"}:
            continue
        destinations.append(Path(action.path))
        if action.kind == "workflow":
            destinations.append(Path(PROPOSALS_DIR) / action.path)
    for relative in destinations:
        problem = setup_path_problem(target, relative)
        if problem:
            raise ValueError(f"{problem}. No setup file was written.")


def apply(target: Path, survey_result: Survey, answers: dict, actions: list[Action], report: str) -> list[str]:
    validate_write_paths(target, actions)
    written = []
    for action in actions:
        destination = target / action.path
        if action.kind == "create":
            write(destination, (TEMPLATE_ROOT / action.path).read_bytes())
        elif action.kind == "proposal":
            source = action.path.removeprefix(f"{PROPOSALS_DIR}/")
            write(destination, (TEMPLATE_ROOT / source).read_bytes())
        elif action.kind in {"workflow", "workflow-proposal"}:
            if action.kind == "workflow" and destination.exists() and destination.read_text() != workflow_text(survey_result, answers):
                proposal = target / PROPOSALS_DIR / action.path
                write(proposal, workflow_text(survey_result, answers))
                written.append(proposal.relative_to(target).as_posix())
                continue
            write(destination, workflow_text(survey_result, answers))
        else:
            continue
        written.append(action.path)
    write(target / REPORT_PATH, report)
    written.append(REPORT_PATH)
    return written


CHECKS = (
    ("core.quality", "docs/quality.md", None, "core quality rules"),
    ("core.release", "docs/release.md", None, "release record"),
    ("core.regressions", "docs/regressions/README.md", None, "regression corpus"),
    ("core.license", "docs/template-license.txt", None, "template license notice"),
    ("pr.weakened-tests", ".github/pull_request_template.md", "Tests removed, skipped or loosened", "PR template asks about weakened tests"),
    ("pr.red-result", ".github/pull_request_template.md", "failing test result before the change", "PR template asks for the red result"),
)
UNFILLED_CORPUS_ROW = "| Regression corpus | Give the corpus location."
UNFILLED_LEVEL_ROW = "| Testing level | The TDD level"


def check(target: Path) -> list[CheckResult]:
    results = []
    for check_id, relative, phrase, label in CHECKS:
        path = target / relative
        if not path.is_file():
            results.append(CheckResult(check_id, "fail", f"Workflow setup is incomplete: missing {relative} ({label})"))
        elif check_id == "core.license" and (problem := setup_path_problem(target, Path(relative))):
            results.append(CheckResult(check_id, "fail", f"The template notice must be a standalone local file: {problem}"))
        elif check_id == "core.license" and hashlib.sha256(path.read_text(encoding="utf-8").encode("utf-8")).hexdigest() != TEMPLATE_NOTICE_SHA256:
            results.append(CheckResult(check_id, "fail", "The template license notice changed. Restore the complete notice before redistributing template files."))
        elif phrase and phrase not in path.read_text(encoding="utf-8"):
            results.append(CheckResult(check_id, "fail", f"Workflow setup is incomplete: {relative}: missing '{phrase}' ({label})"))
        else:
            results.append(CheckResult(check_id, "pass"))
    rule_files = [name for name in ("AGENTS.md", *OTHER_AGENT_FILES) if (target / name).is_file()]
    rule_sources = [(target / name).read_text(encoding="utf-8") for name in rule_files]
    linked = any("docs/quality.md" in text for text in rule_sources)
    results.append(CheckResult("rules.quality-link", "pass" if linked else "fail", "" if linked else f"{rule_files[0] if rule_files else 'AGENTS.md'}: no link to docs/quality.md, so agents can miss required checks."))
    workflow_sources = [
        path.read_text(encoding="utf-8")
        for path in sorted((target / ".github/workflows").glob("*.y*ml"))
    ]
    runs_on_pr = any(re.search(r"\bpull_request\b", text) for text in workflow_sources)
    results.append(CheckResult("ci.pull-request", "pass" if runs_on_pr else "fail", "" if runs_on_pr else "No CI workflow runs on pull_request, so proposed changes have no automatic quality gate."))
    brief = target / "docs/project-brief.md"
    results.append(CheckResult("brief.exists", "pass" if brief.is_file() else "fail", "" if brief.is_file() else "Missing docs/project-brief.md, so project checks and authority are not defined."))
    if not brief.is_file():
        for check_id in ("brief.regression-command", "brief.testing-level"):
            results.append(CheckResult(check_id, "skipped", "The project brief is missing, so its settings could not be checked."))
        return results
    text = brief.read_text(encoding="utf-8")
    for check_id, placeholder, reason in (
        ("brief.regression-command", UNFILLED_CORPUS_ROW, "fill the Regression corpus row with real commands; without them, regression checks cannot be repeated."),
        ("brief.testing-level", UNFILLED_LEVEL_ROW, "record the owner's testing level; otherwise test requirements are unknown."),
    ):
        results.append(CheckResult(check_id, "fail" if placeholder in text else "pass", f"docs/project-brief.md: {reason}" if placeholder in text else ""))
    return results


def main(argv: list[str] | None = None) -> int:
    arguments = list(sys.argv[1:] if argv is None else argv)
    output_format = requested_format(arguments)
    parser = CheckArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("target", type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--apply", action="store_true", help="write files (default: plan only)")
    mode.add_argument("--check", action="store_true", help="verify that the target follows the core rules")
    parser.add_argument("--format", choices=("text", "json"), default="text", help="check output format")
    parser.add_argument("--answers", type=Path, help="owner answers in TOML")
    parser.add_argument("--mode", choices=("new", "existing"), help="override the detected mode")
    parser.add_argument("--date", default=datetime.date.today().isoformat())
    try:
        args = parser.parse_args(arguments)
        if args.format == "json" and not args.check:
            raise ValueError("Use --format json with --check.")
        target = args.target.resolve()
        if not target.is_dir():
            raise ValueError(f"{target}: not a directory, so no project checks ran.")
        if target == TEMPLATE_ROOT:
            raise ValueError("The target is this template. Choose another repository.")
    except (ValueError, OSError) as error:
        report = make_report([], error=str(error))
        print_report(report, output_format)
        return report["exit_code"]
    if args.check:
        try:
            report = make_report(check(target))
        except Exception as error:
            report = make_report([], error=f"The project check could not finish, so no check result is available: {error}")
        print_report(report, args.format)
        return report["exit_code"]

    answers = load_answers(args.answers)
    survey_result = survey(target)
    is_new = {"new": True, "existing": False}.get(args.mode or answers.get("mode"), survey_result.is_new)
    actions = plan(target, survey_result, answers, is_new)
    questions = open_questions(survey_result, answers, is_new)
    dangling = unselected_links(selected_files(answers))
    report = report_text(target, survey_result, answers, is_new, actions, questions, args.date, dangling)

    if args.apply:
        try:
            written = apply(target, survey_result, answers, actions, report)
        except (ValueError, OSError) as error:
            result = make_report([], error=f"Setup could not complete: {error}")
            print_report(result, output_format)
            return result["exit_code"]
        for path in written:
            print(f"wrote {path}")
    else:
        print(report)
        print("Plan only. Nothing was written. Use --apply to write.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
