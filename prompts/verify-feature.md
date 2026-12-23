# P03 Verify a feature

Use this prompt for an independent check. The verifier does not implement the
feature unless the user explicitly asks for fixes.

```text
Read the feature specification and the claimed implementation.

Identify the actual commits or uncommitted diff.
Inspect the changed files.
Run the checks named in the plan.
Try to disprove the acceptance scenarios, including empty, error, and boundary
cases.
Check that unknown values stay unknown and that simulated sourcing data stays
labelled as simulated.

Report:
- verdict
- evidence for each acceptance scenario
- failed checks with command output summary
- issues found
- issues that are outside the feature scope
```
