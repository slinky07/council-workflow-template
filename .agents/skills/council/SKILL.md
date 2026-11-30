---
name: council
description: Use when a decision crosses project boundaries, a change needs independent review, or a fresh chat must retrieve a cited fact.
---

The coordinator reads [AGENTS.md](../../../AGENTS.md). For a review, record the
owner's question, source revision, access and privacy rules, acceptance
checks, budget, and stop rule in the [run record](../../../docs/run.md).

1. Select a [role brief](../../../.codex/agents/). Use `cto` (CTO) for
   architecture or interfaces, `vp_design` (VP Design) for user experience,
   visual design or accessibility, `security` (Security) for trust and access,
   `operations` (Operations) for release and recovery, and `chief_auditor`
   (Chief Auditor) for evidence and authority. Send every change to a screen
   to VP Design. A narrow question needs one reviewer. Start at most two
   reviewers at once.
2. Verify effective permissions before dispatch. Keep reviews read-only.
   Enforce required access and privacy limits in the environment, including
   network and connector access. Stop if a required boundary cannot be verified.
   Confirm that the dispatch mode works before you send the full question.
   If a dispatch attempt fails, record the error and use the project's known
   fallback. Do not repeat a mode that failed in the same run.
3. Give each reviewer the full question. The coordinator must not narrow the
   authorized view, prescribe search paths or steer conclusions. Each reviewer
   chooses evidence, follows leads across roles and may challenge the premise.
   Spawn each reviewer as its named agent, with its formal title as the label.
   Do not name a reviewer after the task. Put the topic in the message.
   - Codex: `agent_type` is the role name and `task_name` is the role name,
     for example `vp_design`. Codex shows the title from the brief.
   - Claude Code: `subagent_type` is the role name with hyphens, for example
     `vp-design`. `description` is the title, for example `VP Design`.
   - One reviewer per agent. Use the same name for a rerun.
   If the host cannot spawn the named agent, use a standard child with the
   same label and the exact role brief. Record the error and the fallback.
   The [names guide](../../../docs/council-names.md) explains the spawn guard
   and how the owner changes a name. Record the actual mode, label and child
   ID. If no child ran, record `parent-only` and leave independent review open
   when the project requires it.
4. When proposing or reviewing an issue or PR, each reviewer searches the
   current tracker. Include open and draft work, merged PRs and closed items.
   Look for the behavior under other names. Follow links from likely matches.
   Check the PR diff or current source for coverage. Record each related item,
   its state, what it covers and what remains. Recommend using an existing item
   when it covers the work. If none match, record the search.
   If direct access is restricted, the reviewer can search a dated export or
   give an authorized reader specific queries. Return the permitted results
   to the reviewer. Record the date and coverage. If the search is incomplete,
   leave claims of new or completed work unverified.
5. Keep each original first report in the run record before synthesis. Flag
   a review that the coordinator steered and rerun it with a fresh reviewer.
   Check a material disagreement once against the cited source. Preserve
   unresolved findings for the decision owner.
6. Return one report. Put the result on the first line: Approve, Approve
   with fixes, Do not approve, or Open. For a question, put the answer
   there. Then give findings, pinned sources, unknowns, a **Not tested**
   section, a **Known accepted risks** section and the smallest next check.
   Known accepted risks lists each accepted finding touched, its accepted
   severity and scope, current state and current evidence. Include findings
   that reopened. Write "None touched" when none apply. Follow the findings
   log's acceptance scope. Only the owner sets `accepted`. An agent may record
   that decision but never proposes or renews it. Not tested lists what no reviewer
   checked, and why. Record which skills were read and which checks ran.
   For each defect found, name the existing check that could detect it. If
   no check could, record the gap as a missing regression check.
   If no child reviewer ran, start the report with `parent-only: not
   independent evidence`.
7. Record each finding that needs action in the [findings
   log](../../../docs/findings.md). Search the log first. Update an existing
   row instead of adding a duplicate.

For a fresh-chat evidence trial, the evaluator follows the [trial
protocol](../../../docs/trial.md). The learner receives only the exported
files and fixed question. A parent-only answer can test retrieval. Report
dispatch and skill loading separately.

One implementer owns changes. The project tester or implementer runs
execution checks with the approved tools. A reviewer can assess the results.
Keep review, merge, release, and live data access within the owner's authority.

## When to call each reviewer

| Change or question | Call | Skip when |
| --- | --- | --- |
| Architecture, shared interface, data model or failure path | `cto` | The change stays inside one module and its tests |
| Any screen, user flow, copy or accessibility | `vp_design` | No person sees or uses the result |
| Permissions, secrets, sign-in, untrusted input or private data | `security` | No trust boundary or sensitive data is affected |
| Release, deploy, migration, backup or recovery | `operations` | Nothing ships or runs differently |
| A claim of evidence or authority, or a defect fix | `chief_auditor` | No durable evidence or defect fix is involved |

A narrow question gets one reviewer. A change that matches several rows
gets at most two reviewers at once. Run the next row in a second round
when the first round needs it. Record each skipped row with its reason in
the run record.
