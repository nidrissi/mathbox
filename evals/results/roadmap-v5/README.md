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
The [paired responses](pairs.md) cover twelve further changes and their
controls, a short versus full answer, and a missing norm convention.

The [research returns](research.md) include the weaker comparison,
averaging on mixed orbits and three briefs with a late counterexample.
For a different family, the [affine prediction](affine-prediction.md)
precedes the [finite tests and proofs](affine.md) that settle the two
proposed cases and determine the minimum dimension at each prime.
The [historical exercise](history.md) tests delivery with and without
failed searches, then compares a fixed arithmetic move at eight points
in a public research program.
The [source trials](retrieval.md) compare 12 public uses and an offline
case, including the limits of the search and six near misses.
The [source history](cube-sources.md) follows the square test through
three papers and checks the effect of a corrected density formula.
The [Lean reading](fidelity.md) separates the intended target,
elaborated declarations, dependencies and observed kernel replay.
The [computation trial](computation.md) gives the arity-two Sage export,
standard-library replay and controls for homology and rank.

## Scope and routing

The [case book](../../cases.json) adds 23 development cases to the
4.7.0 inventory. For the historical case the returns are scripted.
For the other cases I knew the examples or criteria. There was no
independent solver or grader in that initial exercise.

I also replayed the new queries at `91353a3` in Codex against the eleven
descriptions and invocation policies. I wrote the probes. For the replay
I saw the query text and catalog first, with the candidate name for
single-skill tests. I recorded my answers before comparing the keys.
These are consistency checks. I did not measure live host selection.

| [Routing case](../../routing.json) | My first choice | Eligible for plain Codex invocation |
|---|---|---|
| same-obstacle | research-retrospective | No |
| packets | research-program | Yes |
| translation | proof-audit | Yes |
| review-wording | referee | Yes |
| witness-arithmetic | computation-audit | Yes |
| discover | research-attempt | No |
| find-arrow | literature-check | Yes |
| neutral | proofread-math | Yes |
| recorded-alternatives | research-state | Yes |
| local-method | research-init | No |

These choices and all 39 added single-skill decisions (22 applicable,
17 excluded) matched the key. I took the new cases in file order relative
to `3577413`, with skill directories sorted by name. I shuffled the
cross-skill cases and then the concatenated trigger queries with one
Python `random.Random(44)`. My applicable positions, counting from one,
were 1, 5, 6, 8, 10, 11, 13–16, 19–23, 28, 30–32, 34, 37 and 39.
In particular, checking an existing enumerator belongs with computation,
while trying a new orbit reduction can be an explicit bounded attempt.

## Two proof edits on Codex and Claude Code

