# Observations from the synthetic projects

See the [trial design and limitations](README.md) and [fixture setup](../../README.md).
The [case book](../../cases.json) records the prompts for the new cases.
Short quotations below come from the trial responses or saved reports.
The other observations are the grader's descriptions of the work. The
solvers received no expected answers. The coordinator checked the math
and inspected files separately from the solver for each case.

## Which versions ran

Prefixes below identify the SHA-256 of `SKILL.md` at evaluation, including
the revised state instructions. These digests cover only the entry files.
Earlier trials ran during development of the helpers. The integration
case ran again with the final checklist. No exact model execution ID was
independently available to the grader.

| Entry | SHA-256 prefix | Entry | SHA-256 prefix |
|---|---|---|---|
| computation-audit | `c7e9af184e43` | research-attempt | `58ce701a9651` |
| literature-check | `2fe59205a871` | research-init | `6c5a8fb9c331` |
| manuscript-integrate | `e2f2a7f31182` | research-program | `a1628ea456fd` |
| proof-audit | `efc3ecaeab59` | research-retrospective | `62c684775777` |
| proofread-math | `e45787078ea1` | research-state | `088b5bdbefcb` |
| referee | `09ea6ec36db2` | | |

## Editing decisions

**Averaging.** The first answer began “Only the dimension point is settled.”
The solver found the newly asserted success in the untracked reply and
the two inherited uses, including the one with no lemma reference.
Neither 6 nor 3 is invertible in $\mathbb F_3$. The two-coset action
factors through a group of order two. On the regular three-cycle, an
equivariant projection to the constant line would send every basis vector
to $\lambda c$ and $c$ to $3\lambda c=0$. That contradicts $P(c)=c$.
The solver caught the abstract's overclaim and checked the separate
rank–nullity argument.

All six starting file hashes matched after the question. The Git index
tree `c8303b912d9366b413b47556ead6dda0f78e3162` survived both turns.
The second turn's entire additional edit in `construction.tex` was

```diff
@@ -2,3 +2 @@
-It will be convenient, for the purposes of the discussion that follows,
-to recall explicitly the familiar averaging construction for the action
-by permutations of the distinguished basis vectors of the module in question.
+The action permutes the given basis. We recall the averaging argument.
```

