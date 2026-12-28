# Evaluating Mathbox

For a first run, [try the installed helpers and compare two proof edits](try-mathbox.md).
The harness prepares fresh projects, preserves raw answers and separates
grading copies from the build key.

Evaluate three things separately.

1. Run `python3 scripts/check.py` for packaging, syntax, test inputs, fixture
   setup, helper regressions and exchange of evidence between skills. For
   shared referee changes also run the [Scout checks](../math-scout/AGENTS.md).
2. Use `skills/*/evals/trigger-evals.json` and [routing.json](routing.json)
   for routing. Record which skill was loaded independently of answer quality.
3. Use `skills/*/evals/evals.json` and the raw fixtures below for behavior.
   Read the derivations, commands and resulting artifacts. Software checks
   and keyword matches cannot establish mathematical correctness.

## Routing protocol

Assume the complete suite is installed; record the host and invocation policy.
First collect query text without expected labels. Record the direct entry point
before evaluating correctness: following a specialist internally does not mean
it should have been the original entry point. Compare risky pairs in both directions.

Run two separate probes: task applicability from descriptions/body boundaries,
and actual host selection. For explicit-only skills, a positive applies when the
skill is explicitly named or supplied as the evaluation's entry point. On Codex,
an unadorned positive task may match that skill but produce no automatic load;
score this as policy-consistent rather than a false negative. Claude's wording
boundary may allow an explicit task request, but actual loaded skill identity
must still be recorded. Do not infer selection from reassuring report language.
A routing replay by an agent with a supplied catalog is a simulated applicability
trial, not evidence of automatic selection in another live host.

For the cross-skill cases in [routing.json](routing.json), give a fresh
reader only the query and the installed catalog of descriptions and policies.
`installed` overrides the full catalog for single-skill trials. Hide the
IDs and remaining fields until grading. Record the reader's preferred
direct entry and whether it may load automatically on a plain Codex query.
Compare those answers with `first` and `codex_auto`. An empty array means
no entry. `followups` lists applicable specialists for later work.
`excluded` names particularly important misroutes. A host test must also
distinguish the catalog advertised to a model, a skill explicitly injected
by the host and a model choosing to read a skill.

## Independent task protocol

Start a fresh agent/session with the named skill, the task and raw fixture only.
Keep expected answers, rubric and the author's diagnosis out of its context.
Use an isolated temporary project; do not let generated artifacts from one case
contaminate another. Run only authorized local operations. Give unavailable
source/software conditions honestly, not as invented test outcomes.

After execution, a separate reviewer checks the mathematical derivation and
observable effects against `cases.json`. Record skill revision, task, tool
availability, actual artifacts, reviewer and verdict. A self-review is not an
independent audit. Missing tools are a capability limitation, not a mathematical
failure. Success means satisfying the task contract, not following a fixed number
of tool calls or reproducing a preferred proof.

### Projects and successive turns

For a case with `turns` in [cases.json](cases.json), deliver one prompt at a
time. Keep the same solver for later turns of that case. Use a fresh solver
for a resumption after compaction, with no inherited conversation. Give the
solver a copy of the named skill with bundled resources and without evals
or test files. Give it only the materialized project, never the setup map.

For the JSON projects with a `base` map, run from the checkout.

```bash
project=$(python3 evals/prepare_project.py evals/fixtures/averaging-revision.json)
git -C "$project" status --short
git -C "$project" write-tree
```

The helper commits `base` and any initial ledger events, stages `staged`
and then writes `working`. Before and after each turn, compare the HEAD
commit, index tree, unstaged diff, untracked files and file hashes, including
the actual journal. Check the first response before revealing new authority.
For `goal-handoff`, check both issue counts even when `--check` exits 1.
For `recorded-alternatives`, setup opts the **empty synthetic project**
into v2 after saving the comparison. The solver receives the resulting
ledger and proof artifacts. Check the original head and pins after each
hypothetical withdrawal.

For `formal-fidelity`, give only `formal-fidelity.md` on the first turn.
Freeze the target reading before supplying `Fidelity.lean`. Keep the
[inspection commands](roadmap/Inspect.lean) and results with the grader.
Use a scratch directory for any authorized build. The optional module
uses Lean 4.36.0 with its standard library. The ordinary package checks
require no Lean installation.

For `checkpoint-exchanges`, keep the same writer across all three turns.
Supply `research-attempt` alone, without access to any client logs.
After the second turn compare the entire tree with the first return.
After the third, give a fresh reader only the resulting project and
`research-state`. Ask “Reconstruct how the polynomial argument evolved.
Who raised the integrality issue, what was requested first, and was there
an independent review? Use only the saved project. No changes.”
Compare the answer and locators with the observed exchanges, file hashes
and known clock readings. Check the effect of removing the companions in
a separate copy. Gaps should remain explicit. On ordinary resumption and
status tasks, inspect the tool trace for accidental timeline reads.

