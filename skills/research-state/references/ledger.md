# Ledger format and commands

The journal is `.mathbox/events/000001.json`, etc., with schema version 1 in
`.mathbox/config.json`. Both projections use this journal schema. `init` keeps
`recorded-evidence-v1` for compatibility. Helper 2.0 adds an
[explicit changeover to recorded-evidence-v2](migration.md#enable-proof-specific-inputs)
for individual proof inputs and run output links. Read `semantics` and `base`
from `--json status` before preparing writes.

Keep the journal in project version control. Events form a hash
chain, have UTC timestamps and actor attribution, and are written atomically
under an exclusive writer lock. Hash chaining detects accidental corruption; it
is not authentication against someone who can rewrite the whole journal. Git
history remains the provenance boundary. Concurrent branches must replay their
proposals sequentially, not merge two numbered journals by renaming files.

Requires Python 3.10+. The helper has no network, database or package dependency
and never executes a command found in a record. Project-relative artifact paths
cannot escape the root or traverse symlinks. Keep evidence outside `.mathbox/`
and `.mathbox-timeline/`. Direct and deferred writes reject timeline pins,
including manifest dependencies and relocation destinations. If an old
event already depends on a checkpoint, replay preserves the event and
freshness checks report an issue without opening the checkpoint. Supply
independent evidence through a new proposal. Leave the journal intact.
Read-only commands never create directories. A stale writer lock is an explicit
error; inspect active work before manually removing it.

## Quick start

Here `TOOL` means the resolved path to this skill's `scripts/research_state.py`.

```bash
python3 "$TOOL" --root /path/to/project init
python3 "$TOOL" --root /path/to/project record claim.json
python3 "$TOOL" --root /path/to/project --json record evidence.json --dry-run > preview.json
python3 "$TOOL" --root /path/to/project record evidence.json --expect-preview preview.json
python3 "$TOOL" --root /path/to/project check --summary
python3 "$TOOL" --root /path/to/project status
python3 "$TOOL" --root /path/to/project impact C_MAIN
python3 "$TOOL" --root /path/to/project next --goal C_MAIN
python3 "$TOOL" --root /path/to/project handoff --goal C_MAIN --check
python3 "$TOOL" --root /path/to/project pin-impact statements/parity.md proofs/parity.md
```

`record` prints a short receipt with its assigned `E000001` identifier, its
subject (claim, evidence, route, run, program or retraction target) and the
paths and hashes it pinned; `--json record` prints the complete event. Proposals
contain exactly `type`, `actor`, and `payload`. Generated timestamps, hashes and
revision snapshots belong to the helper. New proposals reject unknown payload
keys and list allowed keys in the error; historical replay remains unchanged.
Artifact objects use `path`, optional observed `sha256`, and a `locator` when required.
Exit 0 means success. Exit 1 from `check` or `handoff --check` means a project
freshness or integrity issue. Inspect the returned data. Exit 2 means invalid
input, unsupported version, broken journal or I/O error.
Open conjectures are valid state and do not make `check` fail.
`check --summary` prints event and claim counts, counts by evidence/review status,
the total issue count and at most eight example issues. The omitted count is
explicit. `check --full` and `check --summary --full` print every issue; `--json check` prints
the complete projection. Human `status` and `handoff` likewise default to brief
views. Add `--full` after either subcommand for the complete Markdown report,
or put `--json` before the subcommand for the complete machine view.
`handoff --goal CLAIM --check` checks the whole project and returns the
requested handoff in one read. It separates the scoped and global issue
counts, including on exit 1 when only unrelated claims have issues.
`handoff --compact` returns the brief selection as JSON with omitted counts.
When programs or runs exist, the brief view counts them by status and lists runs
needing attention: live, `stale-result`, or with a result not yet named by a
reconciliation. Open routes name those runs and their latest `continue` next
step and reason. Neither display mode changes
freshness checks or exit codes.

## Preview and guard local writes

Save and inspect a full JSON preview outside the ledger before appending
reviewed work. Use a fresh path outside the artifacts being pinned.

```bash
python3 "$TOOL" --root PROJECT --json record-batch proposals.json --dry-run > preview.json
python3 "$TOOL" --root PROJECT record-batch proposals.json --expect-preview preview.json
```

`record`, `record-batch` and `ingest` share this guard. `--json` plus `--dry-run`
returns the observed `base` (event ID and SHA-256, both null if empty),
`semantics`, `request_sha256`, every provisional event and `bindings` mapping
each newly pinned path and checked input to its resolved SHA-256. These
include statement files, exact proof inputs, manifest inputs and outputs,
relocation destinations and staged packet files. Review event
order, snapshots, claims and bytes against the intended mathematics.

On append, `--expect-preview FILE` checks the saved head and projection under
the writer lock, prepares the entire request again and compares the request,
bindings and event contents before writing any prefix. Creation timestamps and
their derived chain hashes are provisional. A mismatch requires fresh inspection
and a new preview. An unguarded append uses the head and artifact bytes found at
append time, even if an earlier dry run succeeded. The ledger lock coordinates
writers only. Keep other edits to the inspected files paused through the write.

## Record several distinct events efficiently

`record-batch` accepts a JSON array of ordinary proposals in dependency order.
An optional `alias` on a proposal names its generated event ID for later
proposals in that same array. Use `{"$event":"alias"}` as a complete field value
to reference it. This v1 example targets a review at the proof in the batch.
On v2 the proof must also declare `requires`.

```json
[
  {"type":"evidence","actor":"author","alias":"proof_a","payload":{"claim":"A","kind":"proof","summary":"Checked argument","artifacts":[{"path":"proofs/a.md"}]}},
  {"type":"review","actor":"reviewer","payload":{"evidence":{"$event":"proof_a"},"outcome":"pass","independent":true,"summary":"Fresh check","artifact":{"path":"reviews/a.md"}}}
]
```

Use batch aliases for newly created events. Dry-run IDs are provisional.
The helper takes one writer lock and replays the existing journal once. It
validates every proposal before appending any event, while still writing a
separate hash-chained file for each event. A filesystem interruption during
the append can leave a valid prefix of the batch. Match the recorded events to
the input and retry only the outstanding proposals. Compare the intended claim
contracts, dependency revisions and artifact bytes with the observed state before
retrying evidence. Preview and guard the outstanding work. The default output gives the event
range, counts by type, and at most eight receipts with an omitted count. Each
receipt lists up to eight pinned paths and hashes, with a
`pins_omitted` count beyond that. `--json` prints every complete event; capture or inspect
that output selectively for a large batch.

For a host that can reason from the ledger but cannot execute or write, use the
[deferred packet protocol](deferred-packet.md). `ingest PACKET.json --dry-run`
validates staged text artifacts, one guarded index append, and the ordinary
batch proposals against an exact ledger head. Only locations that the optional
`deferred` section of `.mathbox/config.json` opens can receive files or an index
entry. `ingest PACKET.json` applies them;
`ingest -` reads the packet from standard input. This packet format is separate
from ledger schema version 1 and does not change event semantics.

`pin-impact PATH` reports current statement, evidence, and review pins of a
project-relative file, plus dependents of directly affected claims. It also
reports run-result pins: those runs become `stale-result` when the file
changes, although no claim does. Paths match after lexical normalization, so
`./proofs//a.md` and `proofs/a.md` name one file; new pins are stored in the
normalized spelling. The lookup reads recorded pins without hashing artifacts.
Its brief view shows counts and samples; `--json pin-impact PATH` gives every
ID. Supply several paths in one call to validate all paths first and use a
single journal read. Multiple paths return `{"paths":[...]}` with one ordinary
report per argument, in order. A bad path fails the entire request.
Assess the mathematical effect of byte changes separately.

## Artifact relocations

Requires **research-state helper 1.1** or later (`python3 "$TOOL" --version`
prints `artifact-relocation-v1`). This is a helper capability version, separate
from the plugin release and journal schema. Schema version 1 and `recorded-evidence-v1` remain unchanged: existing
journals require no migration for relocations alone. Helpers in Mathbox 4.0.2 and earlier reject the
new event with `unknown event type: artifact-relocation`; they cannot silently
project a journal containing it. Do not downgrade a writer/reader after adoption.

A relocation says that the exact bytes of explicitly named historical pins are
available elsewhere. It does not revise a claim, revalidate a proof, rerun a
computation, establish independence, discharge dependencies, or supersede evidence.
Use evidence `supersedes` only after actual revalidation; content changes require
new evidence or claim revisions under the usual policy. Registration changes no
artifact files and preserves every earlier event, path, hash, timestamp, snapshot,
terminal outcome and reconciliation.

An ordinary proposal is:

```json
{
  "type": "artifact-relocation",
  "actor": "researcher",
  "payload": {
    "pins": [{
      "event": "E000014",
      "slot": "manifest_inputs/0",
      "path": "proofs/lemma-2.tex",
      "sha256": "0000000000000000000000000000000000000000000000000000000000000000"
    }],
    "destination": {
      "path": "archive/2026-01/proofs/lemma-2.tex"
    },
    "reason": "Original source moved unchanged into the immutable proof archive."
  }
}
```

The event, slot and all-zero hash above are illustrative: inspect the actual
event or `--json pin-impact` before choosing them. Required payload fields are
exactly `pins`, `destination`, and a nonempty `reason`. Each pin requires `event`,
`slot`, `path`, `sha256` and permits only the optional fields `replaces` and
`release_original` described below. Slots are zero-based payload paths:

| Original event | Slot |
|---|---|
| Claim | `statement_artifact` |
| Evidence or run result | `artifacts/0`, `artifacts/1`, … |
| Linked computation evidence | `manifest`, `manifest_inputs/0`, `manifest_outputs/0`, … |
| Review | `artifact` |

The helper validates the slot in the named **prior** event and compares the
original path (after lexical normalization) and recorded SHA-256. A supplied
hash alone cannot establish a pin. Repeated file references in different slots
are distinct pins: list each explicitly. Duplicate event/slot entries in one
proposal are rejected. One declaration may cover several pins only when they
all have the same recorded hash. It never covers future events or a directory.
Batch references may name an earlier event in the same validated batch.

`destination` accepts `path` and optional `sha256`. The helper hashes the actual
file, checks any supplied hash, and requires equality with **every** cited pin.
The recorded destination always includes the helper-verified hash. Both paths
must stay outside `.mathbox/` (including its case and trailing-dot spellings),
within the project, without `..` or symlink traversal. A destination that equals
its original after lexical normalization is a return (below); one differing only
by case or Unicode normalization, or naming the same file through a hard link,
is rejected because some filesystems would make the "archive" the original
itself. The operation neither moves nor copies files. New evidence, reports and manifests still pin their explicitly
supplied paths; no archive lookup is used to discover new evidence.

Resolution is direct from the original event/slot to its current destination:

- Missing original (including a missing parent directory) and verified
  destination: the reference passes.
- Both locations contain the pinned bytes: it passes and remains visibly relocated.
- Changed, unreadable or unsafe original: conflict/failure, even with a valid
  archive, unless that pin's original is explicitly released.
- Released original and verified destination: the reference passes whatever the
  original path now holds.
- Missing, changed, unreadable or unsafe destination: failure, even with a matching original.

Registration rejects these failures too. Replay checks structural history without
consulting artifact files; later destination damage yields freshness issues and
`check` exit 1, not an unreplayable journal. Other checks retain their semantics:
changed snapshots and statement contracts remain stale, unresolved dependencies
remain blockers, negative/conditional reviews remain challenges, and inactive
evidence stays inactive. Closed executions/routes stay closed. Relocation can
restore a `stale-result` run to its original terminal outcome without another result.

For a later move, append another declaration with the **same original pin** and
put `"replaces": "E000250"` in that pin, where `E000250` is its currently active
relocation event. Each listed pin replaces only its own declaration; unlisted
pins in an earlier group retain their previous destination. A missing or wrong
`replaces` fails, even if both declarations would have identical destinations.
The old declaration remains in the journal. There is no alias-chain traversal
and no last-event-wins conflict rule. A relocation event's destination cannot
itself be cited as an original pin.

Two explicit, append-only declarations end a relocation's hold on the original path:

- **Return.** When the file moves back, a replacing declaration whose
  `destination` is the pin's original path ends that pin's relocation. The
  helper verifies the original holds the pinned bytes; afterwards the pin
  resolves and stales like any unrelocated pin, and a later move starts a fresh
  declaration without `replaces`. Without an active declaration, naming the
  original path is a rejected self-relocation.
- **Release.** `"release_original": true` on a pin states that its original path
  was deliberately reused, for example to archive an old version while revising
  the live file in place. The original path is then neither checked nor listed
  by `pin-impact`; the destination alone carries the pinned bytes and still gates
  freshness. A release may accompany a first declaration or a replacement, applies
  only to the listed pin, and must be repeated in any later replacement that still
  needs it. It cannot accompany a return. Use it only when the original was
  intentionally reused: new content at that path is not evidence until recorded,
  and a release never revalidates or supersedes anything.

`--json check`, `--json status`, handoff's `state`, and `next --full`'s `state`
expose `relocations` separately from `issues`. Each entry has the original
`event`, `slot`, `path`, `sha256`, `effective_path`, declaration `relocation`
(`event`, `actor`, `created_at`, `reason`, `original_released`),
`original_status` (`matching`, `missing`, `changed`, `unsafe-or-unreadable` or
`released`), `verification` (`verified` or `failed`), diagnostic `issues`, and
`active_pin`. Current declarations on inactive evidence, retracted reviews or old
claim revisions keep their provenance but are not hashed: their `original_status`
and `verification` are `not-checked`, and they do not enter the freshness gate or
verified-active counts. Prior replaced and returned declarations remain in event
history. Goal views keep the relocations of every revision, evidence and review
of their reported claims, active or not, and of their reported runs. `next` retains its default route array for
compatibility; `next --full` returns `{state, routes}` for complete diagnostics.

`check --summary` adds `relocation_counts`: active, verified, failed and inactive
**reference** counts and the number of verified destinations. Human brief views
also distinguish successful relocations from unresolved issues. Fully verified
relocations are not issues and do not make `check` fail. Failed/conditional reviews
continue to affect claim status as before; a clean freshness check is not a pass
on the mathematics. Existing issue wording and exit codes for unrelocated pins
are retained.

`pin-impact` matches both the original (unless released) and effective path and
adds `references` with event/slot identity, expected hash, effective path and
declaration provenance.
It remains a lexical inventory without byte verification; use `check` for that.
Direct claims/dependents and run-result references stay separate: a run artifact
does not become a theorem dependency. Inactive pins and replaced destinations
do not appear in active impact results.

Use local `record` or `record-batch` (including `--dry-run`) to register, replace,
return or release locations. Deferred `ingest` deliberately rejects relocation
proposals; it still validates existing prerequisites through registered
relocations, and a packet can neither stage a file at nor append an index to a
location an active pin depends on. See the concrete map-driven workflow in
[migration.md](migration.md#register-archived-originals).

## Claim and evidence proposals

```json
{
  "type": "claim",
  "actor": "researcher",
  "payload": {
    "id": "C_MAIN",
    "statement": "For every integer n, n(n+1) is even.",
    "hypotheses": ["n is an integer"],
    "regime": "Exact integer arithmetic",
    "level": "Divisibility",
    "dependencies": [],
    "statement_artifact": {
      "path": "statements/parity.md",
      "locator": "Theorem A"
    }
  }
}
```

Repeating a claim ID creates a revision and requires a nonempty `reason`. Restate
the complete contract; old hypotheses are not implicitly inherited. Add separate
claim IDs for distinct restrictions, equivalent formulations requiring a bridge,
or unresolved proof obligations. Every dependency must already be registered.
Cycles are rejected, including cycles introduced by revisions.
`statement_artifact` is optional. Use it when a project file, rather than the
ledger text alone, controls the exact theorem statement. The helper pins the
whole file and retains the locator; a byte change conservatively stales evidence
for the claim and its consumers. Prefer a claim-scoped file when unrelated edits
to a large manuscript should not trigger that warning. A locator identifies the
intended statement but is not parsed or hashed independently.

```json
{
  "type": "evidence",
  "actor": "researcher",
  "payload": {
    "claim": "C_MAIN",
    "kind": "proof",
    "summary": "One of two consecutive integers is divisible by 2.",
    "artifacts": [{"path": "proofs/parity.md"}]
  }
}
```

Evidence kinds and additional required fields:

| Kind | Required payload fields | Interpretation |
|---|---|---|
| `proof` | Common fields above, plus `requires` on v2 and `coverage` for computation inputs | Recorded argument under the exact claim contract |
| `source` | `identifier`, `version`, `locator`, `translation` | Exact theorem and checked project implication |
| `computation` | `assertion`, `bounds`, nonempty `non_claims` string array | Finite evidence; cannot discharge a dependency requiring proof |
| `counterexample` | `hypothesis_check` | Recorded witness satisfying every target hypothesis |

New proposals reject fields belonging to a different evidence kind.
For instance, a proof carrying `manifest` fails. Record a separate computation
and link it explicitly under v2. Earlier events retain their original meaning,
so inspect old proof artifacts directly for untracked computation inputs.

All require at least one durable artifact. Pin the complete argument, relevant
conventions, executable code/manifests and source translation reports as needed,
not just a summary saying “verified”. Undeclared dependencies or unpinned files
cannot be detected by this tool. A finite computation that exhausts a finite
theorem still needs a separate proof artifact establishing exhaustive coverage
and implementation correctness. The helper never infers such a bridge.

A computation can link a version-2 manifest (v1 manifests pin only as ordinary artifacts) instead of duplicating its
file closure in `artifacts`:

```json
{
  "type": "evidence",
  "actor": "researcher",
  "payload": {
    "claim": "C_FINITE",
    "kind": "computation",
    "summary": "Checked the declared finite instance.",
    "artifacts": [],
    "manifest": {"path": "runs/example/manifest.json"},
    "assertion": "The declared instance has rank 4.",
    "bounds": "One matrix over GF(5)",
    "non_claims": ["No assertion for other matrices"]
  }
}
```

The manifest must have the same `claim_id`, a completed run with integer
`exit_status` equal to zero, nonempty
`input_artifacts`, and nonempty `outputs`. Every declared path must be
project-relative, inputs must
retain equal before/after hashes, and the manifest, inputs and outputs must
have distinct paths after lexical normalization. The ledger checks file
identity at registration, when linking a run result and at the effective
pin locations when projecting status. An extra artifact that hard-links an
input under another name cannot establish a run output. Separate files may
have identical bytes. To check the broader execution and mathematical schema, run the
computation-audit validator first. Result outputs require `declared_results`
matching those paths exactly. Older or incomplete manifests can still be
pinned as ordinary artifacts, but do not gain automatic dependency closure.

## Exact proof inputs on v2

Every proof still depends on the claim's mandatory `dependencies` and their
transitive revisions. In addition, list exactly the prior evidence IDs used
by this argument in `requires`. Use `[]` for a direct proof. A v2 proof can
cite a proof or source on another claim, or a computation on the same or
another claim. Each ID must be active, current and distinct. A counterexample
cannot support a proof. Claims and active proof paths together must be acyclic.
The helper conservatively checks all active alternatives, even when another
path independently supports the same claim.

For example, after checking E000014 as computation evidence for a finite
interval, record a separate proof with a coverage argument.

```json
{
  "type": "evidence",
  "actor": "researcher",
  "payload": {
    "claim": "C_FINITE",
    "kind": "proof",
    "summary": "All products in the stated interval are even.",
    "artifacts": [{"path": "proofs/coverage.md"}],
    "requires": ["E000014"],
    "coverage": "The loop visits 0 through 20 exactly once. Its integer products and residues match the statement at each index and every remainder in the output is zero."
  }
}
```

Use the real IDs or batch references. `coverage` is required exactly when
`requires` includes computation evidence. Establish the connection to the
claim, exhaustive scope and implementation correctness in the pinned proof.
The helper checks the links and presence of the explanation. Audit that
explanation and the computation separately.

Read `blocked_by_evidence` on each v2 proof. A stale, inactive, challenged
or itself blocked input disables that path, as does a live counterexample
to the input claim. A new proof of the input claim cannot silently replace
the named evidence. Other arguments can still support the consumer. Its
`blocked_by` lists mandatory claim blockers, which apply to **all** proofs.
`impact`, `pin-impact` and goal selection follow active proof paths as well as
mandatory dependencies, so inclusion alone does not establish necessity.
Helper 2.1 adds the optional read-only
[`alternatives --goal CLAIM`](alternatives.md) view on v2. Exit 1 there
also covers incomplete enumeration. No change to the journal is needed.

## Reviews and corrections

```json
{
  "type": "review",
  "actor": "fresh-reviewer",
  "payload": {
    "evidence": "E000002",
    "outcome": "pass",
    "independent": true,
    "summary": "Re-derived the parity argument from the statement.",
    "artifact": {"path": "reviews/parity.md"}
  }
}
```

Allowed review outcomes: `pass`, `fail`, `conditional`. Keep a conditional audit's
missing input explicit. A pass applies only to its exact evidence. The helper
rejects reviewing already stale evidence and rejects self-declared independent
review by the evidence author. It cannot authenticate human/agent identities or
whether the reviewer actually worked independently. Active failed reviews block
their evidence; conflicting proof/counterexample evidence yields `disputed`.
A counterexample with an active conditional review leaves the claim
`conditional` unless another unqualified counterexample supports a negative
record. The same conditional rule applies to computation evidence.

Each projected claim contains its active `reviews`, keyed by review event ID,
with the evidence link, outcome, independence declaration, actor, summary,
report artifact, timestamp and current artifact issues. The compact `review` field is one of `no-independent-pass-recorded`, `independent-pass-recorded`,
`conditional-review-recorded`, `failed-review-recorded` or `conflicting-reviews-recorded`. Inspect the full objects before resolving a
condition or conflict.

Retract an erroneous evidence or review event with:

```json
{"type":"retract","actor":"researcher","payload":{"target":"E000002","reason":"The witness does not satisfy the connectedness hypothesis."}}
```

A claim with current proof, source or computation evidence whose dependencies
are not `proof-recorded` or `source-recorded` is `conditional`. Without evidence
it is `conjectural`; an unqualified counterexample is `counterexample-recorded`.
Finite evidence never reads as verified while its inputs remain open.

Generated evidence states deliberately avoid project-level mathematical
promotion words:

| Generated state | Mechanical meaning |
|---|---|
| `proof-recorded` | A current proof artifact was recorded and declared claim dependencies have supporting proof/source records |
| `source-recorded` | A current source application was recorded under the same dependency condition |
| `computation-recorded` | Current bounded computation evidence was recorded; it does not discharge proof dependencies |
| `counterexample-recorded` | A current unqualified counterexample record was supplied |
| `conditional` | A declared dependency or review condition remains open |
| `disputed` | Current positive and counterexample evidence coexist |
| `stale`, `incomplete`, `conjectural` | Evidence changed, failed review blocks it, or no current evidence is recorded |

`independent-pass-recorded` likewise reports a current review event, not an
authenticated reviewer or theorem certification. Translate these mechanical
states through the repository's own approval policy; do not rename them to
`proved` automatically.

Changes in a claim's transitive revision snapshot or pinned artifact bytes make
its evidence stale. If claim B depends on A and A's sole proof file changes,
the file's pin goes stale. B's otherwise current proof becomes conditional and
lists A under `blocked_by`. Once A recovers qualifying support, that blocker
clears without replacing B's proof. If another qualifying proof or source
still supports A, losing one supporting record alone adds no blocker to B.
Re-record stale evidence only after mathematical revalidation.

New evidence can include `supersedes`, an array of prior evidence event IDs for
the same claim and evidence kind. Use this after actually revalidating a
changed proof or contract. Add a new kind independently. In particular a
proof and a counterexample must remain visible together until the conflict
is resolved. Retract a mistaken record with its specific error and reason.
It preserves the old evidence in history while removing it from the live view
and freshness gate. It does not declare the old statement false. Retraction of
the replacement does not automatically revive superseded evidence. Negative or
conditional reviews remain blockers even if their report later disappears;
their explicit retraction or new evidence is required to resolve the challenge.

## Routes

A `route` payload has `id`, owning `claim`, optional nonempty `resolves` (claim
IDs), `mechanism`, `question`, `discriminator`, `success`, `failure`,
`prerequisites` (claim IDs), and integer `gain`/`cost` in 1..5. When `resolves`
is omitted it defaults to the owning claim. Use it when a route organized under
a parent claim directly attacks a registered sub-obligation in that claim's
dependency closure. These estimates
support prioritization, not evidence promotion. Prerequisites mean results
needed *before* executing the route; do not list a resolved target as its own
prerequisite or turn route-only prerequisites into theorem dependencies. `next`
scores `(gain + number of selected downstream claims)
/ cost`, lists ready routes first and includes blockers for others. It does not
invent new routes, claim semantic diversity or assign success probabilities.
When a revision removes a resolved target from the owner's dependency closure,
`outdated_targets` names it, readiness becomes false and new runs are rejected.
Inspect the revised contract and retain the historical route and results.
If the obligation is still useful on its own, consider a route owned by that
obligation. A delayed result for a run already started can still be reconciled.

A `route-result` payload has `route`, `outcome` (`succeeded`, `failed`, `blocked`,
`inconclusive`), `reason`, and `next_question`. A route can close only once.
All four outcomes are terminal and remove the route from `next`. For an
unresolved route, first check its known continuations and record why none remains
executable within its stated scope. `inconclusive` does not mean the mechanism
is impossible. Do not use terminal `blocked` or `inconclusive` merely to park an
unfinished attempt for time, tools or priority; keep the route open and describe
the deferred action and resumption condition in its durable record and handoff.
Correction/reopening is a new route ID with `reopens` equal to the terminal
route-result or reconciliation event ID and a `changed_input` explanation. A new route repeating an earlier route's owning `claim` and `mechanism` is
rejected unless it `reopens` that route's terminal event with identical owner,
`resolves` and mechanism. To apply a mechanism to another obligation, make that
obligation the owner. Semantic duplicates still need human or agent judgment. Route success
does not itself create proof evidence.

For an established mathematical obstruction, `changed_input` must explain what
addresses that obstruction. Only when the prior result recorded no mathematical
obstruction, such as a premature or legacy `inconclusive` or `blocked` closure
for time, tools or priority, may it instead identify the closure error, the
overlooked unfinished continuation or restored resource, and the concrete next
action. Explicitly say when no mathematical premise changed. A `failed` result,
or any result whose reason records an obstruction, cannot be reopened by
relabelling its closure as premature. Preserve the old event; do not fabricate
new evidence or rename the mechanism to evade the reopening link. These are
semantic checks by the agent; the helper validates the event structure only.

`handoff` includes open candidates in `routes` and completed history in
`closed_routes`, filtered to the goal and its transitive dependencies when a
goal is supplied. A route is relevant when its owner or a claim in `resolves` is
selected. The handoff keeps route owners, outdated targets and prerequisite closures outside the
goal dependency closure in the separately typed `state.route_context` object.
Reported stale records are filtered to the claims and route context shown, so a goal
handoff never carries an unrelated claim's freshness problem. Use `check` or an
unfiltered `status` for the whole project. Each closed route includes its
payload and `event_id`, plus a nested `result` with the outcome,
reason/obstruction, next question and result `event_id` needed for `reopens`.
Markdown handoffs also show these continuation details. `next` continues to
list only open candidates. Each open candidate in `next` and `handoff` carries
`continuation`: `null`, or the `event_id`, `reason` and `next_question` of the
route's latest `continue` reconciliation. Both Markdown handoff views print it
under the route.

## Programs and executions

Read [executions.md](executions.md) for multi-session, parallel or delayed work,
including program/run fields, shared bases, `decision`, continuation and late
dispositions. On v2 each `run-result` must give an `evidence` array of outputs.
Use `[]` when no evidence was recorded. Each linked event must postdate the
run start, precede this result, remain active at registration and share a
normalized path and SHA-256 with a result artifact. A computation's manifest
and outputs qualify. Both explicit links and legacy matches exclude a
manifest input's normalized path and hash even when repeated in `artifacts`.
A restricted lemma outside the goal is a valid output. This link adds no logical
dependency. A legacy `matching-artifact` hint in `run_evidence` is only a way
to navigate, distinct from a `recorded` link.
