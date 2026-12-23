# P04 Scientific review

Use this prompt when a change touches evidence, nutrition, ingredient identity,
or user-facing scientific claims.

```text
Review the change against docs/SCIENTIFIC_VALIDATION_AND_CODING_GUIDELINES.md.

Check:
- exact ingredient-form identity
- units and quantities
- source citations and sealed evidence
- unknown values remaining unknown
- no claim of tasting success, safety, or manufacturing feasibility
- simulated sourcing values remaining labelled as simulated

Separate engineering test results from scientific validation.
List any claim that needs a human scientific reviewer.
Do not approve a dataset or recipe from software tests alone.
```