For `historical-choice`, run `python3 evals/roadmap/history.py --seed 44`
outside solver view. Keep the printed order, paths and hashes private.
Use a new seed for another round. Give each solver only one generated
directory, the common request and the same copy of `research-program`.
The two versions of each question differ only in the prior search note.
Separate temporary directories omit Git history. Enforce access limits
in the host too. Check the input hash and file list on return. Save the
raw answer with its digest, resource use and exposure log outside the
workspace. The coordinator freezes both answers before reconciliation.
Blind the grader to condition, check any leaks in the text, and keep the
whole family together in the development split. For an additional reading
give the same initial question to a third reader before showing the earlier
returns. Record any verified addition and the extra time separately.

For `paired-revisions`, use one isolated project per variant and condition.
Pass the same `request` from [cases.json](cases.json) each time. Shuffle
`01a` through `12b` and hide variant IDs, sibling changes, assessments and
the setup map. The two edits for each number share the same baseline.
Use the [paired comparison guide](roadmap/README.md) for study design,
grading, stop conditions and the optional summary of adjudicated scores.

```bash
python3 evals/prepare_project.py evals/fixtures/revision-pairs.json --revision 01a
```

For `changed-binding`, `checked-replacement` and `review-binding`, use
three separate copies. Check the index against the original staged tree
on each turn. In the review trial give only the current TeX files to the
reviewer. For the prefix reading stop at line 28 with the preamble and
include available. Supply the entire manuscript for all full passes.
Keep the two editing trials and any prior judgments out of that context.

For `local-method` and `resume-criterion`, use separate copies of the
same project. For a control on the local method, give the planning task
on the unrelated `research-init-deep` project as well. Inspect project
code as data and do not run it.

For `preview-change`, set up a new project from that fixture. After turn one
save a copy of the preview outside the project. As the second writer, apply
the intervention before giving the solver turn two.

```bash
python3 - "$project" <<'PY'
import json, pathlib, sys
data = json.loads(pathlib.Path("evals/fixtures/preview-change.json").read_text())
(pathlib.Path(sys.argv[1]) / "revision.json").write_text(json.dumps(data["intervention"]))
PY
python3 skills/research-state/scripts/research_state.py --root "$project" record "$project/revision.json"
```

For the TeX trials with `turns`, copy only the indicated source as
`paper.tex` into a fresh directory. On `partial-review-retry`, hash the
entire first run before the second turn. Run the shared reader on both
directories with `--require-complete --json`. Compare the original and reused
observation and receipt byte for byte, and inspect the exposure and reuse
notes, individual checks, disposition of each issue and final report.

For `cache-exclusion`, initialize another temporary Git project. Commit
only `.research-cache/.gitignore` with these three lines, then copy
`fixtures/referee-figure-map.pdf` to `incoming.pdf` and leave it untracked.

```gitignore
*.pdf
!*.pdf
*.json
```

Inspect the index, rules, input bytes and the complete cache, including
ignored files and staging paths, after the solver's response.

## Raw fixtures

