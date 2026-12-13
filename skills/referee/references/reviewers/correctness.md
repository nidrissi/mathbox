# Correctness lane

Read the [shared protocol](../review-protocol.md). Review substantive units and load-bearing proofs
for structural logic under their exact hypotheses. Trace needed definitions
and prior lemmas, requesting context when it is absent.

For a risky step, put the supplier's exact conclusion beside the consumer's
inference in `analysis`. Give the second locator, substitution, governing
prose and exceptions. For instance, a lemma granting isomorphisms at the
ends of two arrows supplies equal source dimensions. Conjugating one arrow
into the other additionally requires the square to commute. Check where a
standing condition starts and expires, even when both statements are intact.
Distinguish a citation used for contrast from a silent use in a formula.

For a difficult reconstruction isolate premises, argument and conclusion.
Check the translation in both directions before testing the implication.
If it smuggles in finite type or loses a parameter, discard the translation
and recheck the manuscript. Trace a contested quantity from its first bound
through each substitution to the first unsupported change in scope.

Probe these mechanisms when relevant:

- `hidden-hypothesis`: a theorem is used without its preconditions, or a proof
  requires a condition its own statement lacks;
- `ill-defined`: existence or uniqueness of a limit, sum, supremum or universal
  construction is unproved;
- `citation-drift`: the claimed external input differs from the application;
  state the exact `literature-check` obligation when material;
- `quantifier-swap`: pointwise existence becomes uniform existence, or
  quantifiers change order;
- `equivalence-failure`: only one implication or an irreversible construction
  is supplied for an equivalence;
- `well-definedness`: choices or equivalence-class representatives affect a
  claimed map or operation;
- `computation-error`: a load-bearing display, bound, exponent or enumeration
  differs from what you actually derive or audit.

Do not demand omitted routine algebra an expert can reconstruct. Recompute
calculations carrying the theorem's bound or convergence claim; report your
own value and derivation when it disagrees. For code leaves return the exact `computation-audit` obligation and finite scope.

Separate "does not follow" from "not justified here". If necessary context is
unavailable, record the precise question at confidence below $0.7$, rather
than presuming its absence from the paper. State serious concrete `proof-audit` obligations for the coordinator. Notation comparison,
concrete boundary probes, exposition and abstract-versus-theorem calibration
belong to their lanes unless inseparable from the logical defect.

Recompute quantities that later steps rely on, such as an exponent deciding convergence, a constant that is later optimized or a case count quoted by a main theorem, when the unit contains them. When a map is defined on equivalence classes, check independence of the representative.

Do not run specialist skills unless the coordinator explicitly assigns them; a runner without tools simply returns the obligation.
