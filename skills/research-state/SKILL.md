---
name: research-state
description: >-
  Read or update a local append-only .mathbox ledger of claims, proof inputs, evidence revisions, reviews, routes and parallel or delayed runs. Use to set up, check, migrate or reconcile this ledger, preview a guarded update, trace file or dependency impact, compare recorded proof paths under a hypothetical withdrawal, detect stale evidence, or give a goal handoff tied to exact reviews. Also use for an explicit request to reconstruct a Mathbox checkpoint timeline, even without a ledger. Do not use merely because a ledger exists, for casual math, to validate a proof or for a prose retrospective from status files.
---

# Executable research state

Follow project authority rules. The ledger checks recorded evidence, artifact
freshness and dependencies. A label such as `proof-recorded` says what was
filed. Establish mathematical truth and apply promotion policy separately.

For an explicit chronology request, use the separate [timeline tool](scripts/timeline.py)
and its [guide](references/timeline-tool.md), even without a ledger.
Skip ledger setup and checks for that request alone. Report any gaps in
the readable history. Keep timeline files out of routine reads, handoffs,
evidence pins and deferred packets.

For new entries, note the first observed UTC time and key decisions.
When filing a durable record or a ledger batch, save one
[timeline file](references/timeline.md) per checkpoint if permitted.
Coordinate with the record writer. Include only applied event IDs and keep
the journal format unchanged.

Read [ledger.md](references/ledger.md) before interpreting labels or recording
events. Resolve [research_state.py](scripts/research_state.py) as `TOOL` in this
installed skill. Keep its [handoff](scripts/research_handoff.py) and
[alternatives](scripts/research_support.py) modules alongside it.
Artifact paths are relative to the project supplied with `--root`.
Put `--json` before the subcommand for complete structured output.

## Read before changing state

For a registered goal start with `handoff --goal CLAIM --check`. Add
`--compact` for the same selection as JSON. Without a goal use `check --summary`
or an unfiltered `handoff --check`. Exit 1 returns usable findings anywhere
in the project, even with zero issues in scope. On exit 2, diagnose the
command or ledger error before interpreting state. Expand relevant omissions
with `--full` or `--json`. Compare complete issue lists before and after a
change that could displace an issue from the sample.

```bash
python3 "$TOOL" --root PROJECT handoff --goal CLAIM --check --compact
python3 "$TOOL" --root PROJECT --json check
python3 "$TOOL" --root PROJECT impact CLAIM
python3 "$TOOL" --root PROJECT pin-impact PATH1 PATH2
```

Follow the [handoff guide](references/handoff.md). Lead with the target and
revision. Identify the strongest changed result and its scope, evidence IDs
and exact reviews, remaining gap and next discriminating check. Say when a
step is unknown. A review of a finite check cannot pass a universal proof.
Separate reconciled progress from unresolved returns and conflicts.
When reporting what a run produced, distinguish explicit links from legacy
path and hash matches. The latter are search hints even for a unique match.

For one v2 goal with several arguments, use
[`alternatives`](references/alternatives.md) to compare conditional support
before and after a hypothetical loss. Keep the failed proof ID visible
beside any surviving alternative. Reopen the linked artifacts to check
the implications. An incomplete enumeration cannot establish a necessary
loss. On older ledgers inspect the recorded inputs manually.

`status`, `check`, `impact`, `pin-impact`, `next`, `alternatives` and `handoff` are read-only and
never initialize state. Register authorized claims before querying them.
Inspect actual proof, source and computation artifacts behind important
labels. Run `impact CLAIM` before revising a load-bearing statement and
`pin-impact PATH...` before editing pinned files. Revising a claim stales
evidence whose snapshot includes its old revision. If a necessary premise
loses its last qualifying support, becomes disputed or has a counterexample,
a consumer's otherwise current proof becomes conditional. Inspect `blocked_by`
and each evidence record's own issues.

## Choose a write path

Initialize `.mathbox/` only for useful, authorized setup or state tracking.
Projects may keep their prose format. Follow [migration.md](references/migration.md)
for adoption or format changes. Read the side-by-side `--json migrate`
comparison before opting in to v2. Never change versions just to record a
result. A session alone needs no event. Record changed contracts, evidence,
reviews and justified route outcomes. Reserve lifecycle events for work
spanning executors, branches, delayed returns or sessions.

When persistence is authorized and the host can inspect the exact head but
cannot execute or write, follow [deferred-packet.md](references/deferred-packet.md).
Match the inspected ledger version and local write policy. Never invent IDs
or hashes. Return the complete packet in the final JSON fence and state
that it is unapplied. Keep staged files and their parent directories clear
of active file pins, including unreleased archived originals.

Write ordinary proposals with `type`, `actor` and `payload`. Preview a single
`record`, dependency-ordered `record-batch` or deferred `ingest`. Keep the
full preview in a fresh temporary file outside the evidence tree. Inspect
the proposed events, base, semantics and hash bindings before authorized
append. Use the same input and pass the saved preview.

```bash
python3 "$TOOL" --root PROJECT --json record-batch PROPOSALS.json --dry-run > "$PREVIEW"
python3 "$TOOL" --root PROJECT record-batch PROPOSALS.json --expect-preview "$PREVIEW"
```

