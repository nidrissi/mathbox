# Mathbox design review

This review describes the starting point at `05e67a8` (Mathbox 4.6.0 and
Math Scout 0.7.0) and the original proposals. For the resulting commands,
compatibility choices and checks, see the [upgrade guide](upgrade.md).
The [reproduction notes](revamp-evidence.md) and
[Scout review](scout-revamp.md) document the baseline.

**Start with the moments when a researcher decides what to trust.** A referee
reply can outpace its proof. A successful research run can leave the original
question open. An independent check of a computation can appear next to a
proof that nobody independently reviewed. A single status label loses the
distinctions that matter for each decision.

Keep the independently installable skills, separate Scout releases, original
proofs, append-only journal and offline helpers. Change what gets shown first,
how a revision is reviewed and how both products record coverage. The most
valuable breaking change would be a review format that both producers can
actually resume.

## Precautions for Mathbox 4.6.0 and Scout 0.7.0

- Check Git's treatment of actual cache files before staging work. A
  [negated rule](revamp-evidence.md#literature-cache) can leave a PDF
  visible even when the cache reports success.
- Run the manifest validator on the published result. Inspect the evidence
  receipt to confirm that it pins the inputs and outputs you rely on.
- Read `handoff --goal CLAIM --full` for a consequential decision. Follow
  each review to its target evidence and check the underlying argument.
- In Scout, treat `--dry-run` as remote token counting. Use the existing
  [offline reader](https://github.com/nidrissi/mathbox/blob/05e67a8fac4a7b38923e681ca62b1fdfb87d132e/math-scout/README.md#review-files-and-migration)
  to inspect a stored run. Look at the coverage rows before relying on it.

## Order of work

| Order | Change | First acceptance test |
|---|---|---|
| 1 | Fix the cache, experiment runner, manuscript preparation and Scout request handling | An unignored PDF stays unwritten, a successful run validates immediately, listings get reviewed and a failed refresh preserves the last report. |
| 2 | Change the research handoff and batch the common lookups | A fresh reader can identify the requested goal, the exact reviewed evidence, the remaining blocker and what to try next without loading the journal into context. |
| 3 | Pilot revision review inside `proof-audit` | On a paper plus reply, find an inherited failure exposed by the change, preserve a true neighboring result and leave the worktree untouched on a question. |
| 4 | Give the native referee and Scout a shared review writer and reader | The same fresh, reused, partial and interrupted passes give the same coverage verdict in either product. |
| 5 | Introduce explicit proof dependencies and a local-first Scout CLI in separate major releases | Old artifacts remain readable. Old writers reject unsupported semantics. No remote call can occur during local planning. |

Work on the first three can proceed independently. Ship each change with its
own regression. Reserve the format changes for after both old and new readers
have migration tests.

## Start with the author's question

A researcher should be able to ask a short question and get a proportional
answer. A project may require more verification. The following defaults would
apply within that authority.

| Request | Proposed first response | Expand when needed |
|---|---|---|
| “Can we cut this proof?” | Identify which conclusion each later use needs. Say what can go and what must stay. | Check the exact replacement source and the strongest use. |
| “Is this reply accurate?” | Compare each answer with the text now on the page. List outstanding obligations and overstatements. | Audit disputed implications, including unchanged consumers. |
| “Where are we?” | Answer for the named target and current checkpoint. Distinguish the best restricted result from the remaining question. | Show the relevant evidence and other live routes. |
| “Try to settle this.” | State exactly what would settle it and start the cheapest distinguishing test. | Use a program for sustained work and a single attempt for a bounded route. |

A plain mathematical question generally needs no files. An existing project's
index and dashboard remain authoritative according to its rules. Keep
session bookkeeping out of the manuscript and out of a short user-facing
answer unless it affects confidence or the next decision.

## Give revision review an owner

The [referee](../skills/referee/SKILL.md) owns whole manuscripts.
[Proofreading](../skills/proofread-math/SKILL.md) preserves meaning.
[Integration](../skills/manuscript-integrate/SKILL.md) transfers validated
results on an explicit request. [Proof audit](../skills/proof-audit/SKILL.md)
owns a focused implication. A revision can cut across all four without
calling for a whole-paper report or permission to edit.

Try a **bounded revision mode** in proof audit first. Load a short reference
only for a diff, a proposed deletion or a response being checked against the
manuscript. Keep purely linguistic edits with proofreading. For a request
about exposition beyond copyediting, allow a scoped reading of the affected
passage and say where a first-time reader would get stuck. If this broadens
proof audit enough to confuse routing, test a separate `review-revision`
entry against exactly the same cases.

1. Establish the base and candidate, including relevant uncommitted inputs
   and the supplied reply. Read the resulting argument before seeing prior
   objections when a fresh reading matters. Disclose earlier exposure.
2. Compare insertions and **deletions**. Trace the changed promise through
   the proof, uses with and without explicit references, abstract, other
   papers in scope and response. Stop a branch once its obligation is
   unchanged or its effect is accounted for. Say which consumers were
   unavailable.
3. Test the smallest case affected by a changed hypothesis. A bad proof can
   have a true conclusion. Require an admissible witness before reporting a
   refutation. Check at least one nearby result that ought to survive.
4. For each consequential finding give a locator, its origin, its effect and
   the smallest sufficient response. Separate newly introduced defects,
   inherited defects exposed by the change and optional improvements.
   Reconcile each referee request against the live text and the reply.
5. Answer questions about edits in review mode. If editing is authorized,
   preserve correct surrounding wording. Route a genuinely new proof to
   the research workflow, then verify the exact revision before integration.
   Recheck affected consumers after shortening.

For a letter, check the exact formula the recipient will see. Compare
hypotheses and conventions on both sides of any translation. For example,
after changing a graded transpose convention, calculate one case where the
two sign rules differ. If a copy has already circulated, preserve it and
prepare any requested correction separately.

In a [three-way trial](revamp-evidence.md#revision-review), all three readers
found the central mathematical defects. Both checklist variants made their
origin explicit. The version inside proof audit preserved the public
inventory. Test that version on more cases, including negative routing
cases, before committing to another name.

## Rewrite the default handoff

The [current brief](https://github.com/nidrissi/mathbox/blob/05e67a8fac4a7b38923e681ca62b1fdfb87d132e/skills/research-state/scripts/research_state.py#L1537-L1568)
sorts claims by support and ID and takes ten. Even a goal-specific handoff can
omit its own goal. The full view preserves important distinctions but makes a
reader reconstruct the answer from separate collections. Keep the full
export. Change the brief and add a compact structured view for agents.

A first screen for a synthetic project could read as follows.

> **Goal A, revision 1.** Is $n(n+1)$ even for every integer $n$?
>
> **Proof E4.** Recorded in `proof.md`. No independent pass on this proof.
>
> **Computation E2.** Checked $0\leq n\leq20$. Independent pass E3 covers
> those 21 values only.
>
> **Next decision.** Check E4 before promoting the
> universal claim under the project's review policy.

The helper should reproduce the recorded statement, conditions, artifact
paths and review edges. The skill supplies mathematical interpretation after
reading the cited material. Here it can answer yes because one of two
consecutive integers is even. It must leave an absent next step unknown.
Never manufacture a verdict from the number of successful runs.

- Put the requested goal first, even when it is supported. Show its exact
  statement and revision. Put blockers, disputes, failed or conditional
  reviews and stale dependencies ahead of unrelated history. Show scoped
  and global issue counts separately with an explicit way to expand them.
- Pair every review with the evidence ID, kind, scope and artifact it
  actually covers. Keep challenges and independent passes on different
  records distinct. Retain the old aggregate fields for existing JSON clients
  during migration.
- For each active target, show the latest reconciled progress, the remaining
  difference from the target and the next discriminating question. Preserve
  unresolved parallel returns and conflicts. A route can advance a goal
  without becoming one of its logical prerequisites.
- Link a run to the evidence it produced. For old histories an exact artifact
  path and hash match can suggest related records. Label that match as a
  navigation aid. A shared file proves neither logical dependence nor review.
  Require explicit links for new records under the updated schema.

Keep [research-program](../skills/research-program/SKILL.md) and
[research-attempt](../skills/research-attempt/SKILL.md) as distinct entry
points. One persists across route failures. The other has a bounded stopping
condition that a coordinator can delegate. Give both the same short
checkpoint format. Record the target, changed result and scope, evidence
and review, remaining obstruction and next test. An unresolved target stays
visible through compaction. Preserve the existing
[closeout process](../skills/research-program/references/program-closeout.md)
and let projects keep their existing dashboard. Measure how quickly a new
reader can answer the target question. A line limit alone rewards long
paragraphs.

### Speed up the work people repeat

Offer `pin-impact PATH...` with a single journal read, one dependency map
and per-path results. Preserve the current single-path response. Normalize
all paths first and report an invalid request before giving a misleading
partial answer. Include relocated, released and still-active pins in the
tests. Add a combined check and goal view for clients that currently
perform two replays. Keep fresh artifact checks for every decision that
uses them.

Skip full cycle detection only when first registering a claim. Dependencies
already have to exist. Every revision still needs cycle detection.
The [isolated trial](revamp-evidence.md#research-state) cut the time for a
600-claim chain from 3.70 s to 0.15 s. Batch the repeated reads before taking
on a persistent cache or database and its invalidation rules.

### Make new evidence exact

In the current [projection](https://github.com/nidrissi/mathbox/blob/05e67a8fac4a7b38923e681ca62b1fdfb87d132e/skills/research-state/scripts/research_state.py#L1269-L1336),
dependencies belong to the claim. Two proofs of the same theorem inherit
the same prerequisites. An unnecessary premise can therefore block
an independent argument. A claim revision also changes the snapshot used by
every proof. This is safe but expensive to recover from.

First, make local previews checkable at append time. Return the observed
journal head and resolved artifact hashes. Accept an expected head and
bindings on append, compare inside the writer lock and reject a stale
preview before writing any prefix. Reuse the guarded
[deferred packet](../skills/research-state/references/deferred-packet.md)
machinery where possible. Reject irrelevant evidence fields on new writes,
including a computation manifest supplied only on a proof.

For the next state format, separate necessary assumptions of the statement
from the exact prerequisites used by an individual proof. A bridge from a
finite run to a theorem must identify the computation evidence and supply
the mathematical coverage argument. Losing that evidence should disable
only paths that require it. A live counterexample or a failed review must
remain visible even if an alternative proof exists. Exclude circular
support. A revision must also trigger reconsideration of routes whose
targets no longer belong to the revised goal.

Migrate with a side-by-side, read-only projection first. Inherit old
claim-wide dependencies conservatively and require explicit evidence for
any relaxation. Compare disputes, stale records, reviews, relocations and
route eligibility before opting in. Use the existing
[projection version check](https://github.com/nidrissi/mathbox/blob/05e67a8fac4a7b38923e681ca62b1fdfb87d132e/skills/research-state/scripts/research_state.py#L631-L640)
to stop old writers. Keep original event bytes and hashes intact. Once new
events exist, a rollback requires a compatible reader or a verified export.
Changing the version back would lose semantics.

## Use one writer for referee reviews

The native referee and Scout share preparation and validation. They still
produce different amounts of information for the reader. A minimal native
pass can validate today and become ambiguous on reuse. A completed
whole-paper pass can lack the required identity. An incomplete local pass
can gain reused status when the coordinator changes a row.

Put a standard-library assembler next to the
[reader](https://github.com/nidrissi/mathbox/blob/05e67a8fac4a7b38923e681ca62b1fdfb87d132e/skills/referee/scripts/review_artifacts.py) in the canonical
referee package. Use it from the installed skill and the independent Scout
wheel. Keep manual and non-executable reviews possible with explicit limits.

| Record | Owner | Meaning |
|---|---|---|
| Snapshot | Preparation helper | Exact source, contract, reviewable units and limitations |
| Observation | Reviewer | What was read, checks, findings, unchecked scopes and exposure |
| Receipt | Runner or native assembler | Byte identity of the observation, snapshot, inspected scope, coverage, available execution provenance and failure category |
| Reuse decision | Current coordinator and helper | Which original receipt applies, current unit mapping and justification |
| Reconciliation | Final reviewer | Disposition of every finding and prior lead, supported conclusions and unanswered questions |

The model should explain the mathematics. Code can compute hashes, build
the coverage matrix, verify resolvable source quotations and preserve
identifiers. Keep unknown model settings unknown. Preserve limitations even
when a later coordinator adds context. A receipt can bind a statement to
an artifact. It cannot certify independence, actual reading or correctness.

Split validation into three questions. Are the records internally
consistent? Which required cells were actually checked? Can this exact
observation be reused here? Support saving partial reviews. Offer a strict
completion check for publication. Mark historical evidence with insufficient
identity or coverage as usable leads and schedule the missing checks. Preserve
v1 raw bytes. Ship the dual reader first, then the writer. Test both producer
directions in the copied skill and the wheel built from the source distribution.

## Change how the suite earns confidence

The previous [suite review](suite-review-plan.md) explicitly left acceptance
work open. The [evaluation guide](../evals/README.md) already distinguishes
package checks, skill applicability and host selection. Apply that distinction
to the next release.

- Maintain a small cross-skill routing set. For each task record acceptable
  first choices, specialists that may follow, excluded entries, and whether
  a host should select anything automatically. Preserve explicit-only
  invocation policies. Test single-skill installs as well as a full catalog.
- Add short sequences of user turns. Include a question followed by permission
  to edit, a change of hypothesis after a preview, a fresh reader after
  compaction and a retry after partial review. Grade the actual diff, proof,
  restored state and untouched files. Include correct manuscripts and clean
  revisions to catch unnecessary changes.
- Make the release check run the deterministic producer-to-consumer cases
  in the [evidence notes](revamp-evidence.md). Keep mathematical evaluation
  separate. Freeze the task and rubric, have a fresh agent run it, then have
  a different reviewer inspect the raw work. Report missed material defects,
  unsupported objections, incorrect scope and effort to reach a decision.
- Record actual host selection separately from catalog simulation. A low
  trigger count alone is weak grounds for deleting a skill, especially
  setup, retrospective or integration. Retire a name only after testing
  explicit references in project instructions and documenting a migration.

A good release should let a new reader reconstruct **what changed, what
was checked and what remains open** without trusting a summary or reading
every previous session.
