# Summary

**Model ID:** unknown

The changes of basis give equal ranks. Two stronger statements fail in
this version of *Changing bases and computing ranks*. The transport proof
compares kernels while the displayed lemma compares images. The rank
formula adds nullity.

I checked the four prepared units and both source files in all five
lanes at expanded source `021cd183c11439259b6b7690a5493b7a28ba1349557deeed7658a45d5f0f7ac1`.
I read the TeX definitions directly. Preparation is lexical. There was no
external dependency or build check. This was sequential self-review with
prior knowledge of the fixture and its defects. The reconstruction through
line 28 was retrospective. No independent reader or confirmed model settings
were available.

# Main mathematical concerns

**Rank, `paper.tex:28`.** The formula for the common rank fails on the zero map of a line.

```latex
We have $\operatorname{rank}f=\operatorname{rank}g=\dim V+\tau(f)$.
```

Take $a=b=1$ and $f=g=0$ on $\mathbb R$. This satisfies the relation
at lines 16–17. Both ranks are zero, while the formula gives $1+1=2$
using line 34. This affects the main theorem. The equality of ranks
survives because $g=bfa^{-1}$ implies
$\operatorname{im}g=b(\operatorname{im} f)$. Rank-nullity gives the value with a minus sign.

**Transport, `paper.tex:19`.** The specified map $a$ need not identify the two images.

```latex
We have $a(\partofmap f)=\partofmap g$.
```

The operator at this use means image by `notation.tex:1`. On $\mathbb R^2$
take $f$ to be projection onto the first coordinate axis, $a$ the identity,
$b$ the swap and $g=bf$. Both changes of basis are invertible and $bf=ga$.
The left side is the first axis and the right side is the second.
Lines 22–23 do prove the corresponding kernel equality by injectivity of
$b$ and surjectivity of $a$. The redefinition in the group at line 35
is local. The rank proof at line 31 works independently of this lemma.

# Other mathematical concerns

None.

# Exposition and organization

At `paper.tex:28` the reader must guess what $\tau$ means. The definition
at line 34 resolves this. Introduce nullity before the theorem. A space
is also missing in `Thecommon` at line 26.

# Claim and scope assessment

The abstract accurately identifies the quantity being studied. The proof
supports equality of the ranks under the stated assumptions. The numerical
formula needs the correction above. I did not assess priority.

# Questions for the authors

What does $\xi$ denote in `paper.tex:36`? I found no definition in either
file. Supply the definition and justify invariance under the two changes
of basis, or omit this assertion.

# Suggested revisions

First correct the single sign in the theorem. For Transport, stating the
kernel equality would retain the proof. If image transport is intended,
use $b$ and prove it by taking images in $bf=ga$. Confirm the intended
operator before making a global change. Settle the extra invariant and
move the definition of nullity.

# Overall assessment

The main calculation can be repaired locally. The two transport statements
have different meanings and require a decision about which to retain.

<!-- referee-v2 reconciliation ba2a2df73a6c9f1a9b48391764ec0fd5a30687c512f8ddf22e451716460d9765 -->