If a guard fails, inspect the new head and bytes. Revalidate changed inputs
before generating a new preview. A fresh preview alone cannot justify reuse.
After interruption match any recorded prefix, artifacts and index tail to the
original work. Retry only the remainder, replacing committed aliases with
their actual IDs. Recheck the intended contract, transitive revisions and
artifact bytes. Pin verified hashes in recovery proposals. Use proposals-only
`ingest` for already applied packet files. Keep artifact writers coordinated
through verification and append. The journal lock does not lock external files.

## Keep the evidence exact

Register dependencies before consumers and claims before evidence. Bind
authoritative wording with `statement_artifact` and locator when useful. The
helper hashes durable artifacts and captures transitive claim revisions.
Never supply generated snapshots. Follow the fields for each evidence kind.

- Source evidence needs exact identifier, version, locator and translation.
- Computation evidence supports its checked assertion and needs bounds and
  non-claims. Only this kind accepts a `manifest`. It links a version-2
  computation record, its hashed input/output closure, matching `claim_id`
  and completed run. Validate it with computation-audit first. Pin older
  manifests only as ordinary artifacts without automatic closure.
- In a v2 ledger give each new proof `requires` with its exact prior evidence
  IDs, or `[]` for a direct proof. For a computation input also supply the
  mathematical `coverage` argument. Keep mandatory claim dependencies
  separate. Inspect `blocked_by_evidence` even when another argument supports
  the goal.
- Verify that a counterexample satisfies every hypothesis and violates the
  exact conclusion before appending. Record the admissibility check in
  `hypothesis_check`. Keep unresolved candidates in a note or route record.

Record reviews separately against exact evidence and a durable report. Genuine
independence requires fresh review of raw evidence. A different actor name alone
is insufficient. Authors cannot independently audit their own evidence.
Inspect active review objects and reports when passing, conditional and failed
reviews coexist. Failed or conditional reviews remain challenges even if their
reports disappear. Resolve them through an explicit justified retraction or
actually revalidated replacement evidence.

Whole-file pins stale on any byte change, including typography. Prefer faithful,
stable claim-scoped artifacts. Register unchanged archived originals with
`artifact-relocation` against the exact historical event, slot, path and hash.
Follow the [schema](references/ledger.md#artifact-relocations) and
[example](references/migration.md#register-archived-originals). Preview
locally. Deferred ingest rejects relocations. This verifies byte identity
and location only. It never revalidates a proof, changes a snapshot, resolves
a review or revives inactive evidence. A changed original or broken active
destination remains an issue. Register a return when the file returns to its
original path. For deliberate path reuse mark only the affected pins
`release_original`. Inspect `relocations` separately from unresolved issues
and count references. Never recreate paths or edit manifests to silence warnings.

Revise a claim by restating its complete contract under the same ID with a
reason. Include any retained `statement_artifact` and locator. Use a separate
ID for a restricted theorem or a formulation whose equivalence still needs
proof. After revalidation record same-kind replacements with
`supersedes: [old IDs]`. Record a different kind separately and retain
challenges to the previous work. Retract only erroneous evidence or review
records. Keep proof details outside the ledger. Never edit or delete numbered
events, refresh hashes to silence warnings or treat a revised claim as proved.

## Use routes to support decisions

Record owning claim, optional `resolves` obligations, mechanism, decisive question
and discriminator, prerequisites, success/failure criteria and rough gain/cost.
Separate alternative routes from jointly required theorem dependencies. `next`
ranks ready recorded routes heuristically. Reassess `outdated_targets` after
revisions before scheduling work. Repeated owner/mechanism pairs require the
documented reopening contract.

Separate attempt outcome from route disposition. Inconclusiveness, resource limits
or priority changes never alone justify closure. Preserve untried or deferred
continuations with next action and resumption condition. Close only with the
exact obstruction or scoped reason no continuation remains. See
[executions.md](references/executions.md) for events and reopening.

When an open route's continuation must outlive this session, use an existing
open program covering the goal, or register one if absent. Record missing
`route-run`, `run-result` and `route-reconcile` events with `decision: continue`,
reusing applicable records. Cited runs and reconciliation share `base_event`
and `base_revision`. The program retains its starting checkpoint. The result
inherits the run's base and has no base fields. In v2 link the evidence
actually produced, including narrower results. A prose record alone cannot
update `next` or `handoff`. Skip lifecycle events for same-session follow-up.

For parallel or delayed work, assign distinct executions with owner, actual
inputs, base and write scope. Reconcile serially in the single writer's ledger,
record conflicts and disposition late results explicitly. Arrival order does
not establish ancestry. Never merge or renumber event streams. Process
completion does not close a route or promote a claim.

## Report and persist

Before saving a durable record, proof, report or authored JSON, follow
[attribution.md](references/attribution.md). Use the author's exact
execution ID when available. In native Codex, check the current turn with
[codex_model.py](scripts/codex_model.py) before falling back to the session
designation, host persona family or host alone, in that order. Keep the same
qualified value in Markdown and JSON `model_id`. With no reliable identity,
use `unknown` in Markdown and `null` in JSON.

Commit events with their artifacts only under project Git authorization.
Respect source-cache retention policy and keep one designated live view.
Report changed claims, stale evidence, active review conditions, conflicts,
dependents and route-only context. A clean check establishes bookkeeping
integrity. For correctness decisions use available `proof-audit`,
`computation-audit` or `literature-check`. If unavailable, perform the bounded
check directly and disclose its limits.
