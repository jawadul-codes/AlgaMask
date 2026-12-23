# AlgaMask Constitution

## Core Principles

### I. Specification before implementation
Every user-visible feature starts as a Spec-Kit specification under `specs/`.
The specification states the user outcome, constraints, and acceptance checks
before code changes. Implementation follows the approved spec, plan, and tasks.
A change that alters scientific meaning, money, ranking, or user-visible claims
must update the specification in the same change.

### II. Unknown stays unknown
Missing nutrition, price, availability, sensory, or manufacturing data remains
unknown. Unknown is never treated as zero, free, available, safe, or proven.
Reports and UI copy must keep that distinction visible.

### III. Exact scientific identity
Ingredient forms, units, sources, and quantities keep their reviewed identity.
Raw orange peel is not dried peel, oil, extract, or juice. Dried dates are not
date paste. A supermarket or market suggestion cannot rewrite a screening result.

### IV. Evidence integrity
Generated explanations stay bound to sealed retrieved records. Citations must
match the stored source text. A failed integrity check blocks the draft. Related
context is not proof of efficacy, safety, or sensory performance.

### V. Verification before claiming done
A feature is complete only after the relevant automated checks and the acceptance
scenarios in its specification have been run and recorded. Independent review
tries to disprove the intended behavior. Passing a narrower check does not
establish scientific validation, manufacturing feasibility, or food safety.

## Scientific and product constraints

AlgaMask is a local experimental screening tool. Computational recipes are not
approved foods, medical advice, or manufacturing instructions. Smart Sourcing
prices, stock, and market distances are simulated and must stay labelled as a
concept preview. Live supermarket APIs, checkout, GPS collection, and payments
are outside the current sourcing preview.

Money in Smart Sourcing uses integer poisha. Ranking prefers complete fully
priced baskets, then coverage and price completeness. Unknown prices do not
enter a cheapest-basket comparison.

## Development workflow

1. Write or update the feature specification.
2. Resolve unclear requirements before planning.
3. Write the technical plan against this constitution.
4. Break the plan into tasks with file paths and tests.
5. Implement only the specified scope.
6. Run the checks named in the plan and record the results.
7. Update the prompt library when a prompt becomes a repeated development step.

The repository-level agent guide is `AGENTS.md`. Scientific and coding rules are
in `docs/SCIENTIFIC_VALIDATION_AND_CODING_GUIDELINES.md`. The Spec-Kit workflow
is in `specs/README.md`.

## Governance

This constitution guides specification, planning, implementation, and review.
If a local instruction conflicts with a scientific constraint, the scientific
constraint wins and the conflict is recorded in the feature plan.

Amendments update this file, the version line, and the amendment date. A feature
that needs an exception records the exception in its plan before implementation.

**Version**: 1.0.0 | **Ratified**: 2026-12-24 | **Last Amended**: 2026-12-24
