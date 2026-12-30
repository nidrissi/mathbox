---
name: research-init
description: >-
  Set up, plan a retrofit of, substantially revise, or migrate an AI-assisted mathematical research repository's agent architecture: AGENTS.md, CLAUDE.md, live status/history, workflow files and their authority structure, including moving a flat research log into program indexes. Use only on an explicit request. Do not use for an ordinary research attempt, closing out one named program or phase, or a read-only project retrospective.
---

# Mathematical research repository initializer

Configure a durable project layer; use installed Mathbox workflows rather than
regenerating them locally. Keep stable rules in instructions, recurring procedures
in skills, mutable facts in records and deterministic enforcement in code.

For a new durable entry, note the first observed UTC time and key decisions.
When filing, save one [timeline file](references/timeline.md) per checkpoint
if permitted. Exclude `.mathbox-timeline/` from ordinary reads and searches.

## Non-negotiable behavior

- Run only on explicit request. A migration plan is read-only.
- Inspect before asking for safely discoverable facts; ask at most five material
  questions together.
- Present a reviewable file plan before writing unless immediate execution is
  already authorized. Do not re-request authority for routine work in scope.
- Even when authorized, obtain review of a legacy-history mapping and any
  authority-ambiguous replacement before applying it. Preserve substantive
  existing material and unrelated work; expose conflicts and a reviewable diff.
- Never invent commands, status, conventions, paths or permissions. Do not
  commit, push, install dependencies, upload or contact others without authority.

## Phase 1 — inspect read-only

Identify the requested project directory and compare it with the enclosing Git
top level, if any. The installed [inspect_repo.py](scripts/inspect_repo.py)
resolves its scan root to that top level. For a whole-repository setup or a
standalone directory outside Git, pass every request-designated cache as a
repeatable project-relative `--cache-dir` before scanning (omit it if none):

```bash
python3 <skill-directory>/scripts/inspect_repo.py --root PROJECT --cache-dir CACHE_PATH
```

Resolve this skill's actual location rather than guessing a project path.
For a nested project without authorization to scan the enclosing repository,
or if the helper cannot express all exclusions, inventory the requested subtree
directly. Prune caches before opening files and respect symlink boundaries,
including when reading applicable ancestor instructions and declared paths.
Record the initial in-scope Git status or, if unavailable, the initial file
inventory. Both `--full` and `--format json` expand the output at the selected
scan depth (default five). Inspect declared paths and instructions governing
proposed edits even beyond that depth. Before proposing a new live dashboard,
search eligible filenames throughout the authorized tree with the same
exclusions. Keep authority unresolved if necessary coverage is unavailable.
Resolve omitted current-path findings
before authority/edit decisions; historical link overflow alone need not be
loaded. Exclude caches and `.mathbox-timeline/` from Git comparisons and
file reads. Use the inspector's reported Git status exclusions for later
comparisons. When checking the parent repository's Git status, the inspector
skips the whole submodule if it holds a designated cache or has its own
checkpoint timeline.
Coverage and tracked-entry counts stay unverified for caches inside a nested
repository or another excluded cache. Report a declared map that points outside
the project with its declaration and the reason inspection was skipped.

The inspector finds instructions, role aliases, declared paths, cache conventions,
manifest/log classifications, skills, broken references and dashboard/handoff
candidates. Supply judgments it cannot make:

- designate actual authority among candidates and verify entry-point links to
  relevant closeouts, route indexes and records;
- distinguish stable rules from mutable status and source-derived candidate
  assertions from checked facts;
- resolve certain broken links versus tentative path-shaped references;
- identify whether flat linked history needs sharding or legacy/mixed prose
  needs lossless extraction;
- check root `CLAUDE.md` imports `@AGENTS.md` when both exist.

Sizes, filenames and dated-marker counts are review prompts, not verdicts about
mathematical status or permission to remove history. Produce a fact sheet of
observations, tentative inferences, conflicts and missing information.

Inventory source policies only. If substantive checks are also requested, use
the available `literature-check` skill in a subsequent work package, or check
the exact source directly if the skill is unavailable.

## Phase 2 — interview adaptively

Read [interview.md](references/interview.md), including manuscript constraints
when applicable. Resolve material goal/deliverable, evidence thresholds, authority,
conventions, edit boundaries, checks, confidentiality, Git and definition of done.
Distinguish theorem goal from near-term output, proof from finite evidence,
chain-level from derived claims, and personal preferences from shared policy.
Never infer submission constraints or page budgets from filenames or venue norms.

## Phase 3 — propose before writing

Present facts/conflicts and exact files to create, modify, move, archive or retain;
source-of-truth hierarchy; rules retained/moved/automated; protected paths and
approval boundaries; verified fast/targeted/full/manuscript checks; migration
risks; and the [skill-layer decision](references/skill-layer.md).

Include cache retention/ignore policy, retaining a safely identified alternate
cache rather than creating a duplicate. Identify unverified source-derived
inventories and the verification package required before promotion. For a
manuscript deliverable give confirmed constraints and a complete page budget
with unknowns explicit. Existing live-file migrations need a source/destination
crosswalk, pin baseline and unresolved authority conflicts before replacement.

## Existing-file and history migration

Follow [existing-repo-migration.md](references/existing-repo-migration.md) for all
baseline, crosswalk, pin-aware editing and history migration mechanics. Route by
inspector class: `long-form-legacy`/`mixed` needs reviewed extraction;
`compact-linked-index` may need reviewed sharding if the flat index is too large;
`unstructured` needs manual inventory before classification. Detection alone
never authorizes rewriting. A plan-only request ends at the reviewable plan.
A plugin upgrade alone does not authorize a project migration or hash refresh.

