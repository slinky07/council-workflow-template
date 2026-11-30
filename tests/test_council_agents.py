"""Council names: roster checks and the spawn guard for Codex and Claude Code."""

import io
import json
import re
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import council_agents as ca  # noqa: E402

ROLES = ca.load_roles(ROOT)


def guard(tool_input):
    out = io.StringIO()
    code = ca.guard(io.StringIO(json.dumps({"tool_name": "Agent", "tool_input": tool_input})), out, ROOT)
    return code, json.loads(out.getvalue()) if out.getvalue() else None


class Roster(unittest.TestCase):
    def test_repository_is_in_step(self):
        self.assertEqual(ca.problems(ROOT), [])

    def test_every_role_has_one_unique_title(self):
        self.assertEqual([r.title for r in ROLES], ["Chief Auditor", "CTO", "Operations", "Security", "VP Design"])

    def copy(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        target = Path(tmp.name)
        for relative in (".codex", ".claude", ".agents", "docs"):
            shutil.copytree(ROOT / relative, target / relative)
        return target

    def test_edited_brief_needs_a_sync(self):
        target = self.copy()
        brief = target / ".codex/agents/cto.toml"
        brief.write_text(brief.read_text().replace("Read relevant accepted decisions.", "Read the ADRs."))
        self.assertIn(".claude/agents/cto.md: out of date", " ".join(ca.problems(target)))
        ca.sync(target)
        self.assertEqual(ca.problems(target), [])

    def test_rename_is_checked_everywhere(self):
        target = self.copy()
        old = target / ".codex/agents/vp_design.toml"
        text = old.read_text().replace('"vp_design"', '"head_of_design"').replace("`vp_design`", "`head_of_design`")
        text = text.replace("VP Design", "Head of Design")
        (target / ".codex/agents/head_of_design.toml").write_text(text)
        old.unlink()
        ca.sync(target)
        self.assertFalse((target / ".claude/agents/vp-design.md").exists())
        found = " ".join(ca.problems(target))
        self.assertIn("route `head_of_design` (Head of Design) is missing", found)
        self.assertIn("route `vp_design` has no role brief", found)
        self.assertIn("table row for `head_of_design`", found)
        for relative in (".agents/skills/council/SKILL.md", "docs/council-names.md"):
            path = target / relative
            path.write_text(path.read_text().replace("`vp_design`", "`head_of_design`")
                            .replace("`vp-design`", "`head-of-design`").replace("VP Design", "Head of Design"))
        self.assertEqual(ca.problems(target), [])

    def test_bad_brief_is_rejected(self):
        target = self.copy()
        brief = target / ".codex/agents/cto.toml"
        brief.write_text(brief.read_text().replace('nickname_candidates = ["CTO"]', 'nickname_candidates = ["CTO", "Tech"]'))
        self.assertIn("exactly one formal title", " ".join(ca.problems(target)))


class ClaudeCodeSpawn(unittest.TestCase):
    def test_formal_name_runs(self):
        self.assertEqual(guard({"subagent_type": "vp-design", "description": "VP Design", "prompt": "Review the settings page."}), (0, None))

    def test_task_label_is_blocked(self):
        _, out = guard({"subagent_type": "vp-design", "description": "Settings about page review", "prompt": "x"})
        decision = out["hookSpecificOutput"]
        self.assertEqual(decision["permissionDecision"], "deny")
        self.assertIn("must be `VP Design`", decision["permissionDecisionReason"])
        self.assertIn("subagent_type `vp-design`", decision["permissionDecisionReason"])

    def test_generic_agent_with_brief_needs_the_label(self):
        prompt = "Follow .codex/agents/vp_design.toml and review the screen."
        _, out = guard({"subagent_type": "general-purpose", "description": "UI pass", "prompt": prompt})
        self.assertEqual(out["hookSpecificOutput"]["permissionDecision"], "deny")
        self.assertEqual(guard({"subagent_type": "general-purpose", "description": "VP Design", "prompt": prompt}), (0, None))

    def test_other_named_agent_cannot_play_a_role(self):
        _, out = guard({"subagent_type": "Explore", "description": "VP Design", "prompt": "Use .claude/agents/vp-design.md"})
        self.assertIn("is not the VP Design reviewer", out["hookSpecificOutput"]["permissionDecisionReason"])

    def test_one_role_per_agent(self):
        _, out = guard({"subagent_type": "cto", "description": "CTO", "prompt": "Also act as .codex/agents/security.toml"})
        self.assertIn("One council reviewer per agent", out["hookSpecificOutput"]["permissionDecisionReason"])

    def test_non_council_work_is_untouched(self):
        self.assertEqual(guard({"subagent_type": "Explore", "description": "Find the settings page", "prompt": "Search src/"}), (0, None))


class CodexSpawn(unittest.TestCase):
    def test_formal_name_runs(self):
        self.assertEqual(guard({"agent_type": "vp_design", "task_name": "vp_design", "message": "Review the settings page."}), (0, None))

    def test_task_label_is_blocked(self):
        _, out = guard({"agent_type": "vp_design", "task_name": "settings_about_review", "message": "x"})
        self.assertIn("task_name must be `vp_design`", out["hookSpecificOutput"]["permissionDecisionReason"])

    def test_fallback_without_agent_type_keeps_the_name(self):
        message = "Your brief is .codex/agents/cto.toml. Review the API change."
        self.assertEqual(guard({"task_name": "cto", "message": message}), (0, None))
        _, out = guard({"task_name": "api_review", "message": message})
        self.assertEqual(out["hookSpecificOutput"]["permissionDecision"], "deny")


class FailOpen(unittest.TestCase):
    def test_bad_input_never_blocks(self):
        out = io.StringIO()
        self.assertEqual(ca.guard(io.StringIO("not json"), out, ROOT), 0)
        self.assertEqual(out.getvalue(), "")

    def test_bad_roster_never_blocks(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        out = io.StringIO()
        event = json.dumps({"tool_input": {"subagent_type": "vp-design", "description": "anything"}})
        self.assertEqual(ca.guard(io.StringIO(event), out, Path(tmp.name)), 0)
        self.assertEqual(out.getvalue(), "")


class HookFiles(unittest.TestCase):
    def test_both_hosts_run_the_guard(self):
        claude = json.loads((ROOT / ".claude/settings.json").read_text())["hooks"]["PreToolUse"][0]
        codex = json.loads((ROOT / ".codex/hooks.json").read_text())["hooks"]["PreToolUse"][0]
        self.assertEqual(claude["matcher"], "Agent|Task")
        self.assertEqual(codex["matcher"], "spawn_agent$")
        for entry in (claude, codex):
            self.assertIn("scripts/council_agents.py\" guard", entry["hooks"][0]["command"])

    def test_codex_matcher_catches_every_spawn_tool_name(self):
        # Codex treats a matcher with only letters, digits, "_" and "|" as an exact name,
        # and anything else as a regex. Multi-agent v2 sends the namespaced name
        # "collaborationspawn_agent", so an exact "spawn_agent" never fires.
        codex = json.loads((ROOT / ".codex/hooks.json").read_text())["hooks"]["PreToolUse"][0]
        pattern = codex["matcher"]
        self.assertFalse(re.fullmatch(r"[A-Za-z0-9_|]+", pattern), "matcher must be a regex, not an exact name")
        for name in ("spawn_agent", "collaborationspawn_agent"):
            self.assertTrue(re.search(pattern, name), name)
        for name in ("exec_command", "apply_patch", "spawn_agent_status"):
            self.assertFalse(re.search(pattern, name), name)


if __name__ == "__main__":
    unittest.main()
