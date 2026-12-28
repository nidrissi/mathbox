---
name: research-attempt
description: >-
  Run one bounded mathematical route such as a proof attempt, reduction, counterexample search, computational test or source-based attack. Use for a single requested or delegated attempt with a stopping condition. Exclude audits of existing evidence alone, sustained investigations that continue through failed approaches, routine editing, explanation and unchanged verification reruns.
---

# Bounded mathematical research attempt

Pursue one route to a durable result, precise obstruction or next implication.
Honor the assigned stopping condition. Return a delegated attempt to its
coordinator. For a broader investigation continue under the existing
`research-program` authority, or directly if unavailable. Keep the log concise.

For a new durable entry, note the first observed UTC time and key decisions.
When filing, save one [timeline file](references/timeline.md) per checkpoint
if permitted. Exclude `.mathbox-timeline/` from ordinary reads and searches.

## Resolve project context

Read applicable instructions and current summary; search large files for the
target rather than loading them wholesale. Resolve designated paths, or use
[project-context.md](references/project-context.md); paths are project-relative,
never skill-relative. Follow history entry points to relevant route indexes.
With a registered goal, use available `research-state` for
`handoff --goal CLAIM --check`. Inspect the relevant contracts, exact review
targets, proof inputs and route continuation. If unavailable, inspect prose
evidence directly. Verify the underlying mathematics before trusting labels.

## Open the route

1. Inspect the worktree and preserve unrelated changes.
2. Normalize the target:
   - exact statement or decision;
   - quantified objects and source/target types;
   - hypotheses, coefficient domain, grading, variance, signs, finiteness,
     completion, equivariance, and range;
   - current evidence status and dependencies.
3. Search the history entry point for the target and nearby mechanisms,
   then open only the nearest relevant records needed to find the first failed
   or unproved implication.
4. State falsifiable success and failure/no-go criteria, and the cheapest decisive
   example, source check or computation. Set a stopping point within the
   authorized scope, such as one construction or a specified search range.
   If it is reached with work open, hand off the first unresolved step.
5. Choose one program route and compare mechanisms with prior failures.
   Retrying a mechanism with an established
   obstruction requires a new input, invariant, construction or hypothesis that
   addresses its first failed step. An unresolved step is not an obstruction;
   resuming an untried or deferred continuation needs a concrete next action,
   not a new mathematical premise. State what changes when resuming a stalled
   step: sub-step, method, tool or resource; do not rerun unchanged.

Use the route card in [route-card.md](references/route-card.md) when a durable
entry will be needed.

For an obstructed structural route, consult the relevant moves in
[structural-moves.md](references/structural-moves.md). Turn a proposed analogy
into a specific comparison, obstruction or discriminating invariant.
When the assigned route seeks a repair, work backward from the actual
inference. Propose two weaker candidates when meaningful. Prove what
each buys, seek separating examples and check the last implication to
the unchanged goal. A claim of weakest requires a comparison class and
necessity. Keep new conjectures as separate targets. Preserve any earlier
audit verdict on the submitted proof.

## Execute

- Begin with the smallest typed case capable of changing the conclusion.
- Verify that the chosen example, representative and every intermediate
  construction belong to the claimed domain; a convenient surrogate needs an
  explicit comparison theorem before it can decide the route.
- Search actively for counterexamples, boundary cases, convention failures,
  circularity, and missing hypotheses.