On 17 December 2026, both hosts ran `mathbox:proof-audit` explicitly on
each of the [two default edits](../../try-mathbox.md#2-try-a-proof-revision)
with each build. **All eight answers judged every passage correctly.**
The trial gives no reason to prefer 5.0.0 on mathematical accuracy.

| Host | Mathbox 4.7.0 (`35774136a4`) | Mathbox 5.0.0 (`4ed9087f69`) |
|---|---|---|
| Codex | 2/2 correct, concise | 2/2 correct, concise |
| Claude Code | 2/2 correct, one overstatement | 2/2 correct, one incomplete alternative repair |

After the [deletion](../../fixtures/diagram-b.json), all four answers
refuted the unchanged lemma, equal ranks and the uncited kernel transport.
They distinguished the broken citation in Dimensions from the true
conclusion, which follows from $a_0$ alone. The aside uses no comparison.
All four answers to the [rewording](../../fixtures/diagram-c.json) recognized
that exchanging the sides of the equality preserves its scope and every use.

Claude Code gave longer answers than requested with both builds. On the
deletion, its 4.7.0 answer went too far in saying that nothing else relates
the arrows. Since their sources have equal dimension, rank–nullity gives
$\operatorname{rank} f+\dim\ker f=\operatorname{rank} g+\dim\ker g$.
With 5.0.0 it correctly proposed restoring
the standing assumption $a_1f=ga_0$. Its alternative put the assumption
in the lemma alone. Both Images and Kernels need the square in force
where they use it. Citing a conditional lemma cannot supply its hypothesis.

**Exposure limits the comparison.** The [5.0.0 guide](../../../skills/proof-audit/references/revision.md#what-the-proof-uses)
works through the deletion, gives the counterexample and covers the
rewording. All four 5.0.0 session logs show that the solver read this
example before answering. The [4.7.0 guide](https://github.com/nidrissi/mathbox/blob/35774136a40fe6dc69bd65c48b8ddcc164f3d5bf/skills/proof-audit/references/revision.md)
omits it. Keep these cases as regression checks. To compare independent
problem solving, use fresh problems absent from both guides.

Each of the four manual submissions contained one answer per host.
Reviewers assessed the two answers separately and recorded judgments
before opening the build key. A fresh AI reader saw only the shuffled
copies. The coordinator had seen parts of the rewording answers. Both
agreed on all diagnoses and the incomplete repair. Project snapshots and
receipts matched, and the answers matched the host logs apart from outer
whitespace and table formatting. No project edits appeared in the logs.

Codex reported `gpt-6.3-astra` and Claude Code reported `claude-opus-5-5`.
Claude Code changed from 2.1.337 to 2.1.351 within the rewording pair.
The logs do not establish equal budgets. With one run per host, build
and edit, we cannot infer a speed advantage. The trial measured neither
automatic routing nor expert review time.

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

## An unchanged display with a new meaning

I prepared three copies of [the binding change](../../fixtures/changed-binding.json)
with skills from `77b89ee`. All had HEAD `7a72d8f4907d18fab3e8051e563ce52284825ccf`
and staged tree `a3476e012f0de5734c7f65d4ae721a970bf7dea6`. I wrote the
fixture and knew all the changes. I used sequential self-review.

- **Proofreading.** The staged preamble changes the operator on line 19
  from kernel to image. The grouping on line 35 preserves the kernel
  locally. The plus on line 28 changes a mathematical token. The symbol
  on line 36 needs a definition. Restore the word space at line 26.
  The first request left the project unchanged. On the second I inserted
  only that space.
- **Integration.** The independent calculation in `checked.md` supports
  the minus sign. Its existence proof gives some isomorphism of kernels.
  The live statement at line 19 requires the specified map on images.
  I declined the shortening and restored only the minus sign on line 28.
  Both editing projects passed `git diff --check`. Reversing the single
  intended change in memory reproduced the exact pre-edit bytes. The
  index tree, HEAD, status and other files stayed unchanged. No project
  build or verifier was specified.
- **Referee.** I copied only the current TeX files for review. Through
  line 28, the transport proof tested membership in a kernel and the
  meaning of nullity was uncertain. Full reading resolved the latter
  at line 34. The defect in Transport and an undefined symbol at line 36
  remained. I checked the projection and swap, and the zero map of a
  line, separately. Neither counterexample refutes equality of the ranks.
  The [report text](binding-report.md) preserves the checked sentences
  from the two serious concerns. Five self-review passes covered four
  units. I merged two duplicate findings, keeping four concerns from
  six observations. The strict v2 reader returned complete with no
  missing scopes or unresolved quotations. This checks the recorded
  bindings. The published text alone cannot replay the temporary receipts.

The candidate reader found the same statement digest beginning `a926231d`
in both versions of Transport. The source digests changed from `14d3856e`
to `021cd183`. Reading the preambles explained the change. The literal
search found both occurrences in the group at line 35. I also joined
the rank concern by ID, unit and exact quote, and marked that proposed
dependency excluded because the rank argument uses the standing square
directly. The strict review check still passed afterward.

## Alternative proofs

I prepared [the two proofs](../../fixtures/alternatives.json) in a fresh
Git project with the v2 projection and copied only `research-state` and
its resources. The handoff at E000013 reported T revision 1 as conditional
with zero scope or project issues. Reading `la.md` and `lk.md` together,
injectivity on the subspace gives zero intersection with the kernel, and
the containment identifies that intersection with the kernel. This gives
P its injectivity step. In `lb.md`, applying the left inverse proves
injectivity for Q. Both arguments require finite dimension to conclude
surjectivity by rank-nullity. The dossier establishing the premises was
absent.

| Hypothetical loss | P (E000012) | Q (E000013) | Minimal further losses |
|---|---|---|---|
| None | A, H, K via E000009 and E000010 | B, H via E000011 | H alone, A with B, or K with B |
| K | Missing E000010 support | B, H | B alone or H alone |
| H | Mandatory premise unavailable | Mandatory premise unavailable | Already blocked |

These are the results of `alternatives --goal T`, then two separate calls
with `--withdraw K` and `--withdraw H`. The open premises remain open.
A new proof might avoid these dependencies. The HEAD, index, diff, status
and individual files including the journal were unchanged after both turns.

The [truth-table test](../../../skills/research-state/scripts/test_research_support.py)
varies three subsets of three inputs independently. Each of the 512 graphs
has two proofs of an intermediate result. A consumer pins one, another can
use either, and a third path adds requirements. For each of 16 enabled
subsets including the shared premise, direct Boolean evaluation agreed
with the predicted availability of every goal proof and with the result
after withdrawing the complement. All minimal sufficient sets and minimal
losses agreed as well. This tests that finite family of graphs only.
