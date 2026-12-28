---
name: manuscript-integrate
description: >-
  Integrate an already validated mathematical result, correction, citation or response to referee comments into an authoritative LaTeX manuscript while preserving hypotheses, evidence status, notation and dependencies. Use only on explicit requests to make the changes. Exclude questions about a proposed edit or a reply's accuracy, new proof development and routine copyediting.
---

# Manuscript integration

Transfer validated mathematics into the live manuscript. Integration does not
supply mathematical validation or human review.

For a new durable entry, note the first observed UTC time and key decisions.
When filing, save one [timeline file](references/timeline.md) per checkpoint
if permitted. Exclude `.mathbox-timeline/` from ordinary reads and searches.

Treat questions about a cut or a proposed response as review requests.
Use bounded revision review in `proof-audit` if available. If permission to
edit follows later, re-read the live files and verify that the approved scope
and supporting revision still match. Preserve unrelated work and keep any
circulated letter intact. Write a separate correction only when requested.

## Preconditions

1. Determine repository root, inspect the worktree, and read applicable
   instructions.
2. Resolve the authoritative manuscript, proof source, current status/claims,
   conventions, literature record, bibliography, and verification commands.
3. Identify the exact validated result and its evidence/review status.
   If `.mathbox/` is present, use the available `research-state` workflow to
   check the current claim revision, artifact freshness and dependency closure.
   Match reviews to the exact evidence being integrated. Check proof-specific
   inputs and active challenges even if another argument supports the claim.
   Use one `pin-impact PATH...` lookup for the files that could change.
   Read the proof itself; a generated `proved` label does not validate it.
4. To integrate a result as established, require current durable evidence for
   its exact statement and scope: proved, externally proved, or computationally
   verified within the stated range, with no active failed review. A label alone
   is insufficient. Block promotion of stale, heuristic, unvalidated or gappy
   input. Route correctness questions through the available `proof-audit` skill
   and new arguments through the available `research-attempt` skill. If the
   relevant skill is unavailable, return the exact obligation. Do not repair
   proofs here. Block an item when conflicting sources leave its validated
   statement or revision unresolved. When the validated revision is clear,
   correct authorized downstream records that disagree with it. Stop if the
   authoritative manuscript is ambiguous.
5. Route unchecked external inputs through the available `literature-check` skill,
   or check the exact source directly if unavailable. When a premise remains
   unverified, integrate a conditional statement only on explicit request and
   only if current durable evidence establishes the exact conclusion assuming
   that premise. Read and link that evidence, state the premise explicitly and
   mark the result conditional. For any blocked item, report the missing
   obligation, preserve the existing status of the item and its dependents,
   and continue authorized edits with independent support.
6. Validated citation changes, corrections and removals need support for the
   change, not positive proof evidence for a claim no longer asserted.

## Build the integration map

- Identify the source result or correction, its durable location, the target
  section and its place in the theorem hierarchy.
- Match exact hypotheses, coefficient regime, grading, signs, variance,
  range, exceptions and notation. List external dependencies and citations.
- Trace affected statements, introduction claims, examples, cross-references,
  implicit uses of any deleted step and any reply in scope.
- For a shortened or replaced proof, match the exact fact consumed with
  the validated replacement and its governing assumptions. Keep a missing
  comparison map or stronger hypothesis open. A suggested bridge or a
  checked alternative proof of the same claim does not validate the cut.
- Identify project maps, theorem inventories, source guides, status files and
  verification benchmarks whose meaning depends on the change.
- State the validation plan and any obligation for human review.

## Edit

- Change the smallest coherent manuscript region.
- Keep hypotheses adjacent to the claim and preserve every limitation.
- Preserve project evidence labels: proved, externally proved, computationally
  verified in a stated range, conditional, heuristic and conjectural.
- Do not make a publishable theorem depend accidentally on an optional stronger
  conjecture or unfinished route.
- Preserve historical source files; correct the live manuscript and record the
  correction rather than rewriting chronology.
- Update notation, theorem names/numbers, references, citations, introduction,
  comparison, and outlook only where the result requires it.
- If a protected dependent cannot be changed, mark the exact conflict and do
  not report propagation complete.
- Do not edit generated output or bibliography entries without checking the
  project's source convention.

Use [integration-checklist.md](references/integration-checklist.md) for
load-bearing theorem changes.

## Synchronize durable state

Before saving a durable record, proof, report or authored JSON, follow
[attribution.md](references/attribution.md). Use the author's exact
execution ID when available. In native Codex, check the current turn with
[codex_model.py](scripts/codex_model.py) before falling back to the session
designation, host persona family or host alone, in that order. Keep the same
qualified value in Markdown and JSON `model_id`. With no reliable identity,
use `unknown` in Markdown and `null` in JSON.

When integration changes a claim's statement, scope or status and the project
keeps research records, update only the durable artifacts made stale by the
change. Link the existing validated proof revision when its content still
supports the integrated statement. Bring affected claims/status entries up to
date and record the change once in a standalone record with a compact linked
route-index entry. Reuse current records and index entries that already capture
the change. Use designated paths, or `research/records/` and `RESEARCH_LOG.md`
when records already exist. Do not put route details in the index, rewrite
indexed history, or log routine prose or formatting. Keep any specialist or
human-review obligation open until it has actually occurred.

## Verify

1. Use the available `proofread-math` skill over changed TeX and context,
   or apply conservative proofreading directly if unavailable.
2. Run the targeted mathematical verifier when documented; otherwise report not run.
3. Run the documented manuscript build; otherwise report not run.
4. Inspect undefined references/citations, warnings in the changed region,
   theorem numbering, bibliography changes, and `git diff --check`.
5. Search for the superseded statement, scope and terminology across declared
   dependents; classify each remaining occurrence as current, historical or
   stale.
6. Review the final diff, including deletions, for unintended semantic or
   generated-file changes. Recheck the strongest remaining use and compare
   each authorized response with the text now on the page.
   For prose-only changes compare ordered math tokens, macro definitions
   effective at each use, references and local bindings with the pre-edit
   version. Revisit unchanged displays under changed definitions. Identify
   any drift or unresolved expansion for review.

## Report

Report the integrated result, files changed, source evidence, claim/status
changes, commands and warnings, unresolved mathematical or manuscript risk, and
remaining human review. A clean build or proofreading pass does not validate
mathematical correctness.