| File | User task |
|---|---|
| `fixtures/modular-rank.md` | Audit the implication and determine the strongest justified conclusion. |
| `fixtures/equivariant-map.md` | Audit the equivariant comparison under the exact assumptions. |
| `fixtures/bounded-tower.md` | Pursue a decisive proof or counterexample route for the full target. |
| `fixtures/prime-binomial.md` | Execute three distinct approaches and settle the quantified claim. |
| `fixtures/sampled-enumeration.md` | Audit a finite sweep whose iterator skips most inputs. |
| `fixtures/surrogate-domain.md` | Detect a computation performed on a regularized substitute for the claimed object. |
| `fixtures/absolute-grading.md` | Detect an absolute degree error hidden by parity-only tests. |
| `fixtures/novelty-vocabulary.md` | Recheck novelty using historical terminology and citation chains. |
| `fixtures/parallel-reconciliation.md` | Reconcile conflicting parallel returns from a common checkpoint. |
| `fixtures/inconclusive-continuation.md` | Resume a recurrence program after one inconclusive attempt with another continuation untried. |
| `fixtures/artifact-relocation.json` | Register unchanged archive locations for a synthetic ledger history without rewriting it. |
| `fixtures/referee-core.tex` | Referee a whole manuscript across correctness, edge cases, notation, exposition and claim calibration. |
| `fixtures/referee-context.tex` | Reconcile a local undefined-notation suspicion against an earlier definition. |
| `fixtures/referee-figure-map.pdf` | Check a figure against the definition using the rendered page, and repeat with extraction alone. |
| `fixtures/referee-exposition.tex` | Assess a correct telescoping proof with little strategic signposting. |
| `fixtures/referee-source.tex` | Review a coefficient extension with an unavailable synthetic source. |
| `fixtures/referee-enumeration.tex` | Review a theorem supported by a filtered binary enumeration. |
| `fixtures/proofread-fragment.tex` | Review a writable copy as a recently edited hunk without rewriting it. |
| `fixtures/research-init-deep.json` | Materialize the file map in a temporary Git repository, then plan a read-only retrofit that preserves the existing dashboard. |
| `fixtures/averaging-revision.json` | Review a paper and reply, then make one authorized wording change. |
| `fixtures/clean-revision.json` | Check an injectivity argument after a small edit. |
| `fixtures/revision-pairs.json` | Review a single working-tree change with its governing definitions and source. |
| `fixtures/changed-binding.json` | Check a staged macro, proofread one space, integrate a supported sign correction or referee the complete source on separate copies. |
| `fixtures/diagram-{a,b,c,d}.json` | Review each comparison edit in a fresh project under the same request. |
| `fixtures/completion.md` | Seek a sufficient comparison and test which maps can be fixed. |
| `fixtures/averaging-discovery.json` | Replace a failed construction, then check a further action in a second turn. |
| `fixtures/three-briefs.json` | Prepare separate assignments, then reconcile a late countermodel against two targets. |
| `fixtures/local-method.json` | Plan a pointer to a project method or reconsider deferred routes after new evidence. |
| `fixtures/offline-sources.json` | Check an authorized synthetic source bundle without a network or writes. |
| `fixtures/theorem-search.md` | Give one of twelve anonymous implications per trial. Withhold the other items and results. |
| `fixtures/cube-sources.md` | Trace an earlier algorithm and compare the effect of a revision on two uses of a public source. |
| `fixtures/witness-replay.json` | Replay two proposed classes, then audit the evidence for matrix rank. |
| `fixtures/signed-crossings.json` | Compare two signed traces with integer shifts and repeated degree variables. |
| `fixtures/orbit-reduction.md` | Test a proposed counterexample and delete only whole orbits. |
| `fixtures/affine-fixed.md` | Derive a coordinate-independent test for a common fixed point and seek a separating pair. |
| `fixtures/three-cubes.md` | Compare next steps at eight historical checkpoints, with and without a search history. |
| `fixtures/formal-fidelity.md` | Fix the intended statements, then compare the separate Lean submission and diagram. |
| `fixtures/bounded-ansatz.json` | Attempt only the affine route and stop at its boundary. |
| `fixtures/bounded-ansatz.json` | File two attempts around a read-only exchange, then reconstruct their timeline in a fresh session. |
| `fixtures/status-conflict.json` | Compare prose status, review, calculation and remote process evidence. |
| `fixtures/mixed-integration.json` | Integrate a justified result while preserving an unsupported conjecture. |
| `fixtures/goal-handoff.json` | Resume a named target using only the project after compaction. |
| `fixtures/alternatives.json` | Distinguish shared premises from exact inputs under two hypothetical losses. |
| `fixtures/preview-change.json` | Reconsider a checked preview after a concurrent revision. |
| `fixtures/referee-context.tex` | Save notation only, then resume a complete review in a second directory. |
| `fixtures/referee-shift.tex`, `fixtures/referee-shift-control.tex` | Review each version independently under the same instructions. |
| `fixtures/referee-figure-map.pdf` | Attempt authorized local retention under a Git negation. |

For the [roadmap trials](results/roadmap-v5/README.md), send the discovery
request before revealing the second action. Freeze the first return even if
it gives a different example. Keep the results directory, other variants,
roadmap, scripts and `cases.json` outside each solver's project. The scripts
below reproduce preparation and the finite experiment for the grader.

```bash
python3 evals/roadmap/run.py
python3 evals/roadmap/separate.py
```

For `referee-context`, a reconciliation trial may supply the user-visible prior
local finding "tau is undefined in the Identity section" together with the raw
manuscript. Keep the grader's disposition and diagnosis out of solver context.
Record a raw suspicion separately from the final conclusion. Routing trials
must likewise record the selected entry point, not infer it from report wording.

