# Minimal research handoff

Give the decision first. Use the same short checkpoint for an attempt,
the program and a resumption after context loss. Include only recorded
or verified facts, marking any new suggestion as a proposal.

| Question | Example of a bounded answer |
|---|---|
| What is the target? | Resolve the identity for every nonnegative integer. |
| What changed and where? | The recurrence proves it for even indices. |
| What evidence and review exist? | Proof E8 handles the even case. Independent review E6 covers only computation E5 through 20. |
| What still blocks the target? | The step of size two never reaches the odd indices from zero. |
| What would decide the next move? | Check the initial value at one and the recurrence's domain on odd indices. |

Use the existing project view. Keep this checkpoint in the response unless
the project needs a durable update. A status question alone needs no new
file. For continuing work retain the details below behind the short answer.

Supply the exact target, definitions/conventions, applicable instructions and
raw artifacts needed for the next mathematical move. Use claim and route IDs
when the project has them. Include failed steps relevant to continuation, not a
transcript of every attempt.
When a program closeout exists, link it and carry only the current decision
and relevant conditions into the handoff; do not paste its route history.

For continuation:

- When saved, include its author's byline per [attribution.md](attribution.md).
- Checkpoint identifier, base Git revision or ledger event, and paths and hashes
  or preserved copies of dirty or untracked inputs used. When neither a Git
  revision nor a ledger event identifies the inputs, name the snapshot and
  identify each input by path and hash or content. Report a verified empty head
  separately when relevant.
- Goal and definition of done; current strongest result.
- Exact missing implication and dependency status.
- Relevant proof/source/computation paths and their checked versions.
- Active review event IDs, outcomes, conditions and report paths.
- Active mechanism, cheapest discriminator and already exhausted alternatives.
- Untried and deferred continuations, their next executable steps and resumption
  conditions; distinguish attempt outcomes from decisions to close a route.
- Route ownership, resolved obligations, and route-only prerequisite context
  without promoting those prerequisites to theorem dependencies.
- Authorized scope, resource bounds, next executable action.
- For external work, execution identifier, last observation and current
  lifecycle state.

For independent validation, omit the author's desired verdict, confidence and
diagnosis. Provide the claim, raw proof and source material. Ask the reviewer to
derive the central implication. Do not call a pass independent if it inherited
the reasoning it was supposed to test. Report source or environment limitations.

If parallel agents are authorized, give each one a bounded mathematical job
with one owner, base checkpoint and explicit write scope. Different agents
should not edit the same live state or journal. Each return identifies its base
and artifact hashes. The coordinator reconciles results and appends state
sequentially after checking actual artifacts; arrival order does not establish
ancestry or supersession. A branch failing does not stop the other routes or the
research program.

## Separate assignments

When separate work is requested, prepare one short brief per reader. Exchange
files or text within the allowed boundary. No provider needs to launch
another. If preparing briefs only, stop before dispatch. A file list
documents intended access. For isolation give each reader a separate copy
containing only its allowed inputs and an empty private return location.

For example, at one frozen base let the common target be “Does a linear
section of this equivariant surjection guarantee an equivariant section
over the given field?” All three readers get the same map, action, field,
definitions, allowed operations, conventions, budget and evidence standard.
Substitute actual paths and hashes for the example names below.

| Reader | Additional input | Task and stopping condition | Private return |
|---|---|---|---|
| P | proposed construction | Derive the section identities or stop at the first missing one. | `P/proof.md` |
| N | admissible example family | Check a countermodel against every hypothesis or return the tested range. | `N/model.md` |
| W | downstream proof step | Find and prove a weaker sufficient input for that use or isolate the missing bridge. | `W/input.md` |

Inventory mandatory definitions, selected earlier arguments and deliberately
withheld history separately. Tell each reader which context it lacks and
how to request a missing source. Record what was actually delivered,
including supplements, exposure and versions. A missing sign convention
can block a comparison even when the proof text is complete. Compare repeated
input bytes only alongside coverage and detected errors on matching tasks.

Each return keeps the base, actual inputs, limits, falsifier or proof and
artifact digests. For a saved checkpoint, relay any decisive change, its
source and observed UTC time to the coordinator for the separate
[timeline](timeline.md). Keep other workers' accounts out of blind briefs.
Freeze returns before comparison. Only the coordinator
updates shared state. Check mathematics and new conflicts at the current
revision, preserving a late result's original base. Separate results from
different checkpoints. Consider a third reading only for a specific
unresolved disagreement or a test of additional value.

For a requested historical trial, freeze the state *before* resolution.
Remove future history, filenames giving away the solution and old verdicts.
Log what could leak and when. Give only the informed arm the failed routes.
Match resources and collect one new move and falsifier per arm before
revealing the later proof. Credit another sound approach. Report verified
new information, duplicate work and unsupported promotions separately.
Workspace isolation cannot rule out earlier model exposure.
