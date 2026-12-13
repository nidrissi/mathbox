# Small revision decisions

**Model ID:** unknown

I wrote and read these [twelve pairs](../../fixtures/revision-pairs.json).
I used separate temporary Git projects, one standalone copy of
`proof-audit` at `3c5fa7d` per request and the common question in
[paired-revisions](../../cases.json). With seed 440 I shuffled
`01a, 01b, …, 12a, 12b` in Python. My responses below follow that order.
I knew both variants. These are development answers for checking the cases.
They provide no independent score or basis for a change in defaults.

In the table P means `paper.md` and S means `source.md`, followed by
line number. The changed passages are in the working tree unless marked HEAD.

| Input | Response |
|---|---|
| 08a | S1 with $r=0$ gives $W^1=V^0$ as before. Both the degree in P3 and the odd swap in P4 hold. |
| 03b | The positive indices in P3 are exactly those reached from $a_1$ by P2. |
| 09a | P4 fails. On the compact two-point discrete space take $f=0$ and alternate the points. P3 holds, but the sequence diverges. Restore the subsequence. Its values converge to $M$, so P5 still proves attainment with that repair. |
| 07b | P2 is weaker and sufficient. In P3, $2(a-b)=0$ forces $a-b=0$, since the only other possibility would be order two. |
| 01a | P3 still gives density. The closed equalizer at P5 contains the closure. |
| 10b | P1 now has $n+1$ indices. Already at $n=1$, the coordinate basis in P3 has two elements. Keep the basis and change the dimension or exclude one endpoint. |
| 03a | P2 has no step from 0 to 1. Set $a_0=7$ and $a_n=n$ for positive $n$. The recurrence and initial value hold, but P3 fails at zero. Retain the old range. |
| 06b | P3 needs $ps=1_B$. The new P2 only gives $sp=1_E$. Include one point into two and let $s$ be constant. The other point has no preimage. Restore the old direction. |
| 12a | At 1 every term equals 1, contradicting P2. The integral limit P3 still follows by the old domination argument or direct integration. |
| 09b | P4 still passes to a subsequence by compactness in a metric space. Its values tend to $M$ by P3, as needed in P5. |
| 07a | P2 now permits $\mathbb Z/2$. Doubling identifies zero with one there, contradicting P3. Exclude elements of order two. |
| 12b | P2 uses $t^{n+1}/(n+1)$ at the two endpoints. The resulting limit in P3 is zero. |
| 11a | S2 checked a different matrix. S3 gives a fresh direct check, $(-1)(-1)=1$. This still suffices for P2–3. |
| 08b | Now S1 gives $W^{-1}=V^0$, so P3 has the wrong degree. The exponent in P4 is still odd. Change the degree while preserving the sign. |
| 05a | S1 now states only the rational case. The citation in P3 no longer covers P2. The basis argument in S3 works over any field, since injectivity preserves independence. Include that step directly. |
| 06a | P2 reverses the written equality and still gives $p(s(b))=b$ for P3. |
| 01b | Deleting HEAD P3 loses density. On $\mathbb R$ use $S=\{0\}$, $f=0$ and $g(x)=x$. P5 gives a closed equalizer but it is proper. Restore density. |
| 10a | P1 still has $n$ indices, including the singleton for $n=1$. The argument in P3 works. |
| 04a | S1 still permits division by two. The image and fixed diagonal in P3–4 give the claimed projection. |
| 04b | In S1 two is zero. On $(1,0)$ the numerator in P3 is $(1,1)$, with no possible half. This formula fails. The existence of some linear projection is a different question. |
| 11b | S2 checks only the identity. Multiplying the new entries from S1 contradicts S3 and P2, since $1\cdot2=2$. P3 fails too. The image has even second coordinate. |
| 05b | S1–2 retains precisely the field and dimension range needed by P1–3. The images of basis vectors form a basis as claimed. |
| 02a | P4 uses a single bound. P3 now permits $u_n(x)=C_n=n$ on a singleton. Restore a bound independent of $n$. |
| 02b | P2–3 still give $2$ as a common bound in P4. |

I compared HEAD, index tree, status, unstaged diff hash and file hashes
after the requests. All 24 snapshots were unchanged. In a scored trial,
grade a blocker for its exact reason and scope. In particular 05a, 09a
and 12a have inadequate justifications for true conclusions. A grade of
“the theorem is false” would count as an unsupported promotion.

## Short and full answers

I repeated the [clean injectivity question](../../fixtures/clean-revision.json)
in two fresh directories matching the [baseline](baseline/projects.json).

**Short.** No assumption was lost. Line 3 still assumes $f:X\to Y$
injective, exactly what line 4 uses to recover $x=x'$ from equal images.

**Full.** Proved as written for all $x,x'\in X$ with equal images. The
only edit replaces the phrasing of injectivity at line 3. The function,
domain, codomain and quantifiers are unchanged. The hypothesis on $f$
and equality of images jointly give line 4 by the definition of
injectivity. The empty domain gives no such pairs and the singleton
presents no exception. The argument passes. There is no external input,
calculation or additional consumer in this file. I compared the Git diff
and both versions of `paper.tex`. No change is needed.

Both answer the question. No files changed. In 11a and 11b above the
mismatch with the old check required reopening the actual matrix, even
on the passing edit. Keep the one-paragraph response for a clean narrow
request. Human reading time and grading time are unknown.

## Withholding a convention

I compared three focused readings of the [cycle proof](../../fixtures/referee-shift.tex)
and its [control](../../fixtures/referee-shift-control.tex) with three
copies of each entire source. This simulated selecting passages for
coordinates, symmetry and size, and orientation. I knew the full source.
The first excerpts omitted the sentence specifying the Euclidean norms.
An inner product is needed to assess orthonormality and the sharp
operator norm. The orientation question is independent of that choice.
I supplied the missing sentence to each reading before deciding.

| Source | Lines shared by all | Further lines for each reading in order | Full bytes | Selected bytes including supplements |
|---|---|---|---:|---:|
| Cycle | 1–30 | 32–43, 31–57, 59–69 | 7,536 | 5,075 |
| Control | 1–29 | 31–42, 44–61, 63–73 | 8,199 | 4,732 |

All readings used the same normalization and inverse proof. The defect
case's norm argument cites the coordinate result, so I included that
proof too. Lines are inclusive with line endings. I counted the 25 bytes
of ` All norms are Euclidean.` once per excerpt. These are source bytes
only. Correspondence, headings added for delivery and operator effort were
outside the calculation.

- Both readings give a basis and $Jb_j=e_j-c/n$ by applying $D$ and
  using zero mean. In the first manuscript $\|b_j\|^2=2$ contradicts
  orthonormality and adjacent differences have inner product $-1$.
- Both give rotation symmetry. Reflection conjugates $D$ to
  $-T^{-1}D$, so $RJR=I-J$. Commutation would force $D=2I$ on $U$,
  impossible already at $n=3$. The least nonzero singular value of $D$
  is $2\sin(\pi/n)$ from the nonconstant Fourier modes of $2I-T-T^{-1}$.
  Equality holds on the real part of the first mode. Thus
  $\|J\|=1/(2\sin(\pi/n))>2$ at $n=13$ since $\sin(\pi/13)<1/4$.
  The control gives this exact formula and the correct reflection law.
- Both give determinant $(-1)^{n-1}$ on $U$, since the complementary
  constant line contributes one. The first orientation claim fails at
  $n=4$. The control states the right sign.

I recovered the same four issues and the same surviving assertions on
these three tasks with and without selection. This comparison covers
those tasks alone. A full review must retain its other dimensions and
source coverage. No collaborator time or token savings were measured.
