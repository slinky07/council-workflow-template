# Learning from a failed check

Use this procedure when a failure recurs or a verified finding will help the next person. The evaluator owns the check. One implementer owns the candidate change. A reviewer decides whether the evidence supports keeping it.

## Problem

Open a task or use the existing issue. Record the observed failure, its effect, the baseline commit and one hypothesis. Name the files the implementer can change. Set the expected result and stop condition before the first attempt. Use synthetic inputs.

## Change

1. Reproduce the failure on the baseline. Save the input, observed output and check command. Use the same input sequence and the same engine or device as the report, for example the browser engine, the simulator or the device. If that engine or device is unavailable, record an open check. Do not substitute a different engine in silence.
2. Choose one change at the point of failure. For a behavior defect, follow the [regression checks](quality.md#regression-checks) in the quality rules. For a missing fact, propose a scoped entry in the [evidence ledger](evidence.md). For an unreliable procedure, change the relevant guide or skill.
3. Run the same check on the candidate. Keep the input, rubric and budget fixed. Record any change to the environment. If the judge itself is wrong, close the comparison and start a new baseline with the corrected judge.
4. Record each attempt, including failures. Use the table below in the task or [run record](run.md). By default, stop after two corrective attempts following the first failed check. Set a different limit in the task before the experiment if needed.
5. Keep the candidate only if it meets the stated criterion and the relevant regression checks pass. Otherwise discard the experimental change, preserve the observation and record the next question.

| Baseline and candidate commits | Hypothesis and allowed change | Fixed check and budget | Observed results and receipts | Keep, discard or blocked |
| --- | --- | --- | --- | --- |
| Fill for each comparison | | | | |

## Regression checks

The regression procedure is a core rule. It applies to every defect fix, with or without a council review. Follow [Regression checks](quality.md#regression-checks) in the quality rules. It requires a check that fails on the baseline and passes on the candidate, in the same engine or device. Add each check to the [regression corpus](regressions/README.md).

## Checks

Use the [fresh-chat trial](trial.md) to check whether another session can retrieve a proposed lesson. Use the [routing trial](trials/skill-routing.md) for a skill description or route. For a performance change, record the metric, direction, threshold and measurement conditions. For a decision that needs judgment, record who assessed it and which evidence they used.

Submit the change and receipts through a review PR. Keep a verified fact in the ledger. Put a recurring procedure in its owning skill. Propose an always-applicable rule in AGENTS.md only when repeated evidence supports it. Follow project approval rules for policy and decision changes. Link the result from the originating task.

During a review of the affected area, check existing lessons for stale sources, broken references and conflicts. Mark a replaced entry as superseded. Link both entries and state what changed. Preserve the original scope and evidence.
