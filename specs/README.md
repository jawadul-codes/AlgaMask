# Specification-driven feature development

AlgaMask uses GitHub Spec-Kit for feature work. The specification is the source
of truth for what to build. Code follows the specification, plan, and tasks.

## Layout

```text
.specify/memory/constitution.md    Project principles
.specify/templates/                Spec, plan, tasks, and checklist templates
.specify/commands/                 Spec-Kit command texts
.specify/scripts/python/           Feature setup scripts
specs/<feature>/spec.md            What to build and why
specs/<feature>/plan.md            Technical design
specs/<feature>/tasks.md           Ordered implementation tasks
```

## Workflow

1. Confirm the change against `.specify/memory/constitution.md`.
2. Create the feature directory:

   ```text
   python .specify/scripts/python/create_new_feature.py --json "<feature description>"
   ```

3. Edit the `spec.md` that `create_new_feature.py` already wrote from the
   resolved spec template. Describe user outcomes, constraints, and acceptance
   scenarios. Leave technology choices for the plan. Check a spec-only feature
   with `python .specify/scripts/python/check_prerequisites.py --require-spec`.
4. Clarify any `[NEEDS CLARIFICATION]` item before planning.
5. Create `plan.md` with `python .specify/scripts/python/setup_plan.py`, then
   fill in the files, tests, and constitution checks.
6. Create `tasks.md` with `python .specify/scripts/python/setup_tasks.py`, then
   fill in the ordered implementation tasks.
7. Implement only the tasks in scope.
8. Run the named checks and record the results in the feature directory or the
   task report.

## Rules

- A specification describes behavior and acceptance checks, not a wish list.
- Scientific constraints from the constitution apply to every feature.
- Existing product docs in `docs/` remain the detailed references for current
  behavior. A new feature spec links to those docs instead of copying them.
- Do not mark a feature complete from implementation alone. The acceptance
  scenarios must be checked.
- Feature numbers start at 1. An explicit `--number` fails when that prefix is
  already used, unless `--allow-existing-branch` reuses the matching directory.
- A description or `--short-name` that becomes empty after cleaning is rejected.
  Windows reserved names such as `CON` are rejected. Letters, digits, and
  combining marks are kept, so a Bangla name stays readable.
- Re-running `specify init --force` can restore the upstream Spec-Kit scripts
  and remove these local guards. Re-apply the guards after a forced re-init.

## Current status

Spec-Kit is initialized. No feature directory has been opened yet. The next
feature starts at step 2.
