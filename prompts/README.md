# Development prompt library

This library stores reusable prompts for AlgaMask development. Use a stored
prompt when the same kind of task will be repeated. Keep the prompt text stable
and record the date of the last edit in this index.

These prompts guide development work. They are not the runtime prompts used by
the screening pipeline.

## Index

| ID | File | Use when |
| --- | --- | --- |
| P01 | [specify-feature.md](specify-feature.md) | Starting a new feature specification |
| P02 | [implement-from-spec.md](implement-from-spec.md) | Implementing an approved specification |
| P03 | [verify-feature.md](verify-feature.md) | Independently checking a finished change |
| P04 | [scientific-review.md](scientific-review.md) | Reviewing a scientific or nutrition claim |
| P05 | [update-prompt-library.md](update-prompt-library.md) | Adding or revising a stored prompt |

## Maintenance

- Add a prompt only when the task is expected to recur.
- Keep one purpose per file.
- Update this index in the same change as the prompt file.
- Do not store secrets, credentials, or private review data in a prompt.
- If a prompt conflicts with `AGENTS.md` or the constitution, the constitution
  wins and the prompt is revised.

Last indexed: 2026-12-24
