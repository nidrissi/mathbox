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

- When saved, its author's Model ID per [attribution.md](attribution.md).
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
