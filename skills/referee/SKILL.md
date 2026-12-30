---
name: referee
description: >-
  Referee a whole mathematical manuscript for correctness, edge cases, notation, exposition and claim calibration. Use for a referee report, whole-paper stress test, section-by-section audit or renewed full review after revision. Exclude focused checks of a claim, proof, local change or author reply, proofreading alone, a standalone citation or computation check, writing responses to referee comments, and developing new proofs.
---

# Mathematical manuscript referee

Assess the manuscript supplied using native reasoning and delegation; do not
install external review runtimes, provider SDKs or credentials.
Default to leaving the manuscript unchanged. A review request authorizes review
artifacts, not rewriting proofs, contacting authors or submitting a report.

The coordinator notes the first observed UTC time and key decisions for
one [timeline file](references/timeline.md) per saved review if permitted.
Keep review inputs and outputs outside `.mathbox-timeline/`. If a source
includes a checkpoint, stop and report the gap in coverage. Lane writers
and the Math Scout CLI do not file timelines.

## Establish scope and prepare

1. Read applicable project instructions and resolve the authoritative manuscript,
   its version, source/project boundary, and requested review scope. Ask before
   choosing between genuinely competing manuscripts or unclear boundaries.
2. Keep whole-paper coverage and synthesis here. A focused check of a changed
   proof, deleted hypothesis or author reply belongs with the available
   `proof-audit` specialist.
3. Read [review-protocol.md](references/review-protocol.md) before reviewing.
   Its severity, confidence, evidence and limited-context rules apply to every
   pass, including synthesis.
4. For LaTeX sources with Python available, use the shared standard-library helper following
   [preparation.md](references/preparation.md). Resolve its installed directory;
   manuscript paths are relative to the project, not this skill. For example:

   ```bash
   python3 <skill-directory>/scripts/prepare_manuscript.py paper.tex --root PROJECT --output RUN
   ```

   Add `--split-level subsection` when sections are too long for one focused
   pass. Use a new review directory in the project's designated review area, or
   `referee/<run>/` at the project root if none is designated. Never write
   review artifacts under `.mathbox/`: that directory belongs to a
   research-state ledger, which pins evidence only from outside it. Creating a
   review directory never initializes a ledger.
5. Read the manifest, preparation limits and full source. Resolve preparation
   errors without reading outside the authorized boundary; ask before widening
   `--root`. Do not claim complete coverage until resolved. If only a PDF, pasted text or a
   host without execution is available, build the same scope/coverage inventory
   manually, use real page/result locators, and disclose extraction limits.
   Keep manual evidence outside the prepared-run format. Never invent
   receipts, source digests or execution settings.

## Survey the full manuscript

Identify central claims, hypotheses, conventions, internal dependencies,
external-source leaves, and computational leaves. Map each main theorem to
its load-bearing proofs and sections. Read abstract/introduction together with
actual theorem statements. Extracted context is an index, not proof evidence;
read referenced definitions and arguments in full.

For a disputed use, locate both the supplied conclusion and the consuming
step, including scoped assumptions, implicit substitutions and exceptions.
For a prepared source with many cross-references, the optional
[candidate reader](references/proof-uses.md) can locate an uncited term
alongside references, annotations and earlier versions. Check each role
against the argument. Keep verdicts out of blind passes.
For a shortened proof, a fresh prefix reading can diagnose exposition.
Check the reconstruction against the full source before deciding validity.
Keep that limited reading separate from the five coverage obligations.

Choose review units by dependency structure: one section or subsection, a
theorem and proof, several tightly coupled sections, or one whole-paper
question. Include substantive front matter and appendices. Inspect skipped
units and review listings even when they are the only evidence under a heading
or before the first section. Include the bibliography in whole-paper passes.

## Cover five dimensions

Read each lane contract when assigning or performing that lane:

| Lane | Scope and contract |
|---|---|
| Correctness | Every substantive unit and load-bearing proof; [correctness.md](references/reviewers/correctness.md) |
| Adversarial | Concrete boundary cases, degeneracies, quantifiers, uniformity and reductions in those units; [adversarial.md](references/reviewers/adversarial.md) |
| Exposition | Proof architecture, motivation and signposting for an expert; [exposition.md](references/reviewers/exposition.md) |
| Notation | Whole manuscript, including definitions, conventions and cross-references; [notation.md](references/reviewers/notation.md) |
| Claims | Whole manuscript, comparing headline promises with delivery and evidenced framing; [claims.md](references/reviewers/claims.md) |

When user/project instructions prescribe models or reasoning, read
[model-assignments.md](references/model-assignments.md); otherwise inherit host
defaults and record null requested fields. Use only exposed native controls;
disclose any fallback.

Follow the host's delegation authorization rules. Skill invocation authorizes
subagents only if those rules permit it; where explicit user delegation is
required, obtain it or use disclosed sequential self-review. Honor existing
authorization without asking again.

