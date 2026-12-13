# The square test and a corrected local density

**Model ID:** unknown

In the [two-use exercise](../../fixtures/cube-sources.md), keep the search
test and checked triples. Revisit the density estimate for $k=9$.
I checked the following public sources on 13 December 2026. I had already
read the search papers for the [historical exercise](history.md).
I wrote the question after tracing the change. This is an exposed example.

## The method

I searched for `sum of three cubes d = |x+y| solve z³ congruence square
condition algorithm modular search previous method`. A
[survey by Siksek](https://wrap.warwick.ac.uk/id/eprint/149718/1/WRAP-sums-three-cubes-Siksek-2021.pdf#page=3)
gave leads. I followed the actual calculation backward.

1. Booker and Sutherland, *On a question of Mordell*, equation (1.2) of
   [v1, July 2020](https://arxiv.org/pdf/2007.01209v1) and
   [v4, December 2026](https://arxiv.org/pdf/2007.01209v4), take
   $d=|x+y|$ after ordering by decreasing absolute value, with ties
   handled separately. Both use the cube root and square tests. They
   credit earlier work and discuss refinements such as independent bounds
   on $d$ and $|z|$. Their solution for 42 is a different result from
   deriving the test.
2. [Booker, *Cracking the problem with 33*, v1, March 2019, equation (3) and Section 2](https://arxiv.org/pdf/1903.04284v1#page=2)
   gives the reconstruction from $d,z$ and then restricts the search.
   The reconstruction uses a factorization valid beyond the later
   congruence assumptions.
3. [Heath-Brown, Lioen and te Riele, 1993, p. 236](https://ir.cwi.nl/pub/1528/1528D.pdf#page=2)
   already solve a cube root congruence and recover two variables by a
   square test for $k=3$. Their $n$ is the signed sum of the same-sign
   pair, while their $d$ is a square root used to recover its difference.
   Their rule for choosing the pair differs from Booker's. This is the
   earliest instance I checked in this chain. The authors point to
   [Heath-Brown's 1992 chapter](https://link.springer.com/chapter/10.1007/978-1-4757-4269-5_6).
   Only the preview was accessible to me. I leave that attribution and
   general priority unverified.

To translate the operation, set $N=k-z^3$ and $s=x+y$. For $s\ne0$,
$N/s=x^2-xy+y^2>0$. Hence $s$ has the sign of $N$. The signed check
$4N/s-s^2=3(x-y)^2$ gives the later square
$3d(4|N|-d^3)=(3d(x-y))^2$. Conversely if $d>0$ divides $N$ and the
left side is a square, its root is divisible by $d$ and the quotient by
$3$. Thus $(4|N|/d-d^2)/3$ is an integer square. Its root has the parity
of $d$ by reduction modulo four. This recovers integral $x,y$ with the
required sum and difference up to exchange. Check the chosen order
separately. For $s=0$ test $z^3=k$ directly.

## The version change

The [revision note](https://arxiv.org/abs/2007.01209) led me to Section
2.1, p. 4 of [v1](https://arxiv.org/pdf/2007.01209v1#page=4) and
[v4](https://arxiv.org/pdf/2007.01209v4#page=4), including footnote 1.
Both sections assume cube-free $k\ge3$, $k\not\equiv\pm4\pmod9$.
Let $N(q)$ count ordered solutions modulo $q$. The question is the limit
of $N(3^e)/3^{2e}$. [Heath-Brown's separate density paper, pp. 12–13 of the Oxford copy](https://ora.ox.ac.uk/objects/uuid%3A231055aa-e770-4155-b496-df50519b0e1c/files/mb95313d0adb75b5de3e0667d218aecf3#page=13)
gives $N(9)/81$, as does v1. The revised value is $N(27)/729$.
Indeed a cube modulo $3^e$ depends only on the argument modulo $3^{e-1}$
for $e\ge2$. Each triple in the shorter representation used in the
preprints thus stands for 27 ordered lifts.

| $k$ | $N(9)$ | $N(27)$ | $N(81)$ | v1 | v4 |
|---:|---:|---:|---:|---:|---:|
| 9 | 189 | 1,458 | 13,122 | $7/3$ | $2$ |
| 42 | 27 | 243 | 2,187 | $1/3$ | $1/3$ |

```python
from collections import Counter
from itertools import product
from fractions import Fraction
for q in (9, 27, 81):
    n = Counter((x**3 + y**3 + z**3) % q
                for x, y, z in product(range(q), repeat=3))
    assert sum(n.values()) == q**3
    for k in (9, 42):
        print(q, k, n[k % q], Fraction(n[k % q], q**2))
```

For the limit, group solutions modulo $3^e$ by their reduction modulo
$3^{e-1}$, with $e\ge2$. Each group has 27 elements. Replacing the
coordinates by $x_i+3^{e-1}t_i$ changes the sum of cubes by
$3^e\sum x_i^2t_i$ modulo $3^{e+1}$. If one coordinate is a unit,
exactly nine choices of the three digits $t_i$ give the next required
digit. Each has 27 lifts modulo $3^{e+1}$. The count increases by a
factor of nine, preserving the normalized value.

Since $27\nmid k$, every solution modulo 27 has a unit coordinate.
For $9\nmid k$ this already holds modulo nine, including at all eight
historical targets. For $k=9$, the 27 triples modulo nine with every
coordinate divisible by three have no lift. The others contribute
$9(189-27)=1458$. Thus the factor at three in the old estimate at nine
must be multiplied by $6/7$. I checked this factor alone. The global
density prediction remains conjectural. No part of the integer
substitution check depends on it.

I ran the count in a standalone project with the skill at `98be037`.
HEAD, index, diff, status and file hashes stayed unchanged. No source
was cached or repinned.
