# Structural moves for difficult research routes

Read only the moves relevant to the current obstruction. Each should produce
an actual map, invariant, lemma or counterexample test, not an analogy.

| Obstruction | Candidate mathematical move | Decisive obligation |
|---|---|---|
| Agreement only in a bounded range | Isolate an induction, generation, connectivity or vanishing mechanism uniform in the parameter | Cover every remaining case and all exceptional regimes |
| Objectwise equivalence without compatible maps | Construct the comparison functor or diagram and its first coherence obstruction | Naturality/higher compatibility at the level used |
| Homology agreement used for a homotopy claim | Search for operations, local systems, extensions or k-invariants invisible to that homology | An invariant that separates the claimed homotopy types |
| Rational argument needed in characteristic p | Expose division, averaging, exactness or semisimplicity steps | Test primes dividing denominators or stabilizer orders |
| A spectral sequence stops giving information | Identify a possible differential, convergence obstruction or extension class | Nonzero source/target and compatibility with the claimed invariant |
| A local model appears invariant | Identify omitted gluing, tangential or monodromy information | A compatible global reconstruction or witness where it fails |
| The same lemma blocks all routes | Strengthen the input construction or weaken the intermediate lemma | Preserve the original target and prove the new intermediate suffices |
| A computed pattern persists | Derive a recurrence, symmetry, operation or presentation from definitions | Prove its hypotheses instead of extrapolating |

Start counterexample searches from the exact hypotheses. Vary one structural
feature at a time: connectivity, coefficient prime, torsion, action, completion,
dimension, boundary or finiteness. Check that the proposed invariant is invariant
under the equivalence notion being tested. Verify the witness belongs to the
allowed class before minimizing it. “Smallest found” needs a stated search order;
global minimality needs an exhaustive argument over all smaller cases.

For dual targets such as prove invariance or find a counterexample, do not let a
successful bounded result erase the opposite search. Ask what data the proof
uses and which data the proposed invariant can still see. If every candidate
invariant factors through already invariant data, change the invariant before
enlarging the brute-force range.

## Reuse a separating example

When useful, keep an example with the authorized attempt record. Give
the generator or explicit object, parameter bounds, hypotheses, equivalence
convention, checked invariants, failed implication, cost and exact check.
Keep failures of the search procedure separate from mathematical failures.
Reserve unseen families for later testing.

Before extending a size bound, compare competing predictions on small
examples. For a fixed budget, prefer an affordable example separating
more unresolved predictions per unit cost. Preserve unknown predictions.
Verify every reused witness under the current conventions and report
the observed result even when a prediction failed. Charge construction,
review and unsuccessful checks to the comparison.

For example, over $\mathbb F_3$, one fixed point and two three-cycles
separate splitting the constant line from splitting the full fixed space.
For a nontrivial $C_3$-action, try deleting a whole orbit. Removing the
fixed point loses the splitting of the line. Deleting one cycle preserves
all the hypotheses and the failure. Removing the remaining cycle leaves a
trivial action and loses the failure too. Keep the four-point example and
state which reductions were tried. Minimality under these deletions alone
does not address quotient operations or changes of group.

## Find a sufficient replacement

Write what a failed construction has to deliver. Parameterize admissible
substitutes, derive the constraints and solve them if possible. Test a weaker
condition against the exact downstream use and against the original lemma.
Do not start a second route outside the assignment.

**Worked comparison.** Let $f:F_0\to F_1$ and $g:G_0\to G_1$ be maps of
finite-dimensional vector spaces over the same field. Fix isomorphisms
$a_i:F_i\to G_i$. Suppose the attempt to show $a_1 f=g a_0$ has stalled.
For the kernel step try two weaker conditions.

- $a_0(\ker f)\subseteq\ker g$ together with equal ranks. Rank-nullity
  gives equal kernel dimensions, forcing equality. Conversely identification
  of the kernels gives both tests.
- Some isomorphism $b_1:F_1\to G_1$ satisfies $b_1 f=g a_0$. This gives
  the kernel equality by invertibility. Conversely define $b(fx)=g(a_0x)$.
  Inclusion makes this well defined, equality makes it injective, and
  surjectivity of $a_0$ gives all of $\operatorname{im}g$. Choose complements
  of the images. Equal ranks and isomorphic targets give equal dimensions
  of these complements. Extend by any isomorphism between them.

With identity comparisons on $k^2$, take $f$ the identity and $g$ a swap.
Both candidates hold but the prescribed square fails. Equal rank alone
fails to transport kernels for the two different coordinate projections
to $k$. Inclusion alone fails for $1$ and $0$ on $k$. Keep $a_0$ fixed
in every test. Completion gives no canonical choice, larger diagram
coherence or conclusion about the specified $a_1$.

## Other moves on request

Use just the move that addresses the current obstruction.

- **Nearby statements.** Vary one condition at a time. Draw only proved
  implication arrows. Mark failed arrows with admissible witnesses and
  unknown ones as open. For $P\Rightarrow Q$, truth travels forward and a
  counterexample to $Q$ travels backward on the same admissible object.
  Failure of $P$ alone says nothing about $Q$.
- **An invariant.** Isolate the residual term. Compute how it changes under
  each allowed choice. If changes lie in a subgroup, test the class modulo
  that subgroup. Prove invariance under the actual equivalences, including
  relabelling. Check whether vanishing is necessary, sufficient or both.
  Keep it if it distinguishes objects with the same old data, improves a
  bound or removes a proof obligation. Give the pair or improvement.
- **A missing case.** Arrange four to six checked results by two independent
  axes such as coefficient regime and equivariance. Keep the exact hypotheses
  and proof inputs in each cell. For an empty cell name the first step
  that stops working, predict a mechanism, and try a repair or falsifier.
  An empty cell gives no evidence of novelty.
- **Transfer.** Recover the source derivation and translate objects, operations,
  maps, exceptions and the decisive step. Verify the commuting comparison
  or produce a counterexample. To transfer averaging, locate the inverse of
  the group order. At a prime dividing that order, solve the equivariance
  and retraction equations directly before drawing any conclusion.
- **Simplification.** Only on a research request, compare old and new proofs
  of the same target. Name independent inputs eliminated, new outside results,
  hypotheses still used and what a reader must reconstruct. A shorter appeal
  to a stronger theorem can add obligations. Dropping unnecessary naturality
  can remove one, provided the last implication survives.
