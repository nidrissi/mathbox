# Manuscript extract, revision R

## Normalization

For every natural number $n$, including zero, $0+n=n$. Our proof applies
Lemma K with the supplied $n$. Lemma K was established only for positive
lengths. The same derivation is claimed for all lengths without a case split.

## Endpoints

- For all natural $n$, subtract one **in the integers**. The result is
  nonnegative.
- At every index of a list of length one, the index differs from zero.
  Indices start at zero.
- Define $q(n,m)$ for natural $n$ and positive natural $m$ by ordinary
  floor division. An evaluator must reject $m=0$.

## Other arguments

The product of two natural numbers commutes. Our proof proceeds by induction.
For any type, including an empty one, a self-map $f$ for which $f(f(x))=x$
for every $x$ is injective. Apply $f$ to the two equal images and cancel
using the given equations.

## Approved diagram

The degree-zero arrows are $f:A\to B$, $g:C\to D$, $u:A\to C$,
$v:B\to D$ and $t:D\to E$. Paths below are in traversal order.
The only authorized rewrite is $[f,v]\to[u,g]$, also inside a longer
path, **provided** a pointwise square equality is supplied.

1. With that equality, compare $[f,v,t]$ and $[u,g,t]$.
2. With $v$ replaced by an arrow $D\to B$, try the same path.
3. For homologically graded chain complexes, take the original arrows
   but withdraw the equality. The appendix says only that the two paths
   from $A$ to $D$ induce equal maps on homology. We want an explicit
   chain homotopy between them.
