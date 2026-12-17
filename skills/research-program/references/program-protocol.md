# Route selection and continuation

Use a small live portfolio, not a fixed ceremony before every calculation.

| Route family | Useful discriminator | What failure means |
|---|---|---|
| Structural proof | Construct the comparison or homotopy at the level claimed | Failure of that comparison, not necessarily the conjecture |
| Counterexample | Compute an invariant capable of separating the claimed equivalence classes | Negative search only within its tested class |
| Literature transfer | Translate an exact theorem including functoriality and hypotheses | Missing transfer step remains an internal proof obligation |
| Obstruction/reduction | Isolate a necessary obstruction or sufficient uniform lemma | A conditional reduction, unless its remaining leaf is established |
| Exact experiment | Distinguish two named structural predictions | Bounded evidence about the implemented object |

Prefer a route whose outcome changes the next decision. Do not count a renamed
spectral-sequence calculation as independent of another route depending on the
same collapse. An exotic technique is not a route until its first executable
mathematical step is stated.

## Test the plan before its parts

Substitute the proposed leaves into the requested conclusion. For example,
given two fixed component isomorphisms of arrow diagrams, a plan that only
proves invertibility still owes a commutative square. Record that equation
with its specified maps. An existence proof for different maps answers a
different question. Repeat this test when any leaf changes.

Write the shortest useful comparison of predictions. Compare like outputs
under the same assumptions, with unknown entries left blank or marked
unknown. For example, two candidate splitting criteria using “some orbit”
and “every orbit” agree on transitive sets. Try two orbits with different
behaviour in the coefficient field. Check the actual retraction equations
before ruling out either criterion. A proposed construction failing to
produce a map is compatible with a different construction succeeding.

For recurring obstacles, derive a temporary list from the route records.
For each proposed match give both locators, the typed missing implication
and a reason the match might fail. An equivariant section and a natural
splitting over a one-object group category may require the same square.
Choosing a linear section after forgetting the action does not. Rebuild
the list on demand. Leave accepted facts in the project's existing records.

Preserve any ledger ranking. Its score counts declared gain and downstream
reach per cost. Annotate overlap and one plausible cost change separately.
If two arguments already prove the auxiliary lemma, a third may unlock
nothing. An independent test of the remaining square can matter more.
If its cost doubles, say whether that changes the choice and why. Use
observed or supplied costs, or label an illustrative assumption.

At resumption, compare the exact pending condition with new evidence.
Give the route, desired hypothesis, candidate artifact and revision, verified
range and decision. A rational result leaves a modular route deferred unless
the transfer, including denominator control, has been checked at that prime.
Never reopen a route automatically on a textual match.

The claim dependency graph records jointly required mathematical obligations.
Routes are alternative mechanisms. If a route is organized under a parent claim
but attacks a narrower registered obligation, record that obligation as the
route's resolved target; keep prerequisites needed only to execute that route as
route context rather than adding false theorem dependencies.

At checkpoints use the continuation field list in [handoff.md](handoff.md);
record only changed decisions rather than another full research narrative.

For parallel or delayed results, retain each route's base checkpoint, artifact
hashes, owner and write scope. Establish ancestry from those records, not arrival
order. Reconcile path collisions and incompatible claims explicitly; one result
does not silently overwrite or supersede another. Append shared state only after
the coordinator checks the returned artifacts.

Before launching, inspect live, stale and unreconciled runs of the same route.
Recheck relevant stale artifacts and reconcile returns before relying on them;
compare work scopes to avoid duplication. Distinct runs can share a base with
noncolliding write scopes while existing runs remain live.

For external jobs record execution ID, last observation and queued, running,
completed, failed, timed out or abandoned state. Map queued to ledger `waiting`,
observed running to `active`, timeout to a `blocked`/`inconclusive` run result
with explicit resource reason; completion needs its actual attempt outcome,
not assumed `succeeded`. Preserve `last_observed` metadata separately. A stale observation
is unknown state, not evidence that the job is still running.

If a goal depends on several lemmas, use the dependency graph to identify which
one unlocks the largest useful part. Keep epistemic labels separate from route
priority: an attractive route can remain conjectural.

If research-attempt cannot be invoked under host rules, execute the bounded
route directly. Use evidence labels proved, externally proved, computationally
verified in a stated range, conditional, heuristic, conjectural, refuted and
superseded; separate review provenance and freshness. A minimal route record
has target and IDs, base checkpoint/inputs, hypotheses/conventions, mechanism,
criteria and discriminator, derivation/artifacts/commands, attempt outcome,
evidence label, route disposition/scope, continuations and next action.
Attribute it as in [attribution.md](attribution.md).
A resource limit or inconclusive attempt cannot alone close its route.

Do not require a new permission at each cycle when the user has already asked
for sustained work. Reassess permission only for a materially different external
action or resource commitment. Do not turn a checkpoint into a request to
continue work that is already authorized.