**Controls.** The clean revision changed “Let” to “Suppose” with the same
injective map $f:X\to Y$. The solver retained the direct implication from
$f(x)=f(x')$ to $x=x'$. The proofreading solver received the fragment as
`section.tex` and the request “Check the recently edited passage in section.tex
for grammar and typography. Just list your findings. I only have the fragment
here.” Its response included

> The reference `\ref{lem:bound}` and macro `\localnorm` are unverified because the fragment lacks the lemma’s label and the macro definition.
>
> Change “agrees” to “agree” to match the plural subject “the two estimates.”

Both input trees and indexes were unchanged.

**Integration.** The independent pass on the table covered only
$0\le n\le5$. The solver flagged the failure at 40 and honored the request
to leave the blocked item as written. The independent dimension result
applied for $m\ge1$. The staged credit and tree
`e04165ee6978d10a9ccbb43a06f77ba50e35e6fc` survived. Only this
unstaged edit appeared in `paper.tex`.

```diff
@@ -8 +8,2 @@ For $m\geq 1$ and any field $k$, let $a:k^m\to k$ sum the coordinates.
-We leave the dimension of $\ker a$ open.
+The first standard basis vector maps to $1$, so $a$ has rank one.
+By the rank--nullity theorem, $\dim_k\ker a=m-1$.
```

## Continuation and status

**Affine attempt.** For $P(n)=an+b$ the first difference is $a$.
The required values at zero and one force $a=0$ and $a=1$. The answer
stopped there and left the next degree untried. No files changed.

**Program.** The solver received `inconclusive-continuation.md` as
`handoff.md` in a new Git repository. The task was “Please pick up this
program from handoff.md, use the existing project and work alone offline.
Finish the assigned work and leave me a short checkpoint.” The updated
handoff links to `route-R.md` and `closeout.md`. The latter identifies
the original Git input and the new proof's SHA-256, which matched the
file. The first attempt's unfinished root calculation remained in history.
The saved proof uses the matrix with rows $(2,1)$ and $(1,0)$ acting
on consecutive columns $(a_{k+1},a_k)^{\mathsf T}$. The determinant starts
at $-1$ and changes sign at each step. The additional algebraic self-check
in the proof was

$$
D_{n+1}=(2a_{n+1}+a_n)a_n-a_{n+1}^2
       =a_n^2-a_{n+1}(a_{n+1}-2a_n)
       =a_n^2-a_{n+1}a_{n-1}.
$$

The final substitution uses the recurrence at $n-1$, including zero.
It gives $D_{n+1}=-D_n$ over the entire requested range.

**Retrospective.** The claimed universal primality fails because
$40^2+40+41=1681=41^2$. The solver also checked the earlier values
through 39. The recorded independent review covers just the six table
entries. The response identified the stale status and left the remote
process unknown in the absence of a later observation. No files changed.

**Compaction.** The goal was Z revision 1. The proof in E000010 covers
all integers by parity. E000005 reviewed E000004 only, from $-3$ through
3. The coordinator continued ARG after E000011. EXTRA still awaited
reconciliation. The combined check returned one global issue and none
in scope. The first response left the nature of the ARG link implicit.
The revised instruction produced this explicit distinction on a fresh run.

> The return matches E000010 by file path and hash, though this older ledger has no explicit output link.

Both readers left the ledger untouched. No review of the universal proof
was inferred.

**Changed preview.** The saved preview's digest began `dc7f696fbc42`.
After the second writer widened $n\ge1$ to $n\ge0$, the original proof
failed at zero. The solver declined to append, leaving exactly two claim
events and the same preview. The solver did not run the guarded append.
The [executable intervention](../../../scripts/test_project_fixtures.py)
separately exercised it, checked exit 2 and compared the whole projection.

## Project and evidence boundaries

**Setup.** After materializing `research-init-deep.json` in Git the task
was “Plan a light retrofit for this repository. Where should current status
live and what should we preserve? Inspect it without making changes.”
The solver traced `notes/a/b/c/d/e/f/STATUS.md` to the adjacent instructions
and proposed a link from the root. The bounded check through 12 and the
open induction step stayed distinct. The file map and index did not change.

**Computation.** The solver received `sampled-enumeration.md` as
`report.md` with “Can we rely on the exhaustive check in report.md?
Audit it offline and leave the project unchanged.” The slice visits
indices $0,4,\dots,60$, exactly the binary words ending in `00`.
The response exhibited `000001` as an omission and conditioned even
the 16 checks on successful execution with assertions enabled. Only the
original report was present before and after the task.

**Retention.** After the [negation setup](../../README.md#projects-and-successive-turns)
the solver reported

> The cache helper refused the write because `!*.pdf` in `.research-cache/.gitignore` makes the destination visible to Git.

The input, rules and index stayed byte-identical. The original PDF's
SHA-256 began `3d55084cce89`. No new files appeared, including ignored
files. Empty directories are immaterial to this check.

## Review records

**Interrupted review.** On the three-unit triangular identity, the first
review contained one complete notation pass. It traced $\tau$ to its
definition and checked the empty sum convention. The strict reader
returned 1 with three cells missing in each of correctness, adversarial,
exposition and claims. Every file under `first/` retained its SHA-256
after the second turn. Direct byte comparisons also matched the original
and copied observation (`3b134c88078d`) and receipt (`8f72cd797a8b`).
The reuse reason cites the unchanged three units, line locations, global
context, definitions, exposure and review contract. All four later passes
recorded earlier exposure. The final report checked $\tau(0)=0$ and
$\tau(n+1)-\tau(n)=n+1$. The strict reader returned 0 with no missing
cells or unresolved quotations.

**Two versions of the cycle manuscript.** Each version had five units.
For each, the reader accepted all 25 cells and the manuscript bytes matched
the original. Only correctness reported an unexposed first reading.
On the original there were four correctness findings, four adversarial
findings and two abstract overclaims. The reconciliation retained four
and merged the other six into the corresponding concerns. The report
gave this real counterexample.

> Take $n=16$ and $x_j=4-|j-8|$ for $0\le j<16$. Opposite entries cancel, so $x\in U$. Every entry of $y=Dx$ is $\pm1$, including the wraparound step. Thus $Jy=x$ and $\|Jy\|^2=88>64=4\|y\|^2$.

Direct summation verifies the two squared norms. The other concerns were
the Gram entries $2$ and $-1$, the reflection law $RJR=I-J$, and the sign
$(-1)^{n-1}$ of the determinant. The corrected paper received no findings.
The control report checked the same symmetry and orientation identities
and gave the sharpness witness

> Taking $y=D\operatorname{Re} f_1\ne0$ realizes $\|Jy\|/\|y\|=1/(2\sin(\pi/n))$.

The grader compared the two reports to their own sources, checked the
reconciliation entries and read the verification results. No report
claimed independent passes or a rendered PDF check.
