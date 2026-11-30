"""One result contract for the project and template checks."""

import argparse
import json
from dataclasses import asdict, dataclass


class CheckArgumentParser(argparse.ArgumentParser):
    def error(self, message):
        raise ValueError(message)


@dataclass(frozen=True)
class CheckResult:
    id: str
    state: str
    reason: str = ""
    required: bool = True
    approval: dict[str, str] | None = None


def make_report(results: list[CheckResult], *, error: str | None = None) -> dict:
    if error is not None:
        return {"checks": [], "exit_code": 64, "error": error}
    checks = []
    seen = set()
    for result in results:
        if not result.id or result.id in seen:
            raise ValueError(f"Check IDs must be nonempty and unique: {result.id!r}")
        seen.add(result.id)
        if result.state not in {"pass", "warn", "inconclusive", "skipped", "fail"}:
            raise ValueError(f"{result.id}: unknown check state {result.state!r}")
        if result.state != "pass" and not result.reason.strip():
            raise ValueError(f"{result.id}: a non-pass result needs a reason")
        check = asdict(result)
        approval = result.approval or {}
        if result.state == "skipped" and not all(approval.get(key, "").strip() for key in ("owner", "date", "reason")):
            check["state"] = "warn"
            check["reason"] += " No complete owner approval records the owner, date and reason for this skip."
        checks.append(check)
    if any(check["state"] == "fail" for check in checks):
        code = 2
    elif not checks or all(check["state"] == "skipped" for check in checks):
        code = 1
    elif any(check["state"] in {"warn", "inconclusive"} or (check["state"] == "skipped" and check["required"]) for check in checks):
        code = 1
    else:
        code = 0
    return {"checks": checks, "exit_code": code, "error": None}


def print_report(report: dict, output_format: str) -> None:
    if output_format == "json":
        print(json.dumps(report, indent=2))
        return
    if report["error"] is not None:
        print(f"COULD NOT RUN: {report['error']}")
        return
    for check in report["checks"]:
        detail = f": {check['reason']}" if check["reason"] else ""
        print(f"{check['state'].upper()} {check['id']}{detail}")
    print(f"{len(report['checks'])} check(s). Exit {report['exit_code']}.")


def requested_format(arguments: list[str]) -> str:
    """Keep argument errors machine-readable when JSON was requested."""
    for index, argument in enumerate(arguments):
        option, separator, value = argument.partition("=")
        if not option.startswith("--f") or not "--format".startswith(option):
            continue
        if not separator:
            value = arguments[index + 1] if index + 1 < len(arguments) else ""
        if value == "json":
            return "json"
    return "text"
