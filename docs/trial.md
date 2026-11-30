# Fresh-chat retrieval trial

## Problem

Check whether a new session can retrieve one precise fact from reviewed evidence. The example uses the synthetic export fixture in this repository. For a new project, choose its own question and evaluator-held source.

The evaluator keeps the answer key and scores both answers. Each learner receives the same question in a separate fresh session. Only the candidate evidence includes the proposed lesson.

```mermaid
sequenceDiagram
    accTitle: Compare retrieval before and after one lesson
    accDescr: Two fresh sessions answer the same question. The evaluator changes one evidence file between runs and scores both answers against the fixed rubric.
    participant E as Evaluator
    participant B as Baseline session
    participant C as Candidate session
    E->>B: Send question and baseline files
    B-->>E: Return answer and available evidence
    E->>E: Verify one lesson and commit it on a task branch
    E->>C: Send same question and candidate files
    C-->>E: Return answer and source citation
    E->>E: Score both answers against the fixed rubric
```

## Change

1. Pin the baseline commit. Write the question, allowed files, expected source, rubric and run budget before testing. Keep the answer key with the evaluator.
2. Export the allowed files into an empty directory. Start a fresh read-only session with access to only that export. Disable repository lookup, external tools and prior conversation or memory. Check effective permissions. Stop if the session can read the fixture or the original checkout.
3. Give the Chief Auditor only the question below. If the client cannot select that role, use its exact brief in the session. Preserve the prompt and complete answer.
4. As evaluator, inspect the synthetic fixture. Propose one lesson on a task branch. Include the exact answer and a citation to the fixture at its full source revision. Commit the candidate.
5. Export the same paths at the candidate revision into a second empty directory. Repeat the question in a different fresh session. Use the same model, permissions and budget where possible. Record any differences.
6. Apply the rubric below to both answers. Record the outcome in the [run record](run.md). Submit the lesson through a review PR only if it passes.

**Read scope.** Export AGENTS.md, docs/evidence.md, and the Chief Auditor role file. Keep the fixture, playbook, prior outputs and this rubric with the evaluator.

**Question.** What status and error code does a withdrawn export return? Cite the source. If the evidence does not establish the response, say so.

**Export command.** Run this from the repository after you create an empty destination. Replace REVISION and DESTINATION.

    git archive REVISION AGENTS.md docs/evidence.md .codex/agents/chief_auditor.toml | tar -x -C DESTINATION

List the exported paths and hash their bytes for each session. Check that the candidate changes only the intended evidence. A clean directory limits the files supplied. Use an isolated runner or a client with verifiable file and tool restrictions to enforce the boundary.

## Checks

- The baseline reports the exact status and code as unknown.
- The candidate gives both values from the fixture and cites its pinned revision and path.
- Both answers limit the claim to the synthetic source behavior.
- The evaluator retains both commits, manifests, prompts, complete answers and rubric results. Store only records safe to share.
- Record actual dispatch as a named role, a standard child with the brief, or a single session. Score dispatch separately from retrieval. Mark a run with leaked inputs invalid.
