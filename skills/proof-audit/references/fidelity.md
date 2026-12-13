# Does the checked object answer the question?

Use only the relevant checks. Stop at the requested library or resource
boundary. If source, elaboration or replay is unavailable, name that limit
and continue the checks supported by the supplied material.

## One formal statement

1. Freeze the informal statement with a revision and locator before considering
   a proof. Record the intended reading, domains, quantifier order, structures,
   maps, exceptions and conclusion. Compare it with the **elaborated** target,
   including implicit binders, coercions, instances and universes. A pretty
   printed signature alone can leave these unknown.
2. Follow definitions reachable from the type, including type synonyms,
   constructors, subtypes, instance constraints and inherited structure fields.
   Keep the shortest definition path for each consequential restriction and
   the explicit boundary where you stopped. Check both directions of the
   translation on the intended objects and operations. For example, a theorem
   about all modules is narrowed if its argument bundles a finite basis.
   An infinite direct sum of copies of a nonzero field exposes the omission.
3. Try to instantiate the premises at the boundary. An index of type
   `Fin 0` has no inhabitant. Test empty carriers, excluded endpoints,
   zero denominators under the actual division convention and the type
   **before** coercion. For $n=0$, natural subtraction followed by coercion
   sends $n-1$ to zero while subtraction in the integers gives $-1$.
   Distinguish an intended restriction from an accidental empty case.
   Even a checked biconditional between two provable propositions can ignore
   the meaning of every symbol.
4. Only then compare proof routes. Map informal steps to declarations, using
   an available blueprint as leads. Label each as same argument, other proof,
   assumed or unverified. Trace proof dependencies separately from type
   definitions. A proof bypassing Lemma K can settle the elaborated theorem
   while leaving the manuscript's invocation of K unexamined.
5. Report target fidelity, derivation and trust separately. Give declaration,
   project revision, toolchain, library pins, declared axioms, placeholders,
   admitted external results and observed build, replay or Comparator checks
   with commands and scope. Inspect the reference target and allowed axioms
   when a challenge exists. Distinguish a successful build from a replay.
   Use “unknown” for unobserved checks. Success conditional on an assumed
   theorem still leaves that input conditional.

For a Lean submission, first inspect the project and imports and respect
the authorized execution boundary. If permitted, use the project's pinned
toolchain in an isolated copy. Once the target reading is fixed, inspect
the declaration and each relevant definition. For example, in a scratch
module importing the checked module, replace `Project.result` below with
the actual name.

```lean
set_option pp.all true in
#print Project.result
#print axioms Project.result
```

Inspect the printed term for named lemmas as well. A theorem used by
the proof may itself have no axioms and thus be absent from the axiom
report. Follow inherited fields and coercions separately. Record the
exact module and mode for any authorized replay. Treat compiler,
elaborator and imported code as software within the trust boundary.

## One diagram

Use the approved table of objects, arrows with source, target and integer
degree, and oriented relations. Include differentials, shifts and sign
conventions if relevant. Check each consecutive target against the next
source, sum degrees and compare endpoints and total degrees **before** using
relations. Show each permitted rewrite and its context. Record a remaining
equation or missing witness at the requested level. Exhausting the permitted
rewrites proves no inequality.

For $f:A\to B$, $g:C\to D$, $u:A\to C$, $v:B\to D$ of degree zero,
$v f$ and $g u$ both run from $A$ to $D$. Reversing $v$ breaks the first
path unless its types still fit. Matching types supplies no equation.
For homological chain complexes a chain homotopy needs a degree $+1$ map
$h$ with $v f-g u=d_D h+h d_A$. An equality on homology alone supplies
no such specified witness. A chosen square homotopy still leaves any
required higher coherence on adjoining squares to check.