Read [output-contract.md](references/output-contract.md) before assigning passes.
For each pass assign a unique `pass_id` and issue prefix, e.g. `corr-s3` and
`corr-s3-F`. A lane reviewer writes only its assigned `passes/<pass_id>.json`.
Give it resolved paths for [review-protocol.md](references/review-protocol.md),
the output contract, its lane file and snapshot units. Paste text only if it
cannot read files. Specify the exact source revision, necessary dependencies,
disjoint scope and resolved `model_assignment` request fields.
Correctness and adversarial passes review the manuscript blind
to prior findings. When the parent conversation or a reused reviewer has seen
findings, start a fresh reviewer without inherited history and supply only the
brief and permitted source materials. Keep prior leads and other returns out
of its inputs. Whole-paper lanes may receive leads for checking.
Children return exact specialist obligations; the coordinator arranges fresh
confirmation. They do not launch specialists unless explicitly assigned.

Group lanes or coupled units only when their resolved settings are compatible
and every lane may see the same evidence. Keep a lane receiving leads separate
from a blind pass even when both use the same model.
Bound concurrency by host capacity and mathematical usefulness; five-dimensional
coverage, rather than agent count, is the invariant. Apply model preferences
through native controls, with fresh context when required. Allow context requests.

Without authorized delegation or an isolated context for a blind pass,
perform separate sequential passes for the affected scope and label them
self-review. If findings were already visible, record `blind: false` in that
pass's coverage entry, name the visible findings in its `notes`, and disclose
the exposure in the report. Preserve raw returns and
disclose failed, partial, unreviewed or reused scopes. Record unfinished work
in `unchecked_scopes` and external obligations in `conditional_dependencies`.
Do not count a launch as completed coverage.
Record requested settings, observed execution settings and fallback reasons
alongside coverage and structured findings using
[output-contract.md](references/output-contract.md). An empty issue list is
valid. Keep low-confidence leads distinct from demonstrated defects.

## Confirm focused obligations with Mathbox

Resolve each specialist using the name exposed by the current host.
Read and follow the selected specialist contract.
Keep this package independently installable: if a specialist is absent, perform
the bounded check directly with available tools, report that fallback, and
leave anything not settled conditional.

- **`proof-audit`:** use for serious mathematical findings that become concrete
  obligations, such as whether Lemma 5.3 implies Proposition 5.7 under the
  actual hypotheses. Supply the exact statements, dependency context and raw
  argument for a fresh derivation. A lane flag alone is not confirmation.
- **`literature-check`:** use when a conclusion depends on what an external
  theorem establishes or on a material prior-art claim. State the bounded
  source question, exact version/generalities needed and existing source
  record. Follow its authorized cache-first workflow. Do not search every
  citation. If the source is unavailable, retain a conditional obligation,
  never a fabricated prior-art verdict.
- **`computation-audit`:** use for load-bearing scripts, tables, enumerations
  or numerical evidence. Compare claimed objects/population with actual
  implementation and bounds. Run only justified authorized commands; bounded
  success and sampled coverage do not prove a universal theorem.
- **`proofread-math`:** use only for a requested mechanical proofreading
  component. Keep it separate from exposition assessment and preserve the
  review-only default unless manuscript edits were requested.
- **`research-state`:** optional when an initialized ledger already exists
  and provenance recording is useful and authorized. Pin actual statements,
  evidence and reports from the review directory; ledger integrity does not
  validate mathematics. Do not initialize it or create a parallel state
  database merely for refereeing.

## Reconcile and report

Before saving a durable record, proof, report or authored JSON, follow
[attribution.md](references/attribution.md). Use the author's exact
execution ID when available. In native Codex, check the current turn with
[codex_model.py](scripts/codex_model.py) before falling back to the session
designation, host persona family or host alone, in that order. Keep the same
qualified value in Markdown and JSON `model_id`. With no reliable identity,
use `unknown` in Markdown and `null` in JSON. In observations and synthesis, reserve
`model_assignment.actual_model` for exact IDs and record partial evidence
in native pass coverage notes.

For prepared runs, follow [assembly.md](references/assembly.md) to assemble
the observations, prior leads and any justified reuse decisions. Inspect
missing cells and unresolved quotations before assigning reconciliation.

```bash
python3 <skill-directory>/scripts/assemble_review.py RUN
```

Follow [final-referee.md](references/final-referee.md) and
[output-contract.md](references/output-contract.md) for dispositions, concerns
and the ordered report. The coordinator normally owns reconciliation and the
report. When delegating final synthesis, explicitly assign its artifacts and
check the returned work before delivery. Recheck raw findings against full
source and specialist evidence. Preserve raw returns and disclose partial
coverage. Reviewer agreement does not prove a finding. Absence of findings
certifies neither whole-paper correctness nor novelty.

For a prepared run, save the checked `synthesis.json` and attributed
`report-draft.md` before finalizing. Use the same reader for a run from
Math Scout.

```bash
python3 <skill-directory>/scripts/assemble_review.py RUN --finalize
python3 <skill-directory>/scripts/review_artifacts.py RUN --require-complete --json
```

Keep partial reviews with explicit gaps. A strict check distinguishes incomplete
coverage from broken evidence. It cannot certify actual reading, independence or
mathematical correctness.

For each major or critical concern, check the exact sentence the author
will read against its evidence, including in the Summary. Separate effect
on the result from repair effort. Keep any unsettled part open. The
artifact reader checks only bindings, not whether the wording fits the evidence.

For a revised manuscript follow [preparation.md](references/preparation.md).
Check context, dependencies, review contract and prior artifacts even when
unit text is unchanged. Reuse through the assembler with a justification.
Treat version 1 observations as historical leads. Rerun whole-paper passes and
final synthesis on any source change. Keep earlier findings intact.
