# Contributing

Thanks for looking. This is alpha software and the most useful contributions right now are
bug reports — especially papers whose structure breaks the chunker.

## Setup

```bash
git clone https://github.com/nidrissi/mathbox
cd mathbox/math-scout
uv sync
```

## Before opening a PR

```bash
uv run ruff check
uv run ruff format
uv run pytest
```

CI runs the same checks on Python 3.11 and 3.12, except that it verifies formatting with
`ruff format --check` rather than rewriting files.

## Tests

Tests live in `tests/` and cover the pure, API-free parts of the pipeline plus native
provider request translation: chunking, `\input` resolution, resume behavior, prompt
composition, SDK request shapes, and issue handling. They never hit the network and need
no credentials — please keep it that way. Orchestration tests use a provider-neutral
fake; adapter tests use fake native clients and bind calls to installed SDK signatures.

## Changing prompts

Prompt edits in `../skills/referee/references/` are the highest-leverage and least testable
part of this project. There is no automated check that a prompt change is an improvement,
so please run the pipeline on a real paper before and after and say what changed in the
PR — which issues appeared, which disappeared, and whether the new ones are real.

Keep the lanes separate: each reviewer's prompt explicitly tells it what *not* to flag
because another reviewer handles it. Widening one reviewer's scope usually means
duplicate findings rather than better coverage.

## Reporting bugs

Useful reports include the command you ran, what you expected, and what happened. For
chunking or `\input` problems, a minimal `.tex` file that reproduces it is worth more than
anything else — those turn directly into test cases.

Please don't paste unpublished mathematics into a public issue. A reduced fixture with the
real content stripped out is enough.

## Packaging and releases

From `math-scout/`, run `uv build` to create the source distribution and build
its wheel. The build hook bundles the shared skill resources from the checkout.
The installed wheel carries everything needed to read a review offline.

Scout has its own version in `pyproject.toml` and `src/math_scout/__init__.py`.
Tag a Python release `math-scout-vX.Y.Z` and publish the matching GitHub release.
Mathbox uses `vX.Y.Z` for its plugin. The Scout release workflow checks the
Python version against its tag before building.

Before the first monorepo publication, a project owner must register the
GitHub trusted publisher for `math-scout` on both TestPyPI and PyPI. Set the
owner to `nidrissi`, repository to `mathbox`, workflow filename to
`math-scout-release.yml`, and environment to `testpypi` or `pypi`,
respectively. Configure the matching GitHub environments and their approval
rules. Verify the new publisher before retiring the old repository binding.
