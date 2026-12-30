# Math Scout

[![CI](https://github.com/nidrissi/mathbox/actions/workflows/math-scout-ci.yml/badge.svg)](https://github.com/nidrissi/mathbox/actions/workflows/math-scout-ci.yml)

Math Scout runs five specialised reviewers over a LaTeX manuscript and
synthesises their findings into a Markdown report. Use it for a first reading.
It can miss errors and object to correct mathematics. Check each consequential
finding against the source, even when every review pass finished.

> **Upgrading from 0.7.0.** This guide describes the next release in this
> checkout. In 0.7.0, `--dry-run` sends text to providers for token counting.
> In this checkout it means offline `plan`, even with `--yes`. Update scripts
> that need remote counts to use `estimate --remote --yes`.

## Start locally

Use Python 3.11 or newer. From a checkout, install the locked dependencies
with [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/nidrissi/mathbox
cd mathbox/math-scout
uv sync --locked
uv run math-scout plan path/to/paper.tex
```

The plan lists source files, skipped units, recipients, the evidence each
model can receive, and which work can be reused. It reads the manuscript and
any existing review locally. It needs no credentials and writes no review files.

After release, `uvx math-scout plan paper.tex` uses the standalone package.
The wheel includes the shared Mathbox referee prompts and artifact helpers.
Run `math-scout --help` to see which commands your installation supports.

## Usage

Use `uv run math-scout` in the checkout or `math-scout` in an activated
environment.

| Command | What it does | Provider access |
|---|---|---|
| `math-scout plan paper.tex` | Preview the exact scope, invalidations, dependencies and reuse decisions | None |
| `math-scout estimate paper.tex --remote` | Count known inputs and projected downstream inputs | Token-count requests after confirmation |
| `math-scout review paper.tex` | Run pending passes and reconcile the findings | Counts and paid generation after confirmation |
| `math-scout verify review/` | Check stored evidence, coverage and report integrity | None |

A bare `math-scout paper.tex` runs `review`. Both `math-scout paper.tex --dry-run`
and `math-scout review paper.tex --dry-run` run `plan`. For unattended remote
work use `--yes` after inspecting the recipients. A verified, complete match
returns the existing report without opening a client, requesting credentials,
counting tokens or regenerating the synthesis.

```bash
math-scout plan paper.tex --json
math-scout estimate paper.tex --remote --split subsection
math-scout review paper.tex --split subsection
math-scout verify review/ --json
math-scout review paper.tex --split subsection --refresh-synthesis
```

Use the same model, split, lead and output options for all steps. Changing
one can select a different revision. The source defaults to the directory
containing the main file. Scout expands literal `\input{...}` and
`\include{...}` paths relative to that directory, then to the including file.
Missing, cyclic, dynamic and out-of-bound inputs stop preparation locally.
Keep the main file, includes, `--prior-leads` and review output outside
`.mathbox-timeline/`. Scout rejects paths into that archive, including
symbolic links, before remote token counting or review.

| Option | Meaning |
|---|---|
| `--output DIR` | Store or look up reviews here, defaulting to `review/` beside the main file |
| `--prior-leads FILE` | Supply a UTF-8 lead verbatim to synthesis only |
| `--refresh-synthesis` | Plan a new report even if a matching complete one exists |
| `--json` | Emit structured output for `plan` or `verify` |
| `--remote` | Required for `estimate` |
| `-y`, `--yes` | Confirm a remote operation, required without a terminal |
| `--preset NAME` | Select `opus-sonnet`, `sol-luna` or `astra-sol-luna` |
| `--strong-model PROVIDER:MODEL` | Set the model for correctness, adversarial and claim reviews |
| `--fast-model PROVIDER:MODEL` | Set the model for exposition and notation |
| `--final-model PROVIDER:MODEL` | Set the final synthesis model |
| `--max-tokens N` | Limit thinking and response tokens per attempt, default 32000, maximum 64000 |
| `--effort LEVEL` | `low`, `medium`, `high`, `xhigh` or `max`, default `high` |
| `--split LEVEL` | Split at `section` by default, or at `subsection` |
| `--version` | Print the installed version |

`plan --json` includes the source inventory, skipped units, removed pass IDs,
call counts, recipients and one row per planned call, including synthesis.
A **definite** call needs new work. A **conditional** whole-paper call depends
on the findings returned by pending local passes. **Reused** work needs no
provider access. The `projection` flag indicates that a request's contents can
still change, even if the call itself is definite.
Each call's `direct_source_paths` lists the files in its direct reading scope.
With `context_may_include_all_sources`, treat **every** file in `sources` as
a potential contributor to shared context, even for a single-unit request.

Exit code 0 means success or a declined confirmation. Exit code 1 means an
interrupted or incomplete review, including historical evidence that lacks
sealed coverage. Exit code 2 means invalid input, damaged records or a
configuration failure such as missing credentials or confirmation.

## Privacy

**Both estimate and review can send manuscript text to providers.** Review
the plan before sending unpublished or restricted work. In a mixed run, each
provider with a whole-paper or synthesis call can receive the entire source,
including comments. Local reviewers receive their unit plus extracted context
from across the manuscript. A skipped section can still appear in the full
source. Estimating a conditional request sends its projection even if the
eventual review can reuse that pass.

Manuscript content, source maps, prior findings and prior leads travel in user
messages. Privileged messages contain the review instructions. Synthesis
also receives coverage records, including model assignments, reasoning
settings, request and receipt digests and any failure categories. These can
cross providers. Scout keeps raw returns, request IDs and provider diagnostics
in the local review directory. Keep that directory private.

## Credentials

Only remote work needs credentials. After confirmation Scout preflights the
required models, checking a conditional model only if its pass becomes
necessary. For Anthropic, use the `ANTHROPIC_API_KEY` environment variable or
a profile created by [the Anthropic CLI](https://platform.claude.com/docs/en/api/sdks/cli)
with `ant auth login`. For OpenAI, use `OPENAI_API_KEY`. Keep credentials out
of command arguments and shell history.

## Reviewers

| Agent | Tier | Reasons | Reads | Checks |
|---|---|---|---|---|
| `FormalVerifier` | strong | yes | one unit | Missing hypotheses, proof gaps, invalid inferences and computations |
| `AdversarialSkeptic` | strong | yes | one unit | Edge cases, brittle arguments and counterexamples |
| `ExpositionReferee` | fast | no | one unit | Readability, motivation and proof strategy |
| `NotationAuditor` | fast | yes | whole paper | Symbol consistency, conventions and references |
| `ClaimAuditor` | strong | yes | whole paper | Promises in the title and abstract against what is proved |

Each unit review starts independently with its source, locators, preamble,
title, abstracts and statement index. Whole-paper reviews receive all section
findings. The final referee receives the full paper, source map, findings,
coverage and any prior lead, and must disposition every finding and lead.
Compact JSON preserves all context fields. The API reviewers cannot consult
external sources or run specialist tools.

### Splitting at subsections

Use `--split subsection` to give local reviewers less text per request when a
long section risks truncation. This increases the call count and reduces the
surrounding argument visible to each reviewer. Sections without subsections
stay intact. A section's lead-in forms a separate unit when substantive,
including literal listings. Heading-only lead-ins are recorded as skipped.
Whole-paper reviews and synthesis always retain the full source.

### Choosing providers, models and effort

| Preset | Strong | Fast | Final |
|---|---|---|---|
| `opus-sonnet` (default) | `anthropic:claude-opus-5-5` | `anthropic:claude-sonnet-5-5` | Strong |
| `sol-luna` | `openai:gpt-6.1-sol` | `openai:gpt-6-luna` | Strong |
| `astra-sol-luna` | `openai:gpt-6.1-sol` | `openai:gpt-6-luna` | `openai:gpt-6-astra` |

Explicit model options override the corresponding preset and require
`provider:model`. Final synthesis follows the resolved strong model unless
overridden or dedicated by the Astra preset. A preset and its equivalent
explicit options select the same review.

```bash
math-scout plan paper.tex --preset astra-sol-luna
math-scout plan paper.tex --preset sol-luna --fast-model anthropic:claude-sonnet-5-5
math-scout plan paper.tex --fast-model openai:gpt-6-luna --effort xhigh
```

Provider-specific capability checks happen locally. The fast model must
support exposition with reasoning disabled as well as a reasoning pass for
notation. The default Sonnet fast model permits this combination up to
`high` effort. Known incompatible combinations are rejected before any API
request. Refer to the [OpenAI](https://developers.openai.com/api/docs/models)
and [Claude](https://platform.claude.com/docs/en/models/overview) catalogs
for provider details.

## Cost

A fresh review of $n$ substantive units schedules $3n+3$ generations before
retries. The remote estimate counts each proposed input, grouping measured
payloads separately from projections. Pending scopes and assignments are
included in synthesis projections. New findings, missing coverage or reuse
can change the eventual cost in either direction. Scout recounts the actual
whole-paper and synthesis inputs before generating those responses.

Compare the displayed scenarios for uncached input, cache reads and writes,
long-context rates, output at the requested limit and eligible truncation
retries. The scenarios exclude transient transport retries. A missing rate
makes the total unknown, with a priced subtotal when possible. The usage
summary compares local recounts with provider-reported input and standard
rates for confirmed model IDs. Missing usage remains unknown. Reported
costs are estimates and can differ from invoices.

The output limit covers reasoning and the final text together. A truncated
return can consume the whole allowance. Scout retries it once at a lower,
supported effort only when the request would actually change. A second
truncation or the absence of a supported retry leaves a gap for the next run.

## Resuming

Repeat the same command after interruption, partial coverage or a failed
synthesis. Every generation attempt gets a separate directory under
`review/revisions/`. Scout checks provider returns, snapshots and scope
before copying a reusable observation with its receipts. It retries unfinished
passes. A nonempty `unchecked_scopes` list makes a pass partial even when
the reviewer labels it complete. Conditional external dependencies stay
visible separately.

A changed manuscript invalidates whole-paper reviews and synthesis. A local
pass can carry over if its unit identity is unambiguous and its source
locators, context, request, settings and review contract still match. When
source files change, this also requires self-contained checks with no
conditional dependencies. On an unchanged manuscript, pending section
reviews can still leave the whole-paper inputs unchanged. In that case the
whole-paper passes are reused. Changing only the lead or final model
requires a new synthesis.

Use `--refresh-synthesis` to request another report. The last verified
complete report remains accessible if the refresh fails or is interrupted.
A partial report explicitly marks incomplete coverage. Scout publishes
`review/latest.json` atomically only after validating a complete report.
When `review` returns a cached revision, it updates the pointer to that
report, even after a manuscript revert or damage to a newer attempt.
`plan` and `estimate` leave the pointer unchanged. New attempts always
skip occupied revision numbers, including those missing `scout.json`.
If a new revision finishes just before an interruption prevents publication,
repeat `review` to restore the pointer offline. A previously published report
for the same settings and inputs stays selected after an interrupted refresh.

## Review files and migration

`math-scout verify review/` follows the latest successful publication. If
there is none, inspect the latest attempt or a prepared native review.
Use the printed attempt path to inspect a particular revision, including
an interrupted refresh. Keep `--output` pointed at the parent review
directory for new work. Each revision is independently readable by the
shared referee helper.

```bash
math-scout verify review/ --json
python -m math_scout.referee_core.review_artifacts path/to/attempt --require-complete
```

To inspect possible uses of one statement offline, take the attempt path
from `verify` and substitute the actual label and a distinctive literal.

```bash
python -m math_scout.referee_core.proof_uses path/to/attempt --label compare --term a_0
```

Add `--previous path/to/earlier-attempt` to compare versions. The reader
prints JSON, or a static page with `--html`. Save output only when authorized,
outside the review directories. It can contain confidential source and
assessments, including text in collapsed sections. Check every proposed
link in the source. These matches leave the receipts and coverage unchanged.

| File or directory within an attempt | Evidence |
|---|---|
| `manifest.json`, `full-source.tex`, `sections/`, `context.json` | Immutable source snapshot, locators and extracted context |
| `passes/` and `receipts/` | Original observations and byte-bound coverage records |
| `attempts/` | Raw available provider returns, including malformed or truncated responses |
| `response_metadata.jsonl` | Per-attempt execution settings, usage, elapsed time and error categories |
| `findings.json` | Coverage by lane and unit, issues, skipped units and reuse decisions |
| `prior-leads.md` | Supplied prior lead, when present |
| `report.md` and `reconciliation.json` | Report, attribution, evidence links and per-finding dispositions |

Verification checks internal consistency and recorded coverage. It cannot
establish independence, actual reading or mathematical correctness.
Historical version 1 records remain readable as leads but cannot establish
the new coverage guarantee. The first new review preserves the original
flat directory and earlier revisions. For pre-0.7 output containing
`state.json`, `chunks/` or `final_report.md`, Scout prints a command with
your original options and a fresh output path.

The Python helper `run_dry_run` with an explicitly supplied provider remains
a remote estimation API. Only the CLI `--dry-run` spelling changed to offline
planning.

## Known limitations

Choose a review directory on a filesystem that supports hard links. The
shared assembler uses a link within the directory to publish each record
without overwriting another file.

Macro-generated structure, external graphics, bibliography files and external
theorems can require manual checking. The native Mathbox referee skill can
also review PDFs or pasted text and request specialist checks from its host.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Please use synthetic examples when
[reporting problems](https://github.com/nidrissi/mathbox/issues).

## License

MIT — see [LICENSE](LICENSE).
