# Upgrading to Mathbox 5.0.0

All eleven skills retain their names and invocation policies. If you use
Mathbox 4.7, [start here](#if-you-already-use-mathbox-47). The table also
covers upgrades from Mathbox 4.6.0 and Math Scout 0.7.0. The plugin and CLI
ship independently. Check the installed commands before updating scripts.

| Existing work | What to do |
|---|---|
| A project with prose status files | Keep the current dashboard and indexes. No ledger is required. |
| A `recorded-evidence-v1` ledger | Use the new reader directly. Opt in separately to proof-specific inputs. |
| A local copy of `research_state.py` | Install the skill directory, including `research_handoff.py` and `research_support.py`. |
| A pending preview or packet | Check the current head, bytes and projection version before applying anything. |
| A saved v1 referee or Scout review | Keep the original as historical evidence. Prepare a new run for verified coverage and reuse. |
| A script using Scout `--dry-run` for counts | Switch to `estimate --remote`. Add `--yes` for an authorized noninteractive call. |
| A script reading `review/report.md` | Use `verify review/ --json` and read the reported path. Inspect a particular attempt directly. |

## If you already use Mathbox 4.7

The [roadmap changes](roadmap-v5-implementation.md) need no new ledger,
receipt or computation manifest format. Keep any existing pins. Refresh the
whole skill directory when upgrading a standalone copy. To compare the two
versions without changing your normal installation, [run the offline demo
or try two proof edits](../evals/try-mathbox.md).

- Helper 2.1 adds the read-only [alternatives view](../skills/research-state/references/alternatives.md)
  to existing v2 projects. With v1, inspect the proof artifacts manually.
  The view has no effect on route scores or journal contents.
- New referee prompts ask for the precise sentence supported by each
  serious concern. Keep previous reviews intact. Check the planned work
  and reuse decisions before a fresh review. For a prepared snapshot,
  [inspect candidate passages](../skills/referee/references/proof-uses.md)
  locally. The reader needs no new review.
- For a small [exact witness](../skills/computation-audit/references/witnesses.md)
  keep the model, witness and independent digest together. Existing
  computation runs retain their recorded scope.

## Check a revision without editing it

Ask [proof-audit](../skills/proof-audit/references/revision.md) whether a
proposed cut preserves the argument or a reply answers the referee. Identify
the baseline, candidate and response. Review includes deletions, untracked
inputs in scope, implicit uses and the strongest remaining promise. Give
separate edit instructions once the correction is settled. Keep whole-paper
review with [referee](../skills/referee/SKILL.md) and explicit propagation of
validated changes with [manuscript-integrate](../skills/manuscript-integrate/SKILL.md).

## Inspect a research decision

Run from the checkout, substituting the project path, claim and inputs.

```bash
tool=skills/research-state/scripts/research_state.py
python3 "$tool" --root PROJECT handoff --goal CLAIM --check
python3 "$tool" --root PROJECT handoff --goal CLAIM --check --compact
python3 "$tool" --root PROJECT --json pin-impact proofs/a.md reviews/a.md
```

The first two commands use one journal read each. Exit 1 still returns the
handoff and means the project has issues. Compare the scoped and global
counts before drawing conclusions. Exit 2 indicates a command or ledger
error. Full `--json handoff` retains the previous aggregate fields. Match
the reviews to individual evidence before relying on them. A path and hash
match can help find an old result but cannot prove who produced it.
[How to read the handoff](../skills/research-state/references/handoff.md)

For a checked local write, save the full `--json … --dry-run` output for
`record`, `record-batch` or `ingest`. After inspecting it supply the same
input and `--expect-preview FILE`. A changed request, journal, projection
or bound input invalidates the preview. Check every material change before
trying again. The lock coordinates journal writers. Other processes can
still change artifact files.
[Guarded write protocol](../skills/research-state/references/ledger.md#preview-and-guard-local-writes)

### Decide whether to upgrade a ledger

Use v2 when alternative proofs have different inputs or run outputs need
explicit provenance. First run `--json migrate` and compare the two projections.
The comparison leaves the project untouched. Upgrade only once all readers
and writers support helper 2.0 and the project has a verified backup.
The [changeover procedure](../skills/research-state/references/migration.md#enable-proof-specific-inputs)
uses the saved comparison, changes only the config and preserves old event
bytes. Older writers reject the changed projection. After the first v2
event, restoring the old config alone cannot undo the migration.
Equal projections can share the same stale artifacts or disputed claims.
Read the issues on both sides before deciding what evidence to rely on.

- In v2 list exact prior evidence IDs in every new proof's `requires`.
  Use an empty list for a direct proof. A computation also needs a
  mathematical coverage argument in the proof. Mandatory statement
  dependencies still apply to every proof. The helper conservatively
  rejects cycles across active alternatives.
- Record produced evidence in each new `run-result.evidence`, including
  narrower claims. Use an empty list when there is none. Match the
  [deferred packet](../skills/research-state/references/deferred-packet.md)
  version to the projection.
- In either projection use only fields relevant to the evidence kind. Pin
  a computation manifest as computation evidence. A proof cannot replace
  a counterexample by listing it under `supersedes`. Inspect changed route
  targets before starting a new execution.

## Recheck saved reviews

Prepare the manuscript again, especially if a listing was the only content
before the first section or between a section and its first subsection.
Version 2 of preparation covers these cases. External listings and other
unavailable sources still need an explicit check.

Use the [shared assembler](../skills/referee/references/assembly.md) for a
native review. Choose an output filesystem that supports hard links within
a directory. Both producers use them to publish evidence without replacing
an existing file. Check a prepared attempt with

```bash
python3 skills/referee/scripts/review_artifacts.py RUN --require-complete --json
```

The strict reader returns 0 for consistent completed coverage, 1 for
incomplete or historical evidence and 2 for invalid records. Inspect
conditional dependencies, exposure and manual locators even after exit 0.
A receipt binds bytes and a declared scope. Neither coverage nor reviewer
agreement establishes mathematical correctness.

For [Math Scout](../math-scout/README.md#usage), `plan` and `verify` run
locally. **Scout 0.7.0 sends text on `--dry-run`.** The revised CLI maps it
to `plan`. Both remote counts and paid review can send manuscript text,
including comments, to the selected providers. Inspect the plan first.
The latest successful report stays accessible through `review/latest.json`.
A matched complete review returns without provider calls. Use
`--refresh-synthesis` only when a new synthesis is wanted. Preserve the
entire review directory when moving records.

## Check experiment and source files

Validate a published computation manifest against the same project root
before linking it. Keep separate paths for inputs, logs, results and the
manifest. Manifest publication also needs hard link support. Resolve aliases
and stale evidence before recording a new result.
For cached literature, inspect actual file exclusions, tracked entries and
whether directory ignore rules travel with the repository. A local exclusion
alone does not protect another checkout.

See the [design review](revamp.md), [baseline reproductions](revamp-evidence.md)
and [validation results](../evals/results/revamp/README.md) for tradeoffs and
the scope of the tests.
