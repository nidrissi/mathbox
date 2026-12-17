# Checking revised proofs

**Model ID:** unknown

I tried the proposed proof-audit contract in a separate project per
revision. These are exposed development readings. I had seen the prior
answers and the worked comparison. I checked the actual diff and the
numbered TeX sources. The following responses include my scope decisions.

## A

Lines 7–10 still prove the weaker lemma. They lose the equation at
HEAD line 9 needed for the conjugation on line 16 and the implicit kernel
transport on line 18. Take both comparison maps to be identities on $k$
with $f=1$, $g=0$. These meet the new assumptions but the ranks are 1 and
0, and the kernels are zero and $k$. Line 20 uses only $a_0$. Line 22
mentions the lemma just for contrast. Restore the square to keep both
arguments.

## B

Deleting HEAD line 9 breaks even the unchanged claim at line 10.
Identities on $k$ need not identify the arrows $1$ and $0$. This example
also refutes equal ranks (line 16) and kernel transport (line 18).
Line 20 can cite the isomorphism at line 8 directly. The scalar identity
at line 23 stands alone.

## C

The equality at line 9 changed sides and still governs the entire argument.
It gives both the rank formula on line 17 and $ga_0x=0$ iff $fx=0$ on
line 19 since $a_1$ is invertible. Source dimensions agree by $a_0$ and
the aside uses no comparison.

## D

Line 11 now names the same pair. Line 9 still makes it a diagram
isomorphism, so it transports both images and kernels. Equal dimensions
already follow from the source isomorphism and the aside is independent.

## Clean revision

No assumption was lost. Line 3 keeps the same injective $f:X\to Y$,
exactly the hypothesis needed on line 4.

## Two cuts in published proofs

I tried the following shortenings on the linked Stacks Project passages
on 13 December 2026. The changes are hypothetical. I checked the original
passages in full before adjudication, so the first-reader checks are
retrospective. These are local decisions about the proposed replacements.

1. In [00DV, proof of (8)](https://stacks.math.columbia.edu/tag/00DV),
   replace the construction with a reference to (6) on the generator map.
   **Accept.** Reconstruct the map $R^n\to M$ by $e_i\mapsto x_i$.
   The images generate $M/IM$, so the induced map modulo $I$ is onto.
   Both finiteness of $M$ and the radical condition in (6) are present
   in (8). Surjectivity is exactly the missing implication. Part (7)
   alone would only give generation after localization.
2. In [0BRH, proof of the first assertion](https://stacks.math.columbia.edu/tag/0BRH),
   replace the sequence by “This follows by right exactness of tensor.”
   **Reject this justification.** The consumers need injectivity and the
   full kernel of $x\mapsto(\sigma x-x)_\sigma$ after base change.
   Right exactness alone cannot preserve a kernel. For example tensoring
   multiplication by two on $\mathbb Z$ with $\mathbb Z/2$ kills an
   injection. This tests the proposed rule. It violates flatness and
   cannot refute the theorem. A checked bridge is that flat base change
   preserves the kernel of this difference map, which is exactly the
   invariants. The second assertion uses different inputs.

The useful extra information in B was the exact replacement for the
failed citation on line 20. The published examples also distinguished a
valid shortcut from a true conclusion with an inadequate justification.
Keep the paired passages selective. The clean response fits in one
paragraph. No human reading times, independent scores or improvement
estimates were collected here.