- When reducing a witness or selecting a past example, use the
  [example checks](references/structural-moves.md#reuse-a-separating-example).
  Retest every hypothesis and the precise failure after each change.
- Check nullary/unary or minimum-parameter cases and absolute degrees whenever
  a unit, augmentation, suspension or induction boundary is involved.
- Do not repair a failed type, sign, variance, normalization, or completion
  check by silently changing the statement or convention.
- Use the available `literature-check` skill for external theorem questions and
  `computation-audit` for finite evidence. If unavailable, perform the
  exact-source or finite-evidence checks directly and disclose limits. Record
  computational domain, bounds, seed, versions, inputs, runtime and non-claims;
  leave unverified sources conditional.
- Report which cases were checked. To claim exhaustive coverage, compare the
  population with the iterator, filters and skipped cases, and prove that any
  omitted cases are covered by the checked ones. A sampled counterexample
  refutes a universal claim once its hypotheses and violation are verified.
- After bounded success, identify uniform structural features versus case-specific
  coincidences and formulate a uniform lemma or obstruction before extending
  the case ladder. Another finite case must discriminate named alternatives or
  reach a new regime.
- If the search finds no witness, limit the absence claim to the cases
  actually excluded unless a coverage proof extends it.
- A change to a registered convention requires explicit owner approval unless
  the project instructions already authorize that exact correction.

## Classify the outcome

Use one of:

- proved as written;
- proved under a stated restriction (evidence of necessity is a separate result);
- reduced to a named obligation, with a proof that the obligation implies the
  target under the stated hypotheses and the remaining obligation identified;
- externally proved in the exact required form;
- conditional on a named unverified input;
- computationally verified only in a stated range;
- heuristic or conjectural;
- refuted, with a valid counterexample (smallest only in a stated search order
  unless every smaller case is excluded);
- incomplete, with the smallest missing implication;
- ill-typed or internally inconsistent;
- inconclusive, with the first unresolved implication.

Read [evidence-model.md](references/evidence-model.md) before assigning labels or
promoting claims. Outcome describes this attempt; evidence label describes the
strongest surviving statement. An unsuccessful construction adding no evidence
against an independently supported target leaves its label intact. If the target
itself is ill-typed or its support invalidated, report the defect, affected evidence
and dependents. Use available `proof-audit`, or audit directly if unavailable,
and correct authorized durable status. Do not treat the old label as reliable
or infer refutation from a failed construction. Never upgrade evidence for
effort or persuasive prose.

Classify this attempt separately from the route's disposition. If a construction
is unresolved, say what you could not establish; do not infer that it is
impossible. Preserve other proposed continuations as untried, obstructed with
evidence, or deferred with a reason and resumption condition. An inconclusive
attempt or a resource limit alone does not close the route. Return unfinished
work to the program, or retain a continuation handoff when only this bounded
attempt was authorized. Closing an unresolved route needs an account of why no
known continuation remains executable within its stated scope.

## Persist at natural checkpoints

Before saving a durable record, proof, report or authored JSON, follow
[attribution.md](references/attribution.md). Use the author's exact
execution ID when available. In native Codex, check the current turn with
[codex_model.py](scripts/codex_model.py) before falling back to the session
designation, host persona family or host alone, in that order. Keep the same
qualified value in Markdown and JSON `model_id`. With no reliable identity,
use `unknown` in Markdown and `null` in JSON.

Exploration may remain scratch work. Honor read-only requests and assigned
write scope. When persistence is authorized, create durable records when the route
produces reusable mathematics, a counterexample, a corrected dependency, a
material blocker, a convention decision, or a claim-supporting computation.

- Put reusable proof or obstruction details in the project's durable proof
  location.
- Write one self-contained route record in the project-designated research
  records directory, or `research/records/` when none is designated. Use the
  format and filename rules in [route-card.md](references/route-card.md).
- Append one compact entry to the designated route index, never at both history
  levels; see the route card. Update status only for material changes.
- Replace an old live narrative with a link only once it has a durable home,
  edit policy permits it and `pin-impact` finds no conflict. Otherwise report
  pending program closeout or repository migration.
- In a ledger, record changed contracts, evidence, reviews and route outcomes;
  for an open continuation that must outlive the session, also record a run result
  with a `continue` reconciliation through available `research-state`. If
  unavailable, preserve equivalent prose fields and disclose that no events
  were recorded.
- When delegated or parallel, write only in assigned scope. Return the route
  record and proposed index/status/ledger updates, base checkpoint, actual inputs
  and artifact hashes to the coordinator; do not edit shared live state or emit
  a separate deferred packet.
- For authorized standalone persistence on a non-writing host, use research-state's
  deferred packet contract and say ingest is pending.
- Once indexed, keep the record and index entry immutable. Record a correction
  in a new file with a `Corrects:` link and append it to the same designated
  route index. Do not create a program closeout for each attempt.
- Preserve legacy long-form entries; use the new format prospectively. Route
  migration to available `research-init`, or report it pending if unavailable.
- Do not integrate into a manuscript unless that is separately requested.

## Verify and report

Run the narrowest relevant documented check, then broader checks only when their
risk trigger applies. Lead with the same short checkpoint used on resumption
and in a program. Give the target, changed result and scope, evidence and its
review, remaining obstruction and next decisive test. Identify what that test
distinguishes. Carry existing IDs and paths. Keep unknowns explicit.
Include the following details as needed for a reproducible return.

1. target, route, planned stopping point and actual stopping reason;
2. attempt outcome, evidence label, route disposition and continuations;
   base checkpoint and actual inputs when part of a program;
3. decisive derivation, source, counterexample, or computation;
4. durable files changed;
5. commands run and exact scope;
6. unresolved assumptions and the next mathematical question; when evidence is
   bounded, include its uniform route or discriminating check.
