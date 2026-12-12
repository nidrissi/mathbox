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
uv run ruff format --check
uv run pytest
uv build
bash ../scripts/test_scout_wheel.sh
```

CI runs the same checks on Python 3.11 and 3.12. To reformat locally, use
`uv run ruff format`.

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

Prepare a release in a PR. Update `pyproject.toml` and `src/math_scout/__init__.py`
to the new version, then run `uv lock`. Move the Unreleased notes into a
`## [X.Y.Z] — YYYY-MM-DD` section in `CHANGELOG.md` and update its comparison
links. Preview the title and notes with Python 3.11 or later by running
`python3 ../scripts/release_notes.py math-scout math-scout-vX.Y.Z /tmp/notes.md`.

After both products’ CI checks pass and the PR merges, push `math-scout-vX.Y.Z`
at the merged commit. The release tag is protected against updates and deletion.
The workflow reruns both products’ CI matrices on that commit, validates the tag
and changelog, and builds the sdist and its wheel. In a fresh environment outside
the checkout, it installs the wheel with its runtime dependencies and checks
`math-scout --version` before installing pytest and running the full offline suite against the wheel.
It publishes those files to TestPyPI, then PyPI. After PyPI succeeds, it
publishes the GitHub release titled `Math Scout X.Y.Z` with the Scout changelog
notes. GitHub’s Latest badge stays with the stable Mathbox plugin release.

The `math-scout` Trusted Publisher on each index must name GitHub owner
`nidrissi`, repository `mathbox`, and workflow `math-scout-release.yml`.
Use the `testpypi` environment on TestPyPI and `pypi` on PyPI. The matching
GitHub environments accept `math-scout-v*` tags. Verify both publisher
bindings in the project-owner dashboards when changing these settings.
