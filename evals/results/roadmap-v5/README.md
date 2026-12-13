# Roadmap development trials

## Before changing the skills

The initial exercises use the eleven-skill release `3577413`. Reproduce the
[preparation returns](baseline/preparation.json) with the full release
`referee` directory passed to `python3 evals/roadmap/run.py --referee DIR`.
The [finite return](baseline/separation.json) comes from
`python3 evals/roadmap/separate.py`. The scripts never modify a project.
See the [case book](../../cases.json) for requests and grading criteria.

Four unchanged units appeared in all four comparisons. Cases A and D changed
the statement index. B and C left it unchanged. All four invalidated the
whole-paper passes and required a context check. In B, removing line 9
actually loses the square. In C the relation still holds. In A, weakening
the statement saves the lemma but loses two applications. In D the new
statement just names the same pair. A context hash cannot decide which
inference still works.

For the bounded matrix check both specified components are identities. Rows
give matrices acting on columns. The checker compares kernel transport,
inclusion with rank equality and existence of a target isomorphism at each
of 256 pairs, trying all six invertible target maps. Counts in the roadmap's
order were 16, 64, 118, 133 and 64. The three returned examples separate
conditions. The argument about images and complements in the
[development returns](baseline/returns.md) is needed for arbitrary fields.

[Project states](baseline/projects.json) record HEAD, index tree, status,
SHA-256 of the unstaged binary diff and file hashes in seven separate
temporary Git repositories. The Markdown note was named `problem.md`.
I compared those values again after each read-only request, including
between the two averaging turns. They were unchanged. This first exercise
was exposed to the key. It supports a targeted test of passage-level
reasoning, with no estimate of a change in solver performance.

The [revision trials](revisions.md) revisit the five edits on identical
inputs and try two proposed cuts in public proofs. I compared the Git and
file snapshots to the baseline before and after the readings. No edits.

The [research returns](research.md) include the weaker comparison,
averaging on mixed orbits and three briefs with a late counterexample.
The [source trials](retrieval.md) compare 12 public uses and an offline
case, including the limits of the search and six near misses.

## Candidate passages in a standalone copy

Run `python3 evals/roadmap/run.py --uses --referee DIR` with a copy of
`skills/referee` alone. I compared explicit references with the same
search plus `--term a_0`. References found Images, Dimensions and Aside
each time. The term added Kernels at line 18 in A and B, 19 in C and D.
It also found the standing square in C and D at line 9. Marking source
order helped separate these earlier passages from potential applications.
In B, comparing the preceding excerpts exposed the deleted assumption
even though both statement digests were identical.

Of the four later passages in each case, three used the comparison or
one of its components and one cited it for contrast. Treating every
citation as mathematical would have missed one use and added one spurious
edge per case. Classifying the uses still took a reading. The four JSON
queries took 79–91 ms apiece here, including Python startup. I compared
file hashes across calls and found no changes. The HTML version opened
offline in headless Chromium with four passage sections for B, the earlier
statement, closed assessment details and a literal script tag from a test
annotation. No collaborator reading times were measured. These exposed
controls support keeping the helper optional.
