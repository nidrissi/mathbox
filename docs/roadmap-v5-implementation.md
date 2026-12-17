# Using the v5 roadmap in Mathbox

The [plan](roadmap-v5.md) was written while
[#43](https://github.com/nidrissi/mathbox/pull/43) was open.
[Implementation PR #44](https://github.com/nidrissi/mathbox/pull/44)
starts from its merged release, Mathbox 4.7.0 (`3577413`).
The eleven independently installable skills keep their names and invocation
policies. The examples below use the checkout. See the [upgrade guide](upgrade.md)
for existing reviews and ledgers.

## One decision from review to research

Suppose a revision keeps two isomorphisms $a_0,a_1$ but deletes the
assumption $a_1f=ga_0$. Read the [changed text](../evals/fixtures/diagram-b.json)
and compare these three uses.

| Passage | Required by the proof | Decision |
|---|---|---|
| Images | $g=a_1fa_0^{-1}$ | The remaining assumptions give no such identity. On a line take $f=1$, $g=0$ and identity comparisons. Even the ranks differ. |
| Kernels | $fx=0$ iff $ga_0x=0$ | The same example refutes the step, which has no citation. |
| Dimensions | An isomorphism between the sources | Cite the surviving $a_0$ directly. |

A fourth passage cites the lemma only for contrast. The unchanged lemma
itself also needs checking. In the [control](../evals/fixtures/diagram-c.json)
the square still holds. The [preparation results](../evals/results/roadmap-v5/baseline/preparation.json)
give the same reuse flags in both cases.

In the [Codex and Claude Code trial](../evals/results/roadmap-v5/README.md#two-proof-edits-on-codex-and-claude-code),
both hosts correctly distinguished these edits with both Mathbox versions.
All four 5.0.0 sessions saw the worked example in the revision guide.
These results support keeping the examples as regression checks.

For a short audit keep this comparison in the reply. If kernel transport
is the actual target, ask for a weaker sufficient condition. With $a_0$
fixed, the [worked argument](../skills/research-attempt/references/structural-moves.md#find-a-sufficient-replacement)
extends the comparison on the images to **some** target isomorphism $b_1$.
It leaves any requirement on the original $a_1$ open. A source search can
now ask for that extension with the exact field and dimension assumptions.

## Where each proposal lives

The codes follow [sections 9–16](roadmap-v5.md#p9). The workflows work in
prose. Run helpers only for relevant inputs. The last column links to
development evidence or a test for a future reader. A test case on its
own supplies no performance measurement.

| Plan | Workflow or optional implementation | Example or check |
|---|---|---|
| A1, A2, A4 | [Compare two passages](../skills/proof-audit/references/revision.md#what-the-proof-uses), their governing prose and successive substitutions. | [Four revisions](../evals/results/roadmap-v5/revisions.md) and [loss of a uniform bound](../evals/results/roadmap-v5/pairs.md) |
| A3, A5, H3 | [Inspect candidate links](../skills/referee/references/proof-uses.md), quoted annotations and earlier statements by label, content or supplied offset. JSON and local HTML are optional. | [Standalone comparison](../evals/results/roadmap-v5/README.md#candidate-passages-in-a-standalone-copy) and [identity tests](../skills/referee/scripts/test_proof_uses.py) |
| A6 | [Withdraw a claim or an exact input](../skills/research-state/references/alternatives.md) on a checked v2 ledger. Keep failed proof IDs and mark any truncation. | [Diamond and exhaustive truth tables](../evals/results/roadmap-v5/README.md#alternative-proofs) |
| B1, B2, B5 | [Reconstruct a cut](../skills/proof-audit/references/revision.md). Check the isolated inference against the source in both directions. Use the full source for validity. | [Two proposed cuts in public proofs](../evals/results/roadmap-v5/revisions.md#two-cuts-in-published-proofs) |
| B3, B4 | [Check serious concerns](../skills/referee/references/final-referee.md) against the adjudicated sentence. Separate impact from repair effort. | [Report with checked wording](../evals/results/roadmap-v5/binding-report.md) |
| B6 | Inspect bindings after [proofreading](../skills/proofread-math/references/checklist.md) or [integration](../skills/manuscript-integrate/references/integration-checklist.md). | [Staged macro, local override and authorized changes](../evals/results/roadmap-v5/README.md#an-unchanged-display-with-a-new-meaning) |
| C1, C4, H4 | [Try the last implication](../skills/research-program/SKILL.md), compare predictions and resolve consequential ambiguity with a concrete example. | [Averaging and integrality](../evals/results/roadmap-v5/research.md) |
| C2, C3, C5 | [Compare stalled arguments](../skills/research-retrospective/SKILL.md), resumption conditions, unique gains and costs. Preserve the original scores. | [Rational versus modular resumption](../evals/results/roadmap-v5/research.md#a-project-convention-and-a-deferred-route) |
| C6 | [Prepare historical questions](../evals/roadmap/history.py) with and without earlier failures. Keep resolutions separate. | [Six later witnesses and two open targets](../evals/results/roadmap-v5/history.md) |
| D1, D2, D5, D6 | [Test replacements](../skills/research-attempt/references/structural-moves.md) by implication, transfer of a proof step and inputs saved. | [Completion and mixed orbits](../evals/results/roadmap-v5/research.md) and [bounded separators](../evals/roadmap/separate.py) |
| D3, D4 | [Isolate an obstruction](../skills/research-attempt/references/structural-moves.md#other-moves-on-request) and predict a missing case. | [Frozen affine prediction](../evals/results/roadmap-v5/affine-prediction.md), [enumerations and general proofs](../evals/results/roadmap-v5/affine.md) |
| E1, E2, E3 | [Search for the exact implication](../skills/literature-check/references/theorem-search.md), compare near misses and reopen local records. | [Twelve uses, six insufficient applications and an offline case](../evals/results/roadmap-v5/retrieval.md) |
| E4, E5, E6 | [Trace a construction, source revision or citation chain](../skills/literature-check/references/theorem-search.md#follow-only-the-requested-thread) within explicit limits. | [Method history and a real correction](../evals/results/roadmap-v5/cube-sources.md) and [citation loop](../evals/results/roadmap-v5/retrieval.md#offline-response) |
| F1, F2 | [Replay a cycle and cocycle or two rank bounds](../skills/computation-audit/references/witnesses.md) over the rationals or a small prime field. | [Sage export, exact replay and corruptions](../evals/results/roadmap-v5/computation.md) |
| F3, F4, F6 | [Recheck reductions, reuse separators and challenge enumeration](../skills/computation-audit/references/finite-checks.md#challenge-an-enumeration). | [Orbit generator and independent construction](../evals/roadmap/orbits.py) |
| F5 | [Compare crossings, signs and integer shifts](../skills/computation-audit/references/finite-checks.md#koszul-signs). | [Trace](../evals/fixtures/signed-crossings.json) and [tests](../skills/computation-audit/scripts/test_koszul.py) |
| G1, G2, G3 | [Freeze intent and unfold the target](../skills/proof-audit/references/fidelity.md). Test exceptional inputs, coercions and vacuity. | [Intended statement](../evals/fixtures/formal-fidelity.md) and [Lean submission](../evals/fixtures/Fidelity.lean) |
| G4, G5, G6 | [Check the proof route, trust assumptions and diagram paths](../skills/proof-audit/references/fidelity.md). | [Build, replay and remaining assumptions](../evals/results/roadmap-v5/fidelity.md) |
| H1, H2 | [Prepare disjoint assignments](../skills/research-program/references/handoff.md#separate-assignments) and record actual inputs and supplements. | [Late counterexample](../evals/results/roadmap-v5/research.md#three-private-briefs-second-response) and [missing convention](../evals/results/roadmap-v5/pairs.md#withholding-a-convention) |
| H5 | [Link a project method](../skills/research-init/references/skill-layer.md) only within its intended scope. | [Operadic suspension](../evals/results/roadmap-v5/research.md#a-project-convention-and-a-deferred-route) |
| H6 | [Answer a clean local question briefly](../skills/proof-audit/SKILL.md) and expand on conflicting or stale evidence. | [Short and full responses](../evals/results/roadmap-v5/pairs.md#short-and-full-answers) |

## What remains experimental

The [development trials](../evals/results/roadmap-v5/README.md) use
exposed examples. The initial trials used self-review. A fresh AI reader
also assessed the two proof edits above. The historical comparison tests a fixed
arithmetic move on two sets of inputs. Source retrieval records the queries
and checked passages, with prior knowledge of the answers. These trials
cannot estimate independent discovery, expert time saved or the effect of
an additional reader. No network adapter, automatic delegation, new
ranking or required interface follows from them.

For a decision about defaults, use the [paired evaluation protocol](../evals/roadmap/README.md)
on other paper families with isolated solvers, blinded grading and expert
timings. The [screen](../evals/roadmap/screen.py) takes adjudicated grades.
Stop on an unsupported promotion, unauthorized change or disclosure. Inspect
each loss and replicate promising results before adoption.
