# AGENTS.md

This file provides guidance to AI agents when working with code in this repository.

## What this project does

`math-scout` is a multi-agent pipeline that reviews mathematical papers written in LaTeX. It splits a `.tex` file into sections, runs five specialized LLM-based reviewers in sequence — three over each section, two over the whole source — and synthesizes a final referee report in markdown. Anthropic and OpenAI models can be used separately or together.

## Running the pipeline

```bash
uv sync
uv run math-scout plan path/to/paper.tex
uv run math-scout review path/to/paper.tex [--output <dir>]
uv run math-scout verify path/to/review/
```

Planning and verification run offline. Remote estimation and review require
credentials for the providers with pending requests. Anthropic uses
`ANTHROPIC_API_KEY` or a profile stored by `ant auth login`. OpenAI uses
`OPENAI_API_KEY`. Never pass a key inline on the command line.

Shared preparation, prompts, artifact validation and contract tests live under
`../skills/referee/`. Change that canonical copy. The build hook includes
these resources in the Python distributions. Check behavior in a copied
skill, an editable installation and a wheel built from the source distribution.

`src/math_scout/workflow.py` plans both generation and remote estimates, then
calls the shared assembler. `payloads.py` renders requests. `runs.py` stores
immutable attempts and publishes the latest successful review.
Use provider-confirmed response metadata for actual model attribution.
`src/math_scout/reviewer.py` handles model settings, response schemas, token
pricing, retries and telemetry. Provider SDK behavior belongs in `providers/`.
Run `uv run ruff check`, `uv run ruff format --check`, `uv run pytest` and
`uv build` here. Keep the tests offline and stub provider generation.

See [README.md](README.md) for output, migration and resume behavior and
[CONTRIBUTING.md](CONTRIBUTING.md) for publisher setup and release tags.

## Dependencies

Scout uses `anthropic`, `markdown-it-py`, `openai`, `pydantic`, and `rich`. Development also uses `httpx2`, `pytest`, and `ruff`. All are declared in `pyproject.toml` and locked in `uv.lock`. Install them with `uv sync`.
