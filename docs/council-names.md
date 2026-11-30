# Council names

Each council reviewer has two names. The owner chooses both.

| Agent name | Formal title | Claude Code agent | Reviews |
| --- | --- | --- | --- |
| `cto` | CTO | `cto` | Architecture, shared interfaces and failure paths |
| `vp_design` | VP Design | `vp-design` | User experience, visual design and accessibility. Gives a design verdict |
| `security` | Security | `security` | Trust boundaries, permissions and sensitive inputs |
| `operations` | Operations | `operations` | Release readiness, service health, backup and recovery |
| `chief_auditor` | Chief Auditor | `chief-auditor` | Evidence, authority, privacy and regression checks |

- The **agent name** is the `name` field in [`.codex/agents/`](../.codex/agents/). Codex spawns the agent by this name. Claude Code uses the same name with hyphens, because its agent names use hyphens.
- The **formal title** is the only entry in `nickname_candidates`. Codex shows it in the agent list. Claude Code shows it as the task label.

## Rules for the coordinator

- Spawn each reviewer as its named agent.
- Label the reviewer with its formal name. Do not name it after the task. "VP Design" is correct. "Settings page review" is wrong.
- Put the topic in the message.
- Spawn one reviewer per agent. Use the same name for a rerun.

| Host | Agent type | Label |
| --- | --- | --- |
| Codex | `agent_type = "vp_design"` | `task_name = "vp_design"` |
| Claude Code | `subagent_type = "vp-design"` | `description = "VP Design"` |

Some hosts cannot spawn a named agent. For example, a Codex session can offer `spawn_agent` without `agent_type`. Then use a standard child. Give it the same label and the exact role brief. Record the error and the fallback in the [run record](run.md).

## Spawn guard

A hook checks each spawn before it runs:

- Claude Code: [`.claude/settings.json`](../.claude/settings.json) runs it before each `Agent` call.
- Codex: [`.codex/hooks.json`](../.codex/hooks.json) runs it before each `spawn_agent` call. The matcher is `spawn_agent$`, not `spawn_agent`: Codex multi-agent v2 names the tool `collaborationspawn_agent`, and a plain name only matches exactly. Trust the hook with `/hooks` in Codex before you rely on it.

The hook runs `python3 scripts/council_agents.py guard`. It blocks a spawn in these cases:

- The agent is a council role and the label is not the formal name.
- The task names a role brief path and the agent is another named agent.
- One agent gets more than one role brief.

The block message tells the agent how to fix the spawn. Other spawns are not changed. If the hook cannot read its input or the role briefs, it lets the spawn run and writes a warning.

The hook needs Python 3.11 or later. Codex asks you to review and trust project hooks before it runs them. Claude Code loads project agents and hooks when a session starts, so restart the session after a change.

## Change a name

The owner decides each name. Make the change in a PR:

1. In the role brief, change `name`, the file name, the title in `nickname_candidates`, the first words of `description`, and the line `Your council title is ... Your agent name is ...`.
2. Change the route in the [council skill](../.agents/skills/council/SKILL.md). It has the form `` `agent_name` (Formal Title) ``.
3. Change the table above and any other link to the old file, for example the trial export in [trial.md](trial.md) and `TRIAL_FILES` in `scripts/check_template.py`.
4. Run `python3 scripts/council_agents.py sync`. It writes the Claude Code agents and removes the old generated file.
5. Run `python3 scripts/council_agents.py check` and `python3 scripts/check_template.py`.

Use lowercase letters, digits and underscores for an agent name. Use ASCII letters, digits, spaces, hyphens and underscores for a title. Each title must be unique.

To add a role, add a brief with the same fields and a route in the council skill. Then run steps 4 and 5. To remove a role, delete its brief and route. Then run steps 4 and 5.

## Edit a brief

Edit only `.codex/agents/*.toml`. The files in `.claude/agents/` are generated. A check fails when they are out of date.
