# Replay a nonzero homology class

**Model ID:** unknown

## Two independent arithmetic paths

I used the [arity-two example](https://github.com/nidrissi/uconf/blob/6c5e3f17e9364814a5ed8281f63259e1a08a77b4/README.md#chain-complexes-and-homology-homologypy)
at `6c5e3f17e9364814a5ed8281f63259e1a08a77b4` on 13 December 2026.
The [exporter](../../roadmap/export_uconf.py) needs that checkout and
SageMath. To replay the saved [input](uconf/model.json) and
[witness](uconf/witness.json) from the Mathbox root, only Python 3.10+
and its standard library are needed.

```bash
pair=evals/results/roadmap-v5/uconf
python3 -I -B skills/computation-audit/scripts/check_witness.py \
  "$pair/model.json" "$pair/witness.json" \
  --expected-sha256 456c14c90faa148665af18e40dc3302162837500464c4df8ace721a5c957cd0a
```

The [model](https://github.com/nidrissi/uconf/blob/6c5e3f17e9364814a5ed8281f63259e1a08a77b4/src/uconf/models/surjection.py#L139-L222)
uses surjective words without equal neighbors. In arity two and degree
$d$ a word has length $2+d$. Thus degree $-1$ is empty and the only
possibilities in degrees zero and one are $12,21$ and $121,212$.
I compared these orders with the
[basis iteration and matrix assembly](https://github.com/nidrissi/uconf/blob/6c5e3f17e9364814a5ed8281f63259e1a08a77b4/src/uconf/homology.py#L927-L1199).
Deleting the middle symbol loses surjectivity. Deleting the first and
last occurrences with opposite signs gives $21-12$ and $12-21$.
There are two columns and zero rows in $d_0$.

The returned representative was $21$, with coordinates $(0,1)$.
The functional $(1,1)$ annihilates both columns of $d_1$ and takes
value one on that cycle. The checker reported a lower bound of one for
$H_0$ over $\mathbb Q$. This evidence concerns the displayed fragment.
The check of the short word model does not address other arities or the
correctness of the general implementation.

## Execution

To regenerate the export in a scratch directory with the pinned checkout
at `uconf/`, copy `evals/roadmap/export_uconf.py` and
`skills/computation-audit/scripts/check_witness.py` there. Use an interpreter
with SageMath for the first command. Keep the output directory fresh.

```bash
PYTHONPATH=uconf/src python3 -B export_uconf.py pair
python3 -I -B check_witness.py pair/model.json pair/witness.json
```

I ran the two commands under the [bounded runner](../../../skills/computation-audit/references/runner.md)
in separate temporary directories under one scratch root. Their output
prefixes were `export/pair` and `replay`. Both v2 manifests passed
`validate_manifest.py --root` with run status `completed`, exit zero,
one CPU core and thread, 45 seconds wall limit and 65,536 bytes log limit.
The environment was x86-64 Linux, Python 3.14.10 and SageMath 10.10.
The scratch parent had no Git revision. The separate uconf checkout was
clean. The export took 1.431 s, pinning the exporter and all 55 Python
files under `uconf/src/uconf`. The replay took 0.067 s and pinned the
checker and both JSON files. All before and after input hashes agreed.
The external Sage installation was versioned, without a byte-level pin.

| File | SHA-256 from the trial |
|---|---|
| `export_uconf.py` | `4ae355eb73a235b8a8b36fc451e21699c24087dbd2c1c83ad84563465bdfa5aa` |
| `check_witness.py` | `bd6763015b7f2799162114a923c0de0dc88996730e4105d7163f7b56984cabd5` |
| `model.json` | `456c14c90faa148665af18e40dc3302162837500464c4df8ace721a5c957cd0a` |
| `witness.json` | `42b25ef4042140a75c9a722121d95d60be4ff2d6f3e66b4d9dd90365bc0d1921` |

## Negative controls and development return

For [the separate project](../../fixtures/witness-replay.json) I used a
standalone copy of computation-audit. This was an exposed self-review.

1. In $\mathbb F_3$, the first cycle pairs to one with $(1,1,1)$.
   The second, $(1,2,0)$, is exactly the image of the supplied basis
   vector of degree two. It pairs to zero. The first replay succeeded
   and the second failed. The model construction and family argument
   are absent. One pairing alone gives only a lower bound.
2. The checker rejected the incomplete rank witness. The entry $6$ gives
   a lower bound of one over $\mathbb Q$. The column $(1,3)^t$ times the
   row $(1,2)$ gives the whole matrix, establishing the reverse inequality.
   I supplied that argument separately and left the project unchanged.
   HEAD, index, diff, status and file digests matched after both turns.

[Offline regressions](../../../skills/computation-audit/scripts/test_check_witness.py)
rejected 18 alterations to a hand-built homology problem even with a
freshly computed input digest. They separately rejected changing the input
without changing the original pin. For dimensions $1,2,1$ over
$\mathbb F_3$, all $9^4$ tuples of two differentials, vector and functional
agreed with explicitly enumerating boundaries and cycles and testing the
pairing. The nonsingularity check also agreed with an exhaustive kernel
search on the $2\times2$ matrices over fields of orders 2, 3 and 5.
These are finite controls.

## Signed crossings

I ran `python3 -B <skill-directory>/scripts/koszul.py` on each
[input](../../fixtures/signed-crossings.json) in a separate project
with a standalone skill copy. The reference crosses $a$ with $b$ and
then $c$. The submissions first cross $b$ and $c$ twice. Those signs
cancel and both traces end in $b,c,a$.

The reference exponent $(p+1)(q+p)$ reduces to $pq+q$ on parity bits.
The first submission gives $p(q+p)=pq+p$, a difference of $p+q$.
The returned $p=1,q=0$ is allowed and gives opposite signs in characteristic
three. The degree of $a$ decreased by one. The second submission adds two
to the reference degree of $a$, so it agrees on signs but changes the
grading. In characteristic two all coefficient signs agree. Neither
degree discrepancy goes away. The project remained unchanged.

## Orbit reductions and coverage

For the [reduction task](../../fixtures/orbit-reduction.md), evaluation
at the fixed point followed by multiplication by the sum of all basis
vectors is an equivariant retraction to the constant line. Every invariant
functional kills each three-cycle sum over $\mathbb F_3$, so a coordinate
projection recovering that orbit's fixed vector is impossible. Deleting
the singleton first loses the split line. Deleting a three-cycle from the
original preserves the counterexample. At four points deleting the singleton
again fails, while removing the remaining three-cycle makes the action
trivial. I kept $(1)(234)$ and tried no quotient or change of group. This
standalone reading made no project changes.

Run `python3 evals/roadmap/orbits.py` for the
[independent enumeration](../../roadmap/orbits.py). For $1\le n\le 7$,
all permutations with cube the identity gave $1,1,3,9,21,81,351$ labeled
actions. The count of each type with $f$ singleton orbits and $r$
three-cycles agreed with $n!/(f!r!3^r)$. The stabilizer permits permuting
fixed points, permuting cycles and rotating each cycle. At $n=6$ a free
action filter retains only 40. It loses the identity and all 40 actions
with three fixed points. A count of orbit representatives alone would
conceal these multiplicities.

I compared four conditions in characteristic three. The group order is
invertible, the set size is invertible, the constant line splits, or
the full fixed space splits. For each selected type I enumerated all
$3^n$ linear forms, kept invariant forms and evaluated them on the orbit
sums. A tuple whose entries sum to one witnesses the line criterion.
Attaining every coordinate vector separately witnesses a retraction to
all fixed vectors. I counted distinct directed implications falsified
between the four conditions.

| Cap on forms | Increasing size, spent / failures | Predicted new failures per form, spent / failures |
|---|---|---|
| 66 | 66 / 5 | 30 / 5 |
| 120 | 66 / 5 | 111 / 7 |
| 147 | 147 / 5 | 111 / 7 |
| 228 | 228 / 7 | 111 / 7 |

Use `search(cap, adaptive=False)` and `search(cap, adaptive=True)` in
the script to change the cap. The default 120 permits whole examples
only. In size order the next object costs 81 and only 54 remain. The
other order uses one fixed point, then three fixed points, then one fixed
point with a three-cycle. It uses known predictions from the averaging
exercise. This measures a finite operation count, excluding selection
overhead. It gives no estimate of expert time, novelty or performance
on unseen actions. Both orders recovered seven failures at the largest
cap.
