# What does a failed search change?

**Model ID:** unknown

I tried a fixed next move at eight points in one public research program.
The history changed the region searched. It made no difference to the
congruence screen. A second construction found a stricter filter for all
eight targets. This is a scripted, exposed development trial. The value
of giving a solver the project history remains unmeasured.

## Chronology and exposure

1. The checkpoint for every run is the list on p. 1229 of
   [Elsenhans and Jahnel (2009)](https://www.ams.org/journals/mcom/2009-78-266/S0025-5718-08-02168-6/S0025-5718-08-02168-6.pdf#page=3).
   Their search for many targets at height below $10^{14}$ used lattice
   reduction. All eight were unresolved there. The packets reconstruct
   the question and one piece of history from this publication.
2. In preparing the cases on 2026-12-13 I saw the later results and the
   sum-of-two-cubes method. I explored moduli 63, 64 and 54 before freezing
   the exercise. I chose 63 to include both 7 and 9 and fit a whole period
   in 4,096 pairs. No training or recall control is possible for this run.
3. I froze the [template](../../fixtures/three-cubes.md) and
   [packet generator](../../roadmap/history.py) in `a39b2ea`. I used seed
   44, 16 separate directories and one Python process per packet. The
   264-byte search note went only to the informed arm. The arithmetic
   routine reads only `problem.md`. Its rule for selecting the interval
   is explicit in the code.
4. I froze the [per-run observations](history.tsv) before replaying the
   [later witnesses](cubes.json). The log gives order, input bytes and
   SHA-256, range start, counts, witnesses, elapsed milliseconds including
   Python startup and private return SHA-256. I wrapped each JSON line in
   a `json` fence under `# Fixed arithmetic trial`, with one blank line
   after the heading. The only new file was `out/return.md`. Input hashes
   were unchanged. The proof below applies to all rows.
5. The additional check used a different enumeration by the same author.
   No fresh reader or blinded grader participated. All eight targets
   belong to one development family. Keep these out of a held-out split.
   Do not infer agent performance or expert time from the timings.

## Next move and falsifier

Instead of searching all three coordinates, take $s=x+y$ and $z$.
Write $n=k-z^3$. Then

$$
4n=s\bigl(s^2+3(x-y)^2\bigr).
$$

If $s=0$, a cancelling pair works precisely when $n=0$. Otherwise require
$s\mid n$ and $4(n/s)-s^2=3u^2$ for a nonnegative integer $u$ of the
same parity as $s$. These conditions suffice by taking $x=(s+u)/2$ and
$y=(s-u)/2$. Exchanging the two covers the other order.

For an inexpensive first filter, set $m=63$. Require $\gcd(s,m)\mid n$
and require $3s(4n-s^3)$ to be a square modulo $m$. Both are necessary
because $s\mid n$ for $s\ne 0$ and the latter expression is
$(3s(x-y))^2$. They also hold for the cancelling case. A rejected
solution would disprove this screen. A surviving pair with no local
completion would disprove the stronger claim that it captures everything
one can check modulo $m$.

Compare the filter with exact reconstruction for $-31\le s\le31$ and
63 consecutive values of $z$. With only the question, start at $-31$.
Given the previous search, start at $10^{14}$ to try a strip outside
its height bound. This uses the observation to prioritize work without
assuming the old search was complete. Both arms tried 3,969 pairs. No
witness appeared. Both cover every residue pair once, so the first
filter must give the same counts. Moving the strip cannot improve that
metric.

## Additional check

Project all $63^3$ ordered residue triples satisfying the original equation
to $(s,z)$. Compare the resulting set with the two coarse tests. A stricter
filter can tabulate the possible $x^3+(s-x)^3$ for each $s$ once, then
look up $k-z^3$.

| $k$ | Coarse survivors in each strip | Locally possible pairs | First spurious $(s,z)$ |
|---:|---:|---:|---|
| 33 | 360 | 135 | $(2,7)$ |
| 42 | 600 | 225 | $(2,7)$ |
| 74 | 432 | 324 | $(3,5)$ |
| 114 | 360 | 135 | $(2,1)$ |
| 165 | 432 | 162 | $(1,5)$ |
| 390 | 360 | 135 | $(1,14)$ |
| 579 | 360 | 135 | $(1,14)$ |
| 906 | 432 | 162 | $(2,1)$ |

For example, at $k=114$, $s=2$, $z=1$, the gcd is one and
$3s(4n-s^3)=2664\equiv9^2\pmod{63}$. But a sum of three cubes congruent
to $-3$ modulo 9 requires each cube to be $-1$ modulo 9. This rules out
$z=1$. The projection still tests only local solubility.

## Later evidence and replay

[Huisman, Section 3](https://arxiv.org/pdf/1604.07746v1#page=2) extended the
geometric search and found 74. [Booker, pp. 1–5](https://arxiv.org/pdf/1903.04284v1)
used a sum and smallest-coordinate search for 33.
[Booker and Sutherland, introduction and Section 5](https://arxiv.org/pdf/2007.01209v4)
describe refinements and give witnesses for 42, 165, 579 and 906.
The replay checks each triple and all six permutations against both
filters and reconstruction. These six inputs come from the papers.
The small trial itself recovered none. The other two entries are empty
because the [November 2026 status list](https://isitsolved.com/ladders/three-cubes)
still listed 114 and 390 as open. [Epoch AI](https://epoch.ai/frontiermath/open-problems/sum-of-three-cubes)
also lists 114. Recheck status before reuse.

```bash
python3 evals/roadmap/cubes.py --problem PATH/TO/problem.md
python3 evals/roadmap/cubes.py --verify evals/results/roadmap-v5/cubes.json
```

The [independent session protocol](../../README.md#projects-and-successive-turns)
can test whether a solver invents a useful move, including one unlike
the published method. Compare against the installed portfolio at equal
cost and grade additional checked information after removing duplicates.
The scripted results give no reason to change how much history a solver
gets by default.
