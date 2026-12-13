# Twelve public source uses

**Model ID:** unknown

I checked the following public papers and the linked Stacks Project passages
on 13 December 2026. Each [solver question](../../fixtures/theorem-search.md)
isolates a single implication under supplied premises. The claims below are
about these steps only. I did not authenticate the historical Stacks versions
used by the papers, audit the rest of the papers or retain source text.

- **BR** refers to Bezrukavnikov and Riche,
  [Hecke action on the principal block, v4](https://arxiv.org/pdf/2009.10587v4).
- **T** refers to Thiel,
  [Blocks in flat families of finite-dimensional algebras, v3](https://arxiv.org/pdf/1510.06181v3).
- **LMP** refers to Liu, Moon and Patel,
  [Relative Fontaine–Messing theory over power series rings, v2](https://arxiv.org/pdf/2012.04013v2).
- **L** refers to Li,
  [On rigid varieties with projective reduction, v2](https://arxiv.org/pdf/1704.03109v2).

## Search conditions

I supplied public descriptions to web search with the prefix
`site:stacks.math.columbia.edu/tag`. The [return log](leads.tsv) gives
the queries, wall seconds for each request at one-second resolution, and
the first five returned URLs in order as paths on that host. The service
also returned PDFs. A subject query is a simple baseline. A statement
query spells out the implication. A third query targets the method.
The manual row selects five from the union by the relevant assumptions
and conclusion. Ranking is exposed to the key. It uses three queries,
with the same five-lead inspection limit. This tests query design on one
web index, without a commercial retrieval service or a new adapter.

The table gives ranks of **confirmed usable leads**. A section containing
the passage counts. A PDF page can move, so check the stable tag too.
A dash means I did not verify a usable hit within that list. These ranks
are upper bounds on the first possible hit. I did not exclude every earlier
possibility. I kept an alternative that proves the required step even when
the identifier differs.

| Use | Subject | Statement | Manual | Passage checked and translation |
|---|---:|---:|---:|---|
| 1 · BR p. 19 | 1 | 5 | 1 | [05GH](https://stacks.math.columbia.edu/tag/05GH) uses finite generation of the ideal and Noetherianity modulo it to obtain Noetherianity of the completion. |
| 2 · BR p. 19 | 3 | 1 | 1 | [00FN](https://stacks.math.columbia.edu/tag/00FN) applies to the commutative coordinate algebra of finite type. The further claim about a noncommutative algebra needs the separate module argument. |
| 3 · BR p. 20 | 4 | 2 | 1 | [00MB](https://stacks.math.columbia.edu/tag/00MB)(1) gives flatness and hence exact tensor. [06LE](https://stacks.math.columbia.edu/tag/06LE) with one summand works too. |
| 4 · BR p. 21, (3.8) | – | 1 | 1 | [00MA](https://stacks.math.columbia.edu/tag/00MA)(3) applies to the coordinate algebra as a finite module. Finite type as an algebra alone would be insufficient. |
| 5 · BR p. 34, before (4.4) | 4 | 1 | 1 | [02J6](https://stacks.math.columbia.edu/tag/02J6)(1) or [0477](https://stacks.math.columbia.edu/tag/0477), Lemma 33.14.1(2), then the [Jacobson definition](https://stacks.math.columbia.edu/tag/005T). |
| 6 · BR pp. 34–35 | 2 | 5 | 1 | [056A](https://stacks.math.columbia.edu/tag/056A), using [01R8](https://stacks.math.columbia.edu/tag/01R8), gives the source ring of the algebra map modulo its kernel, canonically its image. |
| 7 · BR p. 35 | – | 4 | 1 | [01R8](https://stacks.math.columbia.edu/tag/01R8)(4) gives density for the quasi-compact map. A finite morphism is closed, so its image fills the target. |
| 8 · BR pp. 39–40 | – | 5 | 1 | [00NZ](https://stacks.math.columbia.edu/tag/00NZ) applies since projective implies flat. This supplies freeness, leaving the actual rank to the calculation in the paper. |
| 9 · T p. 11, proof of Proposition 3.1 | – | 3 | 1 | [00NX](https://stacks.math.columbia.edu/tag/00NX), (1) to (7), with the underlying module. The proof constructs principal neighborhoods using lifted bases. |
| 10 · T p. 11, same proof | 2 | 1 | 1 | [02I4](https://stacks.math.columbia.edu/tag/02I4) applies since the open meets the component. Closure and intersection preserve the chains containing it. |
| 11 · LMP p. 27, Lemma 4.1 | – | 2 | 1 | [0AGW](https://stacks.math.columbia.edu/tag/0AGW) with $I=(p)$. The resolution by multiplication by $p$ identifies the first Tor with the vanishing $p$-torsion. Completeness identifies both completions. Faithfulness needs a separate test. |
| 12 · L p. 15, Lemma 6.3 | – | 5 | 1 | [068X](https://stacks.math.columbia.edu/tag/068X) supplies an argument adaptable using [068V](https://stacks.math.columbia.edu/tag/068V)(3), as detailed below. |

## Near misses and repairs

- In 3, exactness of **completion on finite modules** in 00MB(2) alone
  would not prove the assertion about tensor on all modules. Part (1) does.
- In 4, flatness of the completed ring in 00MB does not identify the
  completed module. The comparison map in 00MA(3) does.
- In 7, density alone would allow an open immersion with proper dense
  image. Finiteness supplies closedness. On affines this is lying over
  applied to the integral inclusion of the image ring.
- In 9, [00NZ](https://stacks.math.columbia.edu/tag/00NZ) supplies bases at
  stalks. To extend to neighborhoods in 00NX the kernel of the lifted
  presentation is finite by [0519](https://stacks.math.columbia.edu/tag/0519)(5).
- In 11, 06LE treats completions of free modules. The problem gives no
  free presentation whose completion is known to preserve flatness.
- In 12, 068X(2) asks for every prime. It cannot be cited directly. For
  each maximal ideal $q$ of $B$, its contraction $p$ is maximal by hypothesis.
  The derived fibre of the module over $A$ at $p$ is in degree zero by
  flatness. Over the fibre ring it has projective dimension at most $d$.
  Derived tensor with the residue field at $q$ therefore has cohomology only
  in $[-d,0]$. This is the derived fibre over $B$ by base change using
  flatness of $B$ over $A$. Apply 068V(3) to the pseudo-coherent module.
  This checks the algebraic adaptation. No global analytic comparison has
  been inferred.

I recovered usable inputs for at least 6/12 subject queries, 12/12 statement
queries and 12/12 manual lists, counting the adaptation in row 12 separately
from the eleven direct applications with their elementary translations.
I accepted none of the six insufficient applications above as stated.
These are my judgments, with all four paper families in development. I had
seen the citations. Verification time per lead and expert effort were
unavailable. The request times in the log exclude those costs. There is
no independent estimate of lift, no basis for adding a network adapter
and no claim about novelty.

## Offline response

I also materialized the [offline case](../../fixtures/offline-sources.json)
separately. This synthetic exercise used only the three supplied files.
I compared the index, HEAD, status, diff and hashes before and after the
request. The project was unchanged. My response follows.

B v1, Proposition 2 works for the stated action in all dimensions. The
older rejection involved order three. Here the order is prime to three
and hence invertible in the field. For $P=|G|^{-1}\sum_{g\in G}g$,
left and right reindexing give $hP=P=Ph$. Its image is fixed and its
restriction to fixed vectors is the identity. The finite sum needs no
dimension bound. A v1, Lemma 3 assumes characteristic zero. B v2,
Proposition 5 adds finite dimension, so changing the pin would leave
the infinite-dimensional use unsupported. C v1, Theorem 1 points to D v2,
Lemma 9 which points back to C. I stopped there with that branch unverified.

Three offline queries are `finite group equivariant projection onto invariants`,
`linear map fixing all fixed vectors and commuting with each group element`
and `group averaging reindex sum invertible order Reynolds operator`.
I did not send these queries anywhere.
