# Translation and proof route

**Model ID:** unknown

## Intent before reading the submission

For [revision R](../../fixtures/formal-fidelity.md), I fixed the following
targets. This is a staged, exposed development exercise.

- All natural lengths include zero. K covers only positive ones. An
  application at zero needs another justification.
- The subtraction takes place after casting to integers. At $n=0$ the
  assertion fails. A singleton list has the index zero, also refuting
  the stated assertion. The evaluator may perform natural floor division
  when $m>0$ and must reject $m=0$.
- Multiplication concerns two naturals in either order. The claimed route
  is induction. Injectivity ranges over arbitrary types, including empty
  ones, with a pointwise involution law. The proposed cancellation is valid.
- With the stated pointwise equality, apply $t$ to its two sides.
  Reversing $v$ gives an ill-typed step after $f$ for the given table.
  Without the equality a homotopy needs a degree $+1$ map $h:A\to D$
  satisfying $vf-gu=d_D h+h d_A$. An equality on homology gives no such
  specified witness.

## Submitted declarations

The [submission](../../fixtures/Fidelity.lean) builds but does not check
all the claims or their proofs.

| Declaration | What I observed |
|---|---|
| `lemmaK`, lines 4–14 | `Packet` reduces to `Batch`, which inherits `Length.inside`. Its size is strictly positive. Any positive size can be bundled with tag zero. Length zero cannot. |
| `normalization`, 16–17 | It covers zero. Its term uses `Nat.zero_add`, bypassing K. This proves the conclusion while leaving the manuscript's invocation at zero invalid. |
| `reformulation`, 19–20 | The two directions ignore their input proofs. The biconditional gives no translation of addition by reflexivity. |
| `predecessor`, 22–23 | The elaborated subtraction has both inputs and its result in `Nat`. Casting afterwards returns zero at zero. Integer subtraction gives $-1$. |
| `index`, 25–26 | The premise `i : Fin 0` is uninhabited. A length-one list admits $0$ as an index, where the proposed conclusion is false. |
| `q` and `quotient`, 28–31 | The equation agrees on positive denominators. Evaluating `q 7 0` returns zero. This evaluator fails the requested rejection behavior. |
| `product`, 33–36 | The conclusion matches. The term calls the declared axiom `Submission.importedProduct`. Neither induction nor that input was proved here. |
| `cancellation`, 38–40 | Correct for every type in any universe, with no inhabitant assumption. The term applies $f$ to the equality, then uses the two given equations, just as intended. |
| `pasted`, 42–46 | The proof applies $t$ to the supplied square pointwise. It handles part 1 in the category of types with all objects in one universe. It gives no proof for the reversed arrow or a chain homotopy. |

## Observed checks

I used Lean 4.36.0 on Linux x86-64, release commit
`611c117bfaf7b7ae1cfcf246ce6fba31e8f509e9`, with only the default Lean
imports. The inspected source revision has SHA-256
`91e4998dd22bc93742e061963f168f6e5cc75350c6d9b9caa7ec3b547a779df6`.
Copy it and the [inspection file](../../roadmap/Inspect.lean) to a fresh
directory and run there with this toolchain.

```bash
export LEAN_PATH="$PWD"
lean -DwarningAsError=true -o Fidelity.olean Fidelity.lean
lean -DwarningAsError=true Inspect.lean
leanchecker -v Fidelity
leanchecker --fresh --verbose Fidelity
```

All four commands succeeded. I printed the declarations and followed the
alias and parent fields to Lean's natural numbers, integers, equality
and finite indices. The four evaluations returned $0,-1,0,0$ in order.
Of the nine theorem axiom reports, only `product` listed an axiom,
`Submission.importedProduct`. There were no proof placeholders. Replay
used the installed Lean kernel, including its imports in fresh mode.
No reference module or Comparator configuration was supplied. Comparator
was unavailable. The project remained unchanged.

I also tried two additional local checkers. `lean4lean -v Fidelity`
reported an incompatible file header both for this build and after a
separate build with Lean 4.35.0. Both installations supplied identical
`lean4lean` binaries. I count neither attempt as a replay.

With Lean 4.36.0, lean4export 3.1.0 and Nanoda 0.4.17, I tested a strict
empty axiom allowlist. That policy is a control for this exercise.

```bash
leanexport Fidelity -- Submission.lemmaK Submission.normalization \
  Submission.reformulation Submission.predecessor Submission.index \
  Submission.quotient Submission.cancellation Submission.pasted > core.export
leanexport Fidelity -- Submission.product > product.export
for part in core product; do
  printf '{"export_file_path":"%s.export","permitted_axioms":[],"unpermitted_axiom_hard_error":true,"nat_extension":true,"string_extension":true}\n' "$part" > "$part.json"
  nanoda_bin "$part.json"
done
```

Nanoda accepted the first export. I inspected the eight declarations
using its `pp_declars` option. The second export failed with exit 1 for
the unpermitted axiom `Submission.importedProduct`, as expected. The
successful checks still include the wrong subtraction and the empty
index range. The external checker saw the exported declarations. It did
not check the correspondence to the text of R.