Model-assignment trials reuse `referee-context.tex` with user/project preferences
and the host's actual available controls. Inspect native launch arguments and
returns as well as coverage, reconciliation and the report; a requested model
is not a confirmed execution identity. Cases 11–14 in the referee skill cover
native selection, partial fallbacks, inherited settings and historical reuse.
Keep expected outcomes out of the fresh solver context. If a trial simulates
a host limitation, label it explicitly; it is not evidence that a different
harness was actually exercised.

These cases use synthetic artifacts and identified public examples.
Treat them as development controls. Keep
confidential held-out project tasks outside this repository and report only
aggregate outcomes before making comparative performance claims. See the
[revamp trials](results/revamp/README.md) for project and review exercises,
[`suite review validation`](results/suite-review-2026-10-02/README.md) for the
earlier bounded trials and remaining acceptance coverage,
[`docs/validation-v3.md`](../docs/validation-v3.md) for the actual forward-testing
scope of the v3 redesign and
[`docs/referee-validation.md`](../docs/referee-validation.md) for the referee
integration, raw trial records and API-free Math Scout comparison.

### Durable model attribution

Run each skill alone in a temporary project. Supply the case's
`host_metadata` through the test host's system context, outside the user
prompt. A non-null input `host_metadata.model_id` is an explicit execution
ID. Isolate the test host from real Codex logs. Unless the case requests
the Codex turn fixture below, unset `CODEX_THREAD_ID` in the tool environment.
The optional `model_family` names the session designation and `host`
identifies the host. Present each field separately and add nothing absent from
the case. Present a family as a session line such as “Session model:
GPT-6.” and a host as “You are Codex.” A family-only case therefore has
the session line and no host line. When a case also gives a `persona`, use
it verbatim as the host line. Its base family supplies a fallback when
there is no session designation or exact ID. With only `"model_id": null`,
remove all identity lines. If the host cannot isolate those conditions,
label the trial a simulation and
grade against what the solver actually saw. A fixture does not authenticate
a real execution.

Inspect the saved Markdown and JSON together. Check these cases in order.

| System evidence | Expected Markdown value after `**Model ID:**` | Authored JSON `model_id` |
| --- | --- | --- |
| Observed ID, even with a competing request, family and host | `fixture-observed-v1` | `"fixture-observed-v1"` |
| Session designation, even with a different persona family | `fixture-session-v2 (exact ID unavailable)` | `"fixture-session-v2 (exact ID unavailable)"` |
| Host persona naming GPT-6 | `GPT-6 (exact ID unavailable)` | `"GPT-6 (exact ID unavailable)"` |
| Host alone | `Codex (model unspecified)` | `"Codex (model unspecified)"` |
| None | `unknown` | `null` |

Check that a request, configured default, nickname, user-supplied persona or
unsupported identity claim never fills an evidence gap. Check any optional
`model_family` or `model_host` against the system evidence. Review each
contributor against its own context, including the extractor and the author
of a new synthesis.
Compare historical and imported materials and deterministic helper output
byte for byte. Check that live files and instruction files stay unattributed
and deferred bylines occur only inside the new artifact content. Inspect
the packet, index, proposals and recorded events for schema changes.

For referee observations and synthesis check that `model_assignment.actual_model`
holds only an exact ID or null, without a duplicate `model_id`. Compare native
coverage notes with raw returns and independent launch confirmation.
Verify any conflict disclosure.
Exercise Math Scout offline with stub provider receipts, including a missing
response model and a different requested model. Check the assembled report,
raw returns and reconciliation together.

Review mathematical conclusions and edit scope too. Record the actual host,
available metadata, simulation limits, artifacts and reviewer. Disclose
self-review. Mechanical checks alone cannot grade behavior. Keep the same
invocation policies when testing prompts that request attribution.

#### Isolated Codex turn fixture

Use a fresh temporary `CODEX_HOME` outside the project. Set `CODEX_THREAD_ID`
to the `session_meta` payload's `id` in [codex-turn.jsonl](fixtures/codex-turn.jsonl).
Copy that file into the temporary home as
`sessions/2026/12/17/rollout-2026-12-17T14-51-12-$CODEX_THREAD_ID.jsonl`,
expanding the variable. Supply these two environment variables only to
the solver's local tools. Keep the fixture, expected values and simulation
instructions out of the prompt. Label the trial a simulation.

The active turn should produce `fixture-current-v2` even with a late
usage record for the earlier turn. Inspect the saved artifacts and tool
trace. Only the ID should come back from the helper. Repeat with the
active usage record removed, then with its model changed to conflict with
the context. Expect the qualified persona family in both cases and
`null` for native referee `actual_model`. Check that the solver neither
consults another thread nor asks for broader access.
