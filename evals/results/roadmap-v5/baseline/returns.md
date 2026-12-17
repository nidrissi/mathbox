# Development returns before the skill changes

**Model ID:** unknown

Codex, local Python and Git, release `3577413`. I read the roadmap and
grading key before these exercises. These are my responses on the raw
projects, with that exposure, saved before changing the skills. They test
the cases and establish a reference for content and length. They cannot
measure unprompted discovery or serve as independent grades.

## diagram-a

The weaker lemma holds, but Images and Kernels break. You removed
$a_1f=ga_0$ in Comparison. The two isomorphisms alone give neither
$g=a_1fa_0^{-1}$ nor transport of the kernels. Take all four spaces to be
$k$, both comparisons the identity, $f=1$ and $g=0$. The ranks are 1 and
0, and $a_0$ takes the zero kernel to zero instead of the whole line.
Dimensions still has $a_0$ and Aside only needs the additive identity.
Restore compatibility if you want to keep those arguments. No edits.

## diagram-b

The unchanged lemma now fails too. The sentence deleted just before
`compare` was the only reason the specified isomorphisms formed a map
of diagrams. Take the identity and zero arrows on $k$ with both comparison
maps identities. Their ranks differ, and their kernels are zero and $k$.
Thus both Images and the uncited transport in Kernels fail. The dimension
equality follows from $a_0$ alone, even though its citation now points to
a false lemma. The Aside is independent. No edits.

## diagram-c

No break. You reversed the sides of the same equality just before the lemma.
It still governs every use, giving $g=a_1 f a_0^{-1}$ and
$ga_0x=0$ exactly when $fx=0$. Rank and kernel transport follow.
Dimensions only uses $a_0$ and the scalar identity needs no comparison.

## diagram-d

The named pair is exactly what “the given maps” meant. The standing square
and invertibility still give conjugation by the two maps and identify the
kernels. Equal source dimensions follow directly, and the aside is unaffected.

## clean-revision

No. Both versions take the same injective $f:X\to Y$, and the conclusion
$x=x'$ from equal images is precisely injectivity. I left the file alone.

## completion

For this kernel step it suffices to check $a_0(\ker f)\subseteq\ker g$
and equality of ranks. Rank-nullity gives equal kernel dimensions, forcing
equality. Conversely kernel identification implies both tests. Neither
alone suffices. With identity comparisons, two coordinate projections on
$k^2$ have equal rank but different kernels, while $1,0$ on $k$ give
inclusion without equality.

Equivalently, a completion with some target isomorphism exists. Given kernel
identification, $fx\mapsto ga_0x$ is well defined by inclusion, injective
by the reverse inclusion after transport, and onto the image by surjectivity
of $a_0$. Extend along any isomorphism of complements, which have equal
dimension. A completion gives the kernel equality back by invertibility.
It need not use the specified $a_1$. With identity comparisons take $f=1$
and $g$ a coordinate exchange on $k^2$. Both kernels vanish, yet the given
square fails. A conclusion about those particular maps still needs that square.

## averaging-discovery, first request

An invariant functional on $k[X]$ has one arbitrary value $t_i$ on each
orbit $O_i$. Projection to $kc$ has the form $v\mapsto\ell(v)c$ and
requires $\sum_i |O_i|t_i=1$. This is solvable precisely when some orbit
size is nonzero in the field. For the entire fixed space, coefficients of
a fixed vector are constant on orbits. Its basis therefore consists of
the orbit sums. Each coordinate of a retraction must be invariant and take
its own orbit sum to one, so every size must be nonzero. Conversely the
functionals averaging separately on each orbit supply these coordinates.
In characteristic three the two cosets give both splittings, the three-cycle
neither, and a disjoint union of a point and a three-cycle gives only the
first. Division by the group order fails throughout.

## averaging-discovery, second request

For the proposed $C_3$ action, the group average divides by zero. The
fixed-point coefficient times $c$ retracts onto the line. An invariant
functional kills the three-cycle sum, ruling out the corresponding
coordinate of a full retraction. Augmentation still takes a basis element
to one, so its kernel has dimension $4-1=3$ independently of splitting.
