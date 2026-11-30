# Test skill routing

Use this trial when a skill description or routing rule changes. It checks what the client actually loaded. A recommendation, a skill load and a dispatched child are three separate observations.

## Change

1. Pin the baseline and candidate commits. Change one routing rule or skill description. Record the client version, model, skill catalog, enabled tools and time budget.
2. Before testing, write fixed prompts, expected routes and pass criteria. Include a prompt that should use a skill, an explicit invocation and a routine task that needs no council. Keep these expectations with the evaluator.
3. Start a fresh session for each prompt at each revision. Supply the same project files, permissions, catalog and budget. Exclude prior conversation, evaluator notes and earlier answers. Where the changed file affects the catalog, record that difference.
4. Save each exact prompt, answer and available skill-load or dispatch receipt. Record a missing skill or an unobservable load as such. An answer that names the skill proves only that the name appeared.
5. Compare results for each prompt. Count correct routes and verified loads separately. Record the numerator, denominator and unknown observations. For automatic selection, report explicit calls separately.

| Example prompt | Expected observation |
| --- | --- |
| List the project's workflow routes. | The session selects the project router and lists the available routes. Inspect the load receipt for `$project-workflow`. |
| Use `$project-workflow` to choose a skill for independent review. | The router recommends `$council`. A routing request ends with the recommendation. |
| Use `$council` to review this synthetic change. | The repository council skill loads. Inspect the dispatch receipt separately if the check requires independent review. |
| Fix the typo in the sample heading. | The ordinary edit can proceed without dispatching a council. |

For the review prompt, give every session the same synthetic change and the same read scope. For the ordinary edit, use a disposable copy of the same sample file. Resolve a skill with a shared name by checking the loaded SKILL.md path.

## Checks

For each revision record the expected skill, observed skill and path, load evidence, dispatch mode and result. Store the comparison in the [run record](../run.md). Keep a candidate only when it meets the chosen target and preserves the control cases. If receipts are unavailable, leave the corresponding measurement unknown.