Use available `research-state` for optional ledger adoption or evidence revisions.
If unavailable, preserve prose records and report the limitation.
Never import confident prose as proof.

## Phase 4 — write the authorized project layer

Before saving a durable record, proof, report or authored JSON, follow
[attribution.md](references/attribution.md). Use the author's exact
execution ID when available. In native Codex, check the current turn with
[codex_model.py](scripts/codex_model.py) before falling back to the session
designation, host persona family or host alone, in that order. Keep the same
qualified value in Markdown and JSON `model_id`. With no reliable identity,
use `unknown` in Markdown and `null` in JSON.

Read [output-contract.md](references/output-contract.md) **before writing**.
Before editing, capture the initial contents or hashes of affected and explicitly
preserved files, including untracked files. In Git, also record their index modes
and blob IDs. Retain enough original content to distinguish existing work from
the intended edits. Record absent paths and compare preserved files and index
entries with this baseline after writing.
Use assets selectively, delete unused sections and replace scaffolding values:

| Asset | Default destination |
|---|---|
| [AGENTS.template.md](assets/AGENTS.template.md) | `AGENTS.md` |
| [CLAUDE.template.md](assets/CLAUDE.template.md) | optional `CLAUDE.md` |
| [PROJECT_CHARTER.template.md](assets/PROJECT_CHARTER.template.md) | `PROJECT_CHARTER.md` |
| [RESEARCH_STATUS.template.md](assets/RESEARCH_STATUS.template.md) | one of `RESEARCH_STATUS.md` / `HANDOFF.md` |
| [PROOF_OBLIGATIONS.template.md](assets/PROOF_OBLIGATIONS.template.md) | `PROOF_OBLIGATIONS.md` / `CLAIMS.md` |
| [CONVENTIONS.template.md](assets/CONVENTIONS.template.md) | `CONVENTION_REGISTRY.md` / `CONVENTIONS.md` |
| [LITERATURE.template.md](assets/LITERATURE.template.md) | `LITERATURE_LEDGER.md` / `LITERATURE.md` |
| [RESEARCH_LOG.template.md](assets/RESEARCH_LOG.template.md) | `RESEARCH_LOG.md` |
| [VERIFICATION.template.md](assets/VERIFICATION.template.md) | `VERIFICATION.md` |

Explicit project-designated paths override these defaults. Exactly one designated
live dashboard states current evidence, blocker and next action. Record mission,
deliverable, success, fallback and exclusions in the charter, or an `AGENTS.md`
*Mission* section when there is no charter. Other root instructions contain
stable local rules, authority/edit boundaries, checks and pointers rather than
mutable facts. `CLAUDE.md` is optional when sessions load `AGENTS.md` directly;
otherwise it imports that file and holds only genuine host additions.

Use optional claims, conventions and literature records as needed. Define
**history entry point**, **route index** and **route record** as navigation,
compact outcome links and immutable standalone route detail respectively. A
small project can combine entry point/index; sustained programs link through
program/phase indexes. Keep exactly one live view and search growing history
instead of imposing full loads. Preserve checkpoint material and active pins
before replacing live narratives; migration reference gives these rules.

Authorized retention needs a documented cache convention and tracked ignore
rule. Nested instructions serve only genuinely local invariants. Verification
commands and mathematical benchmarks must be concrete and discovered/supplied.

For frequently changing dependencies consider optional ledger adoption, with
one generated live view and only checked artifacts. It does not certify proofs.
For sustained work make `research-program` discoverable without copying its
workflow into root instructions.

## Skill-layer rule

Default to **no project skills**. Never synthesize local copies of canonical
Mathbox skills or write skills under root `skills/`. The inspector's `CANONICAL`
set defines the catalog; consult the skill-layer reference for approved project
skills and authorized exact versioned vendoring.

For a reusable local method, prefer an [on-demand pointer](references/skill-layer.md#local-methods)
from the relevant convention to a worked success, a near miss and an
existing checker. Verify the scope and destinations. Omit it when unrelated.
Discovery of a checker gives no authority to run it.

## Phase 5 — validate and report

Remove placeholders outside intentional fenced format examples; verify paths
exist or are explicitly planned and commands were discovered/supplied. Check
authority, evidence/review/freshness, Git/network and edit boundaries for conflicts.
Review all live-view candidates and broken paths without silently choosing
an authority. Keep instructions limited to stable rules and pointers; detailed
procedures and repeated mutable facts signal excess load.

Flag misplaced root skills, same-name wrappers and unapproved or altered canonical
copies. Verify authorized vendored copies against their recorded version and
checksum. Verify directory-wide coverage of the designated cache by a tracked
project ignore file. Report missing or unverified coverage until an authorized
fix is rechecked.

Run the cheapest verified project check when authorized. Reconcile the plan
and baseline with the final in-scope paths. In Git, inspect staged and unstaged
diffs and run `git diff --cached --check` and `git diff --check` within scope.
Restrict these commands to the affected paths or apply the reported exclusions
to each comparison, including status refreshes.
List untracked files individually and inspect newly created deliverables directly,
without staging them. Without Git, compare file inventories, review the actual
new and edited files, and report the unavailable Git checks.
For migrations compare the complete crosswalk, pins, issues, claims, protected
rules and links with baseline; distinguish old issues from introduced ones.

Report files/hierarchy, moved rules and destinations, checks and skipped reasons,
remaining conflicts/commands, plugin availability and archived skills. Give one
recommended invocation and how to verify instruction/skill loading in a fresh
session. Migration reports also identify preserved history and freshness issues.
