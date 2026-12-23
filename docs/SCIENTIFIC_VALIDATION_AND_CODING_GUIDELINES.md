# Scientific validation and coding guidelines

These guidelines apply to AlgaMask code, data, prompts, tests, and user-facing
copy. They support development checks. They do not replace human scientific
review, physical trials, or dataset publication.

## Scientific validation

### What software checks can establish

Automated tests and local runs can establish that the application:

- preserves stored ingredient identifiers and quantities
- keeps citations tied to retrieved records
- leaves missing values unknown
- applies documented screening constraints
- labels simulated sourcing values as simulated

### What software checks cannot establish

A passing test suite does not establish:

- sensory performance of a finished bar
- food safety or allergen absence
- manufacturing feasibility
- live supermarket price or stock
- scientific approval of a dataset row

Those claims need the relevant review, measurement, or publication step.

### Evidence

- Use exact source records. Do not invent a citation, study result, or missing
  nutrient.
- Related context is not proof that an ingredient masks flavour.
- A note that no trial exists is context, not an efficacy result.
- Keep development estimates labelled when records are not approved.

### Ingredient identity

- Use exact dataset ingredient-form IDs.
- Do not substitute a nearby form. Raw orange peel is not dried peel, oil,
  extract, or juice. Dried dates are not date paste.
- Duplicate ingredient IDs in one formulation block sourcing and other
  quantity-based calculations that require a unique form.

### Unknown values

- Unknown nutrition, price, availability, or sensory outcome stays unknown.
- Unknown is not zero, free, available, safe, or proven.
- A nutrient total that depends on a missing record stays unknown.
- An unknown supermarket price does not enter a cheapest-basket comparison.

### Smart Sourcing

- Recipe ingredients and grams come from the screening result.
- Supermarket prices, stock, and market distances are simulated.
- The preview must keep the concept-preview disclosure.
- Ranking prefers complete fully priced baskets, then coverage and price
  completeness. Money is compared only within identical fully priced sets.
- Money uses integer poisha.

## Coding guidelines

### Scope

- Change the smallest set of files that implements the specification.
- Preserve unrelated behavior and teammate work.
- Do not reset, discard, or force-push.

### Structure

- Keep Flutter UI in `apps/flutter`.
- Keep screening, retrieval, and storage logic in `services/algamask`.
- Keep reviewed data under `data/reviewed` unless a task explicitly changes
  reviewed data.
- Keep feature specifications under `specs/`.

### Tests

- Add or update tests for the behavior being changed.
- Prefer fixtures that do not depend on gitignored local review databases.
- Report the exact command, pass/fail counts, and skipped checks.
- A skipped or hung check is not a pass.

### User interface

- Keep scientific limitations visible where the product already shows them.
- Header and navigation actions must reach the destination named on the control.
- Do not present simulated purchasing results as a live order or payment.

### Documentation

- Update the feature specification when behavior changes.
- Update `docs/` when a current product reference would otherwise become wrong.
- Keep `AGENTS.md`, the constitution, and this file aligned when a lasting rule
  changes.

## Review checklist

Before treating a change as ready:

1. The specification acceptance scenarios have been checked.
2. Relevant automated tests have been run.
3. Unknown values and exact ingredient forms are preserved.
4. User-facing claims stay within what the evidence supports.
5. Simulated sourcing values remain labelled as simulated.
6. Remaining scientific review needs are stated explicitly.
