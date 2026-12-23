# AlgaMask agent guide

This file is the repository-level instruction set for coding agents working in
AlgaMask. Read it before changing code, data, prompts, or documentation.

## Project

AlgaMask is a local Flutter and FastAPI application for experimental algae-bar
formulation screening. It provides source-grounded explanations, exact-form
nutrition estimates, constraint checks, matched controls, reports, saved history,
and a Smart Sourcing concept preview.

Computational results are screening experiments. They are not approved recipes,
medical advice, sensory proof, or manufacturing instructions.

## Required reading

1. `.specify/memory/constitution.md`
2. `docs/SCIENTIFIC_VALIDATION_AND_CODING_GUIDELINES.md`
3. `specs/README.md`
4. The feature specification under `specs/` when the task implements a feature
5. `prompts/README.md` when the task uses a stored development prompt

## Specification-driven work

New features and behavior changes follow GitHub Spec-Kit:

1. Constitution
2. Specification (`specs/<feature>/spec.md`)
3. Plan (`plan.md`)
4. Tasks (`tasks.md`)
5. Implementation
6. Verification against the specification

Do not start a feature from an informal prompt alone when the change affects
user-visible behavior, scientific meaning, money, ranking, or stored data.

Spec-Kit command texts live in `.specify/commands/`. Templates live in
`.specify/templates/`. Create a feature directory with:

```text
python .specify/scripts/python/create_new_feature.py --json "<feature description>"
```

That command creates `specs/<feature>/spec.md`. Edit that file; do not start a
second spec from the template. Feature numbers start at 1. Empty names, Windows
reserved names, and a repeated explicit `--number` are rejected.

## Scientific rules

- Keep unknown values unknown. Do not replace them with zero.
- Keep exact ingredient-form identity.
- Keep citations tied to sealed source records.
- Label simulated supermarket prices, stock, and distances as a concept preview.
- Do not claim tasting success, food safety, or manufacturing feasibility from a
  screening run.
- Do not change reviewed scientific tables unless the task explicitly asks for a
  reviewed-data change.

## Coding rules

- Match the existing module boundaries in `apps/flutter` and `services/algamask`.
- Keep Smart Sourcing money in integer poisha.
- Add or update tests for the behavior being changed.
- Run the checks named in the feature plan. If no plan exists, run the smallest
  relevant Flutter and Python checks and report the exact command and result.
- Preserve unrelated teammate work. Do not reset, discard, or force-push.

## Git

Follow the current user's branch, commit, and push instructions. If the user
says they will commit manually, leave the work uncommitted.

## Out of scope for this lifecycle setup

This repository does not currently adopt reusable Claude Skills or a Cursor
Rules / PRD workflow as lifecycle features. Do not add those unless a later
task explicitly requests them.
