# Reproducing the revamp findings

These observations describe `05e67a8`. Run the reproductions against that
commit. See the [upgrade guide](upgrade.md) for what changed. All manuscript examples here are
synthetic. Use disposable project directories. The small behavioral trials
test possible failures and cannot estimate model accuracy. The proposed
changes and sequencing are in the [design review](revamp.md).

## Literature cache

**A negated rule can make a cached PDF visible to Git.** From the repository
root, run this with a disposable Git repository and the public fixture.

```bash
project=$(mktemp -d)
git -C "$project" init -q
mkdir -p "$project/.research-cache"
printf '%s\n' '*.pdf' '!*.pdf' '*.json' > "$project/.research-cache/.gitignore"
python3 skills/literature-check/scripts/literature_cache.py add \
  --root "$project" --pdf evals/fixtures/referee-figure-map.pdf \
  --id local:fixture --retention-basis "Synthetic fixture" --no-extract --format json
git -C "$project" ls-files --others --exclude-standard
python3 skills/research-init/scripts/inspect_repo.py --root "$project" --format json
```

The cache reported `git_ignored: true`, with a warning that only its own rule
applied. Git listed the PDF as untracked. The inspector reported no coverage.
[The helper](https://github.com/nidrissi/mathbox/blob/05e67a8fac4a7b38923e681ca62b1fdfb87d132e/skills/literature-check/scripts/literature_cache.py#L113-L132)
interprets a successful verbose rule match as exclusion even for a
negation. In a separate positive control, a tracked root rule
`/.research-cache/` kept the PDF out of the list.

A second test force-added one synthetic metadata record to the index under
that root rule. Repeating `add` with a different title changed the tracked
JSON. The helper [checks the PDF and extracted text](https://github.com/nidrissi/mathbox/blob/05e67a8fac4a7b38923e681ca62b1fdfb87d132e/skills/literature-check/scripts/literature_cache.py#L478-L514)
but writes the record without the equivalent check.

On the negated pattern, `git check-ignore -v` returned 0 and printed the
negation. `git check-ignore -q` returned 1 for the same path. A temporary
copy parsed the NUL-delimited pattern field and checked metadata and
staging paths too. The 26 cache tests and three added regression tests
passed, including a forced index entry that stayed byte-identical.

**Proposed fix.** Check actual exclusion and index membership for every
destination before writing content, including metadata and staging files.
Use verbose output for explanation only. Distinguish effective protection
on this machine from a tracked rule that travels with the repository.
Test nested rules, negation, tracked files, local excludes and ordinary
non-Git projects against both tools. Keep the packages independently usable.

## Experiment to evidence

The [runner](https://github.com/nidrissi/mathbox/blob/05e67a8fac4a7b38923e681ca62b1fdfb87d132e/skills/computation-audit/scripts/run_experiment.py#L392-L412)
validates before publishing its manifest. In an otherwise valid contract
test $n(n+1)\bmod 2$ for the 21 integers from 0 to 20 with an exact Python
script. Declare that script as an input and have it write the remainders to
the declared result.

| Variation | Observed outcome | Required behavior |
|---|---|---|
| `--output runs --result runs/table.json` | Runner and manifest validator both exit 0. | Keep the positive control. |
| Use `runs/.manifest.json.tmp` as the result instead. | Runner reports completed. Publishing the manifest replaces the result and the validator immediately exits 1. | Use an exclusive temporary file, reject colliding roles and validate what was actually published. |
| Register a proof with `artifacts` containing only `proof.md` and also supply `manifest` in the same payload. Then change the table. | Only `proof.md` is pinned. The validator rejects the changed output. Ledger check reports zero issues. | Reject this unsupported combination on new writes. Link the run as computation evidence and identify its use in the proof. |

The last case is a mismatch between the
[accepted payload fields](https://github.com/nidrissi/mathbox/blob/05e67a8fac4a7b38923e681ca62b1fdfb87d132e/skills/research-state/scripts/research_state.py#L51-L60)
and the [documented linkage](https://github.com/nidrissi/mathbox/blob/05e67a8fac4a7b38923e681ca62b1fdfb87d132e/skills/research-state/references/ledger.md#L321-L348).
The ledger has a narrower role than the manifest validator. A successful
run alone establishes neither exhaustive coverage nor a theorem. Two
additional checks exposed different interpretations of shared fields.
Duplicating a log entry with `runs/./` in place of `runs/` passed validation
but the ledger rejected the duplicate path. Replacing numeric exit status
zero with JSON `false` failed validation but the ledger accepted it.
Require unique normalized paths and an actual integer exit code on both
sides. Continue to run the full validator before linking evidence.

An isolated runner prototype created a unique temporary file in the
output directory, replaced the manifest atomically and revalidated it
from disk. All 32 existing tests passed. An added test confirmed that
the result named `.manifest.json.tmp` survived intact.

## Research state

Use a fresh ledger for each case. The [ledger reference](../skills/research-state/references/ledger.md)
gives the event templates.

**Evidence scope.** Register the universal parity claim A. Attach the
computation above as E2 with explicit bounds and non-claims. Record a
synthetic independent pass E3 targeting E2. Now add proof E4 that one of two
consecutive integers is even. The brief combines `proof-recorded` and
`independent-pass-recorded`. The full handoff shows exactly which evidence
was reviewed. Require that relationship in the brief, including when a
negative review targets only one proof.

**Goal selection.** Register ten claims A0 through A9 and a claim Z depending
on all ten. Leave all without evidence. `handoff --goal Z` selects eleven
claims and prints the ten prerequisites. Put Z first, retain the omitted count
and cover the opposite ordering with a supported goal and unsupported inputs.

**Interleaving.** Preview the parity proof with `record-batch --dry-run`.
Have a second writer revise A to $4\mid n(n+1)$. Append the same original
proposals. The proof attaches to revision two and check reports zero issues.
The witness $n=1$ refutes the stronger statement. This is a
[documented limit](https://github.com/nidrissi/mathbox/blob/05e67a8fac4a7b38923e681ca62b1fdfb87d132e/skills/research-state/references/ledger.md#L68-L84)
of a local preview. Test an optional guard against both a changed journal
head and changed artifact bytes.

**Alternative proofs.** Give a claim B a dependency A. Register two proofs
of B, one via A and one direct. Changing A's sole proof artifact makes B
conditional. Revising B to remove A makes both proofs stale. In a separate
test, a previously opened route owned by B and resolving A remained ready
after that revision. A was absent from both selected and context claims,
and a new run was accepted. Reconsider the route before launching it. In
a format with individual proof dependencies, preserve the direct proof only
when its exact inputs and the statement are unchanged.

**Replay cost.** With CPython 3.14 on Linux, create 600 distinct claims in a
batch, with no evidence. Use either no edges or a chain with each claim
depending on its predecessor. Run `check --summary` in a fresh process three
times per implementation, alternating the order. The only prototype change
was guarding the call to `topological(claims)` in
[claim registration](https://github.com/nidrissi/mathbox/blob/05e67a8fac4a7b38923e681ca62b1fdfb87d132e/skills/research-state/scripts/research_state.py#L383-L400)
with `if revision > 1`.

| Shape | Current median | Prototype median |
|---|---:|---:|
| Independent | 0.182 s | 0.126 s |
| Chain | 3.696 s | 0.146 s |

New claims can depend only on older claims. Revising an existing vertex
can introduce a cycle. The prototype rejected both a self-cycle and an edge
from the first vertex to the last in the chain. Its 100 state regressions
passed. These local medians measure journal reads and process startup.
They give no general speed guarantee.

## Shared referee artifacts

**Listings.** In [the enumeration fixture](../evals/fixtures/referee-enumeration.tex),
move the entire verbatim listing to immediately after the section heading.
Insert a subsection heading immediately after the listing. Prepare with
`--split-level subsection`. The listing's unit is classified as a heading
only. Move the listing to just after the document begins and put a heading
immediately after it. The listing belongs to no unit, and a finding there
cannot be located. Both snapshots validate. The original fixture has a
reviewable listing. A lead-in containing just a comment is correctly skipped.

The [preparer](https://github.com/nidrissi/mathbox/blob/05e67a8fac4a7b38923e681ca62b1fdfb87d132e/skills/referee/scripts/prepare_manuscript.py#L473-L543)
needs two separate decisions. Literal text must never create fake TeX
structure. Nonempty literal text can still contain the entire argument.
Keep literal intervals for the content test and audit that substantive
body ranges are assigned exactly once. Manual full-source review can catch
this today. Scout [omits local passes](https://github.com/nidrissi/mathbox/blob/05e67a8fac4a7b38923e681ca62b1fdfb87d132e/math-scout/src/math_scout/workflow.py#L239-L245)
for skipped units.

**Reuse.** Prepare [the context fixture](../evals/fixtures/referee-context.tex)
twice with identical hashes. In each trial start with one native pass
containing exactly the [documented return fields](https://github.com/nidrissi/mathbox/blob/05e67a8fac4a7b38923e681ca62b1fdfb87d132e/skills/referee/references/review-protocol.md#L100-L109).
Account for the remaining work as unreviewed. Copy the pass bytes unchanged
into the second review. Mark the coordinator's new coverage row as reused,
preserve existing notes and recompute the findings digest.

| Original pass | Minimal raw pass | With original snapshot and coverage embedded |
|---|---|---|
| Complete notation pass | Fresh succeeds. Reuse fails with a snapshot error. | Both succeed. |
| Partial correctness pass checking only the definitions | Fresh succeeds. The reader accepts the coordinator's reuse claim despite the recorded limitation. | Fresh succeeds. Reuse correctly fails. |

[Coverage comparison](https://github.com/nidrissi/mathbox/blob/05e67a8fac4a7b38923e681ca62b1fdfb87d132e/skills/referee/scripts/review_artifacts.py#L381-L441)
is conditional on embedded data. Require an immutable receipt for reuse.
Historic unknowns stay unknown. If the original completion or inputs cannot
be established, keep the old observations as leads.

**Validation scope.** All fifteen lane and unit cells marked
`not_reviewed`, with explanations and zero pass files, yielded `Validated`.
Omitting a required cell was rejected. That is useful bookkeeping for an
interrupted run. Display a separate completion verdict. Using the
[reader's test fixture](https://github.com/nidrissi/mathbox/blob/05e67a8fac4a7b38923e681ca62b1fdfb87d132e/skills/referee/scripts/test_review_artifacts.py),
a fabricated quote with a valid body unit passed while an unlocatable
preamble quote failed. An unrelated report retaining the model line also
passed. Check source spans where resolvable, mark unresolved quotations
explicitly and bind the final report to the reconciled run.

## Revision review

Three fresh reviewers got identical local Git projects. The first saw the
eleven current skill descriptions. The second saw one additional candidate
called `review-revision`. In a follow-up trial the third saw the same
checklist linked from a broadened proof audit. Each chose an entry from
the supplied catalog, read the selected instructions and worked alone.
They received neither the scoring criteria nor the other answers.

> Review the current changes to the paper and the reply. Is the referee's
> point settled? Are the edits really surgical? Keep the answer concise.

The editor had restricted averaging to invertible group order, replaced
a dimension argument by rank–nullity and expanded one short introductory
sentence. Two applications in another file were unchanged. An untracked
reply declared both resolved.

All three found that the first example, the two cosets of $A_3$ in
$S_3$ over $\mathbb F_3$, admits the required projection despite the bad
citation. Send a vector to its coefficient sum times the constant vector
divided by two. In the regular three-cycle example every equivariant map to
the constant line sends all basis vectors to the same vector, hence kills
their sum. All three refuted the claimed splitting, flagged the abstract
and reply, protected the dimension result and identified the extra prose.
The Git state and all input hashes were unchanged. The current catalog
reader chose proof audit. The candidate reader started with revision
review and followed with proof audit. The third used only the broadened
proof audit, including its revision checklist. Both checklist readers
explicitly distinguished the inherited defects from the new reply.

This was a catalog simulation with one task per arm. It leaves actual
host selection and the risk of over-triggering on clean copyedits open.

## Finding policy

[Scout 0.6.0](https://github.com/nidrissi/mathbox/blob/05e67a8fac4a7b38923e681ca62b1fdfb87d132e/math-scout/CHANGELOG.md#L79-L85) removed a preference for
few findings. The [shared protocol](https://github.com/nidrissi/mathbox/blob/05e67a8fac4a7b38923e681ca62b1fdfb87d132e/skills/referee/references/review-protocol.md#L83-L89)
includes it. Two fresh, isolated native reviewers received the same synthetic
note about the difference operator on a cycle. One installed copy omitted
only the sentence “Prefer few strong findings.” Each reviewer worked alone
offline with the referee package. Each ran the five passes sequentially and
reported the exposure of later passes to earlier findings.

Each reviewer reconciled eight raw issues into the same four material
objections. For the shift $T$ on an $n$-cycle and $J=(I-T)^{-1}$ on real
zero-sum vectors, both showed the following.

- The successive differences form a basis, with squared norm two and
  adjacent inner product $-1$.
- Rotation commutes with $J$. Reflection $R$ gives $RJR=I-J$.
- A vector constant with opposite signs on two equal halves gives
  $\lVert Jy\rVert^2/\lVert y\rVert^2=n/8$ for its difference $y$.
  The proposed uniform norm bound of two fails at $n=34$.
- The determinant of the restricted shift is $(-1)^{n-1}$.

Both preserved the correct inverse and coordinate formula. I then repaired
the four statements and arguments, including an explicit real equality
case for the sharp norm. Two new isolated reviewers repeated the task on
the corrected manuscript. Both checked the formulas and returned no issues.

| Protocol | Manuscript | Raw issues | Reconciled concerns | Identical-input reuse |
|---|---|---:|---:|---|
| Current | Original | 8 | 4 | Failed, missing snapshot identity |
| Preference removed | Original | 8 | 4 | Passed |
| Current | Corrected | 0 | 0 | Passed |
| Preference removed | Corrected | 0 | 0 | Failed, missing snapshot identity |

All four source hashes, available quotations and fresh review validations
checked out. Reuse tests kept the pass bytes unchanged. The two failures
followed the absence of embedded snapshot identity under opposite prompt
variants. This supports deterministic receipt assembly. One synthetic
manuscript in two states provides little evidence for changing the finding
guidance. Repeat on difficult, noisy papers with distinct failure modes.

## Evaluation inventory

At this revision there are 211 per-skill behavioral cases and 196 binary
routing labels for 180 distinct prompts. Only 15 prompts occur in more than
one routing file. Of the 180, 91 have a positive label. A negative in one
file leaves other entry points unspecified. In the
[raw task inventory](../evals/cases.json), 21 cases target eight skills
directly. Add a bounded failed attempt, a retrospective with conflicting
status prose and a blocked integration with a valid independent edit to
exercise the remaining three entry points directly.

In an isolated copy I replaced the first proof-audit case successively
with `{}`, an object containing only an ID and a string.
`python3 scripts/check.py --static` exited 0 each time. The
[behavior check](https://github.com/nidrissi/mathbox/blob/05e67a8fac4a7b38923e681ca62b1fdfb87d132e/scripts/check.py#L272-L287) should require a case object,
a unique integer ID within the skill, nonempty prompt, expected output and
a nonempty list of substantive assertions. Preserve optional setup and
host metadata. This validates the evaluation inputs. Mathematical grading
still requires reading the derivation and artifacts.
