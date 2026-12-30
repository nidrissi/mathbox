# Changelog

All notable changes to Mathbox are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and releases use
[Semantic Versioning](https://semver.org/spec/v2.0.0.html). The version is the
one declared in `.antigravity-plugin/plugin.json`, `.claude-plugin/plugin.json`,
`.codex-plugin/plugin.json` and `.claude-plugin/marketplace.json`. The
research-state ledger and computation
manifests have their own schema versions, independent of the plugin version.

## [Unreleased]

### Added

- When project permissions allow, Mathbox skills now save one file in
  `.mathbox-timeline/` per substantive checkpoint. It summarizes the
  original request, turning points, contributors, observed times, inputs,
  outputs and decisions. Ordinary research and handoffs skip these files.
  Ask `research-state` to reconstruct a timeline or use its optional
  `timeline.py` helper to file, check and filter entries. Prose projects
  and existing ledgers need no migration. [#53](https://github.com/nidrissi/mathbox/pull/53)
- The timeline helper validates normalized references before filing.
  It requires directory-relative no-follow operations and preserves files
  owned by other writers on collisions. It reports malformed files with
  exit 1 and I/O failures with exit 2, showing valid records in either case.
  [#53](https://github.com/nidrissi/mathbox/pull/53)

### Changed

- The ledger rejects checkpoint pins, including existing files named in
  deferred packets. Earlier events still replay and freshness checks flag
  affected pins without opening the archive. The repository inspector and
  experiment runner skip timeline files in their own Git checks. Saving
  a checkpoint leaves Git tracking and ignore rules unchanged. Computation
  contracts, evidence and run outputs must stay outside the archive.
  [#53](https://github.com/nidrissi/mathbox/pull/53)
- Referee and Math Scout stop preparation when a manuscript or include
  points into the timeline. Scout also refuses checkpoint paths as prior leads.
  The updated referee instructions change the review contract. Passes
  saved under the previous contract require a fresh review.
  [#53](https://github.com/nidrissi/mathbox/pull/53)

## [5.0.0] — 2026-12-17 — Proof revisions, discovery and theorem search

The [v5 roadmap](https://github.com/nidrissi/mathbox/blob/v5.0.0/docs/roadmap-v5.md)
guides these changes in [#44](https://github.com/nidrissi/mathbox/pull/44).
See the [examples and trial results](https://github.com/nidrissi/mathbox/blob/v5.0.0/docs/roadmap-v5-implementation.md)
for what each check establishes. All eleven skills keep their names and
invocation policies. [Upgrading from 4.7](https://github.com/nidrissi/mathbox/blob/v5.0.0/docs/upgrade.md#if-you-already-use-mathbox-47)
requires no data migration.

### Added

- The optional `referee` helper `proof_uses.py` compares candidate uses of a
  prepared statement with an earlier version and locally supplied evidence.
  It distinguishes single labels containing commas from reference lists,
  checks literal matches against the source and rejects repeated annotation keys.
  Inspect JSON or an offline page with collapsible assessments. Neither
  output changes coverage or records dependencies.
- `research-state alternatives --goal CLAIM` shows which recorded v2
  arguments could survive a hypothetical loss of a claim or exact evidence.
  It lists minimal unresolved inputs and losses, preserving failed proof IDs,
  the original route ranking and the existing journal format. A premise
  whose recorded proofs are all stale, failed or withdrawn stays an open
  assumption, shown with those records.
- `computation-audit` can replay a nonzero homology class or both bounds
  on matrix rank over the rationals or a small prime field. The independent
  `check_witness.py` helper checks exact arithmetic against pinned input
  bytes using standard Python. The rational size limit applies to products
  and partial sums even if later terms cancel.
- `computation-audit` can compare two Koszul sign calculations, check
  permutation endpoints, identify distinguishing parities and expose
  integer shifts hidden by parity.
  Computation audits and bounded attempts can test a reduced witness,
  restore orbit counts and reuse checked examples to separate predictions.
- Contributors can reproduce the [development trials](https://github.com/nidrissi/mathbox/blob/v5.0.0/evals/results/roadmap-v5/README.md)
  and [screen paired revision grades](https://github.com/nidrissi/mathbox/blob/v5.0.0/evals/roadmap/README.md) with
  separate counts for diagnoses, false blockers and false assurances.
  The paired bootstrap gives the same intervals in any run order.
  The three-cubes replay checks integer triples, accepts cancelling
  pairs and rejects duplicate targets. Invalid revision selections and
  unfilled three-cubes templates give command-line guidance.
- [Try Mathbox](https://github.com/nidrissi/mathbox/blob/v5.0.0/evals/try-mathbox.md)
  replays the new helpers offline
  and compares the committed checkout with 4.7.0 on matching projects
  built from its bundled cases.
  It can verify separate Codex installations, record one answer at a time
  and shuffle copies for human review.
- The [Codex and Claude Code trial](https://github.com/nidrissi/mathbox/blob/v5.0.0/evals/results/roadmap-v5/README.md#two-proof-edits-on-codex-and-claude-code)
  records how both builds handled two proof edits and why the worked example
  in 5.0.0 limits the comparison ([#44](https://github.com/nidrissi/mathbox/pull/44)).
- In Codex, all eleven skills can now recover the author's exact model ID
  from the active turn in the local session log. The bundled
  `scripts/codex_model.py` helper prints only that ID. A model switch in
  the same thread takes effect on new work. Missing or conflicting records
  and placeholders such as `Unknown.` leave the usual fallbacks in place
  ([#45](https://github.com/nidrissi/mathbox/pull/45)).

### Changed

- All eleven skills preserve partial model attribution in Markdown bylines
  and authored JSON `model_id`, including hand-filled computation manifests.
  A session designation or a family named in the host persona gives
  `GPT-6 (exact ID unavailable)`, and a host alone gives
  `Codex (model unspecified)`. Without reliable attribution the byline reads
  `unknown` and JSON uses `null`. The manifest validator rejects any other
  label, surrounding whitespace and control characters
  ([#45](https://github.com/nidrissi/mathbox/pull/45)).
- Native referee passes keep qualified family and host labels in coverage
  notes. The assembler reserves `actual_model` for exact IDs or `null`. When
  a native referee pass reports a qualified label in that field, keep the
  pass and correct its coverage with `--coverage`. Math Scout continues to
  use provider response metadata. Verification rejects completed receipts
  with non-string or nonprintable model values even when `actual_model` is null
  ([#45](https://github.com/nidrissi/mathbox/pull/45)).
- `proof-audit` now pairs a disputed inference with its source passage and
  governing assumptions. It traces quantity changes, reconstructs proposed
  cuts and separates formal statement fidelity, proof route and trust.
  Clean local checks can stay in one paragraph.
- `referee` and Math Scout connect serious objections to the exact wording
  the reviewer checked and distinguish impact from repair effort.
  `proofread-math` and `manuscript-integrate` check effective macro
  definitions, references and bindings after authorized edits.
- Research programs test whether proposed subgoals imply the original goal,
  compare predictions and prepare separate assignments with explicit inputs.
  Attempts can derive weaker sufficient conditions and separating examples.
  Retrospectives compare shared obstacles, changed evidence and route costs.
  `research-init` can link a local method with a worked example, near miss
  and existing check without copying the skill.
- `literature-check` can search for the missing implication, compare the
  closest mismatch, revisit earlier rejected applications and trace proof
  methods or source changes. Offline queries and manually supplied leads
  keep confidential work local.

## [4.7.0] — 2026-12-13 — Research handoffs and revision review

See the [upgrade guide](https://github.com/nidrissi/mathbox/blob/v4.7.0/docs/upgrade.md) for the compatibility and migration
steps in [#43](https://github.com/nidrissi/mathbox/pull/43).

### Added

- `proof-audit` now reviews a bounded revision, proposed deletion or referee
  reply. It checks untouched uses, distinguishes inherited gaps from introduced
  defects and preserves the worktree on a question. Proofreading and authorized
  integration keep their separate editing boundaries.
- `research-state handoff --goal CLAIM --check` returns the requested goal,
  exact evidence and review pairs, reconciled progress, pending returns and
  scoped and global issue counts in one read. Use `--compact` for the short
  JSON view. `pin-impact` accepts several paths and keeps single-file output.
- Local writes accept a saved JSON preview through `--expect-preview`. A
  read-only comparison precedes optional migration to `recorded-evidence-v2`.
  This projection records proof-specific inputs, coverage arguments and
  explicit run outputs. It preserves prior event bytes and rejects old writers.
- The native referee and Math Scout share a version 2 review assembler,
  receipts, source quotation checks and report verification. The offline
  reader distinguishes valid records, incomplete coverage and reusable
  observations. Use `--require-complete` to check a finished review.

### Changed

- Research programs, individual attempts and retrospectives lead with the
  same short checkpoint. A narrower result and its review remain separate
  from the original objective.
- New ledger writes reject fields for another evidence kind, cross-kind
  replacements, ineligible route starts and unsupported manifest links.
  V2 proof and run records require explicit evidence lists. Deferred packets
  follow the selected projection. Install the entire skill directory with
  the new handoff module.
- Historical reviews remain readable as leads and require fresh checks before
  automatic reuse. New returns distinguish unchecked scopes from conditional
  dependencies. The [Scout changelog](https://github.com/nidrissi/mathbox/blob/v4.7.0/math-scout/CHANGELOG.md#unreleased) covers
  local planning, the new meaning of `--dry-run` and revised report paths.

### Fixed

- Scout updates the publication pointer when returning a verified cached
  report and preserves revision directories that lost their metadata.
  [#43](https://github.com/nidrissi/mathbox/pull/43)
- A computation review can no longer look like an independent pass on a
  different proof in the brief view. Revisions retain outstanding program
  work and flag outdated route targets. Large journals avoid repeated graph
  scans on first registration. Interrupted deferred writes keep artifacts
  for a published prefix and protect active pinned paths.
- Full handoffs now direct readers to the registered statement archive even
  when the original path has been released and reused.
  [#43](https://github.com/nidrissi/mathbox/pull/43)
- Manuscript preparation includes otherwise omitted front and lead-in
  listings and keeps quoted end markers from cutting off later sections.
  Reuse checks preserve the actual source locations and original coverage.
- Referee and Scout check every explicit source citation in a finding or
  concern. Unavailable files stay flagged for manual review even when the
  first citation matches. [#43](https://github.com/nidrissi/mathbox/pull/43)
- Literature caching checks Git's treatment of actual files and staging
  paths, including negations and tracked metadata. Cache reporting separates
  machine-local exclusions from repository rules. Caching and project
  inspection handle paths beginning with a colon literally.
- Experiment runs preserve declared results when publishing manifests and
  revalidate the published record. Publication requires hard link support
  and refuses to replace a concurrently created file. Manifest linkage and
  validation reject symlinks, overlapping paths and multiple names for one
  file. A hard-linked input or log cannot count as a produced result. The
  ledger also rejects incomplete runs and noninteger exit statuses.
  [#43](https://github.com/nidrissi/mathbox/pull/43)
- The package checks now reject malformed evaluation inputs and exercise
  cross-skill evidence exchange. Synthetic cases cover all eleven skills,
  multi-turn decisions and routing under explicit invocation policies.

## [4.6.0] — 2026-12-01 — Shared referee reviews with Math Scout

### Changed

- The independently installable referee skill and Math Scout CLI now share manuscript snapshots, review prompts and validated findings, dispositions and reports. Math Scout is available in the monorepo with independent Python releases. The shared reader accepts findings with no applicable quotation, whole-paper preamble findings with `unit_id: null`, and historical checks with location and analysis. Reused passes keep their recorded scope and exposure. Coordinators can document differences in actual model settings. Whole-paper reuse requires matching manuscript, source inventory and contract hashes. Lane reviewers still leave specialist checks to the coordinator, and lane examples apply only where a manuscript has the relevant structure. [#24](https://github.com/nidrissi/mathbox/pull/24)
- Both release workflows require both products’ CI matrices to pass on the
  tagged commit. Release tags are protected against updates and deletion,
  and pull requests must pass checks against the current base before merging.
  [#34](https://github.com/nidrissi/mathbox/pull/34)
- CI validates the plugin with Claude and Antigravity, checks whitespace in
  the submitted changes, and starts the installed Scout command in a clean
  environment with only its runtime dependencies. [#34](https://github.com/nidrissi/mathbox/pull/34)
- The repository README introduces Math Scout alongside the Mathbox plugin and
  includes a CLI quick start and a link to PyPI.
- Both products’ CI checks are required on pull requests to `main`. Mathbox
  tags publish the matching changelog section as GitHub’s Latest release.
  Scout tags publish the tested Python distributions and a separate GitHub
  release. [#24](https://github.com/nidrissi/mathbox/pull/24)

## [4.5.0] — 2026-11-24 — Antigravity plugin support

### Added

- Native Google Antigravity plugin support via `.antigravity-plugin/plugin.json`,
  exposing the eleven canonical skills under `skills/` with the existing SVG
  logo and starter prompts, validated by `scripts/check.py` and documented in
  `README.md`.

### Fixed

- Mathbox workflows resolve specialist skills using the names exposed by the
  current host, including bare skill names in Antigravity.
- The Antigravity manifest follows the published schema. Package checks catch
  non-object manifests and malformed extra skill directory declarations.

## [4.4.0] — 2026-11-20 — Evidence and workflow safeguards

### Added

- The Claude plugin now declares an icon: a 512×512 PNG rendering of the
  existing Mathbox SVG icon used by Codex.

### Fixed

- Computation and proof audits distinguish execution, implementation checks,
  verified witnesses, and the status of the exact claim or argument reviewed.
  Computation audits also check whether manifest pins cover the inputs used.
  A missing reproduction command leaves static review available, and
  design-only reports leave execution observations unset. Proof audits treat a
  dependency supported only by a recorded label or stale evidence as an
  unchecked assumption.
- Literature checks distinguish unverified source attributions from checked
  conditional deductions, bound priority and novelty claims, and support
  cache-only requests. Manuscript integration keeps blocked items scoped to
  their dependents and preserves durable proof revisions that still apply.
- Mathematical proofreading applies its edit safeguards to meaning-changing
  prose, punctuation and grouping. Findings-only requests cover both pasted
  text and recently edited files. References and macros are reported as
  unverified when the defining material is unavailable.
- Referee reviews clarify blind-pass isolation, evidence from rendered figures,
  and ownership of delegated final reports. Coverage entries in
  `findings.json` gain `blind` and `notes` fields, which record whether a pass
  saw prior findings and name any it saw.
- Bounded attempts record proved reductions, tested scope, and stopping points.
  Research programs close on verified refutations of the target and identify
  the actual inputs used across checkpoints. When a deferred packet is
  unavailable, findings and pending filing steps are returned in chat.
  Retrospectives recognize audited exhaustive finite checks and verified
  counterexamples, report proposed reconciliation in read-only mode, and
  support projects without a readable ledger. Filing an external issue requires
  explicit authorization.
- Repository setup respects subproject boundaries and verifies newly created
  files, designated cache paths, and authorized vendored skills. The inspector
  accepts repeatable `--cache-dir` exclusions for content scans and Git status.
  It recognizes declared cache paths written with spaces, in angle brackets or
  percent-encoded. It reports a declared cache that resolves to the scan root
  instead of applying it. It verifies directory-level ignore coverage even when
  the cache already has tracked files, and counts a rule as tracked only when
  the applicable ignore files match the index. Coverage stays unverified inside
  a nested repository or when Git cannot answer. The inspector skips symlinked
  instruction and ledger-config reads, reports skipped ledger metadata as
  unverified, and lists each declared project map it does not open with the
  reason. Declared project map paths may contain `..` when they stay within the
  scan root, avoid symlinks, and resolve outside excluded directories. Maps
  reached through outward symlinks retain their declaration and skip reason.
  Git status now excludes the whole submodule containing a cache. Overlapping
  exclusions keep cache-local ignore files outside Git reads, and tracked
  cache filenames containing non-UTF-8 bytes count toward the inventory.
- Ledger workflows distinguish stale revisions from unsupported dependencies,
  preserve statement pins during revisions, and recover interrupted appends
  without rebinding evidence to changed contracts. Unchecked witnesses stay
  outside counterexample events.

[Pull request #23](https://github.com/nidrissi/mathbox/pull/23)

## [4.3.0] — 2026-10-30 — Research artifact model attribution

### Added

- Newly authored immutable research records, proofs, source checks, audit and
  referee reports, closeouts and authored JSON record the author's exact model
  ID from execution metadata the host exposes, or `unknown` in Markdown / `null`
  in JSON when unavailable. Requested models and nicknames are not execution
  evidence. Live files (status dashboards, registries, charters, history and
  route indexes) carry no ID. Delegated and reused work keeps its own
  attribution, new syntheses identify their authors, and agents that only
  extract historical text record themselves as `Extracted by`. Every skill ships
  the same rule in `references/attribution.md`, and the package check keeps
  the copies identical. Routing, historical artifacts, imported source
  material, deterministic helper output and ledger event schemas are unchanged.
  ([#21](https://github.com/nidrissi/mathbox/pull/21))
- Referee pass files record the child's own exposed model ID, and coverage
  keeps launch-confirmed identity separate from pass-reported identity, with
  conflicts disclosed. Children now receive their resolved model assignment.
  ([#21](https://github.com/nidrissi/mathbox/pull/21))
- Hand-filled computation manifests must replace the scaffold's empty
  `model_id` with an exact ID or `null` before full validation succeeds.
  ([#21](https://github.com/nidrissi/mathbox/pull/21))
- Behavioral eval cases can declare `host_metadata.model_id`, the identity the
  test host should expose to the solver outside the prompt.
  ([#21](https://github.com/nidrissi/mathbox/pull/21))

## [4.2.0] — 2026-10-29 — Subsection referee coverage

### Added

- `referee`: `--split-level subsection` makes manuscript preparation cut units
  at subsections as well as sections, so long sections get finer coverage IDs,
  smaller reviewer files and reuse candidates that survive edits elsewhere in
  the same section. A section's text before its first subsection becomes a
  lead-in unit, marked unreviewable when it holds only the heading and labels.
  Sections without subsections keep their section-level identity. Manifests
  record `split_level`, and comparisons report `split_level_changed`. The
  default remains section-level units. Updating the preparation script changes
  the referee contract hash, so comparisons against earlier snapshots list it
  under `contract_files_changed`.

### Fixed

- The Claude marketplace now lists the plugin with the root source `./`
  instead of `.`, so adding the marketplace from claude.ai's Customize >
  Plugins page offers the plugin for installation. Claude Code accepted both
  spellings.

## [4.1.0] — 2026-10-28 — Hash-verified artifact relocation

### Added

- Research-state helper 1.1 records append-only, hash-verified artifact relocations
  for exact historical statement, evidence, computation manifest/input/output,
  review and completed-run pins. Explicit per-pin replacements preserve history;
  changed originals and broken destinations remain freshness failures. A replacing
  declaration can return a pin to its original path, and `release_original` lets a
  deliberately reused original path hold new content while the archive still gates
  freshness. Destinations that alias their original through case, Unicode form or
  a hard link are rejected. Native projections report relocation provenance and
  reference counts; inactive references keep provenance without being rehashed,
  and `pin-impact` covers both original and effective locations without adding
  theorem dependencies. ([#20](https://github.com/nidrissi/mathbox/pull/20))
- A map-driven archive migration workflow, a synthetic migration eval fixture and
  regressions cover relocation safety, inactive evidence, reviews, run reconciliation,
  batch previews and deferred packets. Deferred ingest rejects relocation writes.
  `next --full` exposes state diagnostics while the default route-array output
  remains compatible. ([#20](https://github.com/nidrissi/mathbox/pull/20))

### Changed

- Deferred ingest refuses to stage an artifact at any path an active pin depends
  on, including a missing pinned file, so a packet can neither stale nor silently
  restore existing evidence. Index appends are guarded the same way for relocated
  originals and destinations. ([#20](https://github.com/nidrissi/mathbox/pull/20))

### Fixed

- Deferred index appends protect active relocated originals and destinations
  even when their bytes are already stale, preventing packets from editing or
  silently restoring archived evidence. ([#20](https://github.com/nidrissi/mathbox/pull/20))
- New research-state pins reject case and trailing-dot spellings of `.mathbox/`,
  and paths containing NUL fail with a ledger error instead of an internal one.
  ([#20](https://github.com/nidrissi/mathbox/pull/20))

## [4.0.2] — 2026-10-02 — Codex repository marketplace

### Added

- A Codex repository marketplace exposing the complete Mathbox plugin before
  publication in the public directory, with CLI and desktop installation,
  marketplace refresh and Git-ref pinning instructions. Package checks verify
  the catalog's identity, root source and install policies. ([#19])

## [4.0.1] — 2026-10-02 — Privacy policy and support links

### Added

- A privacy policy covering plugin use, local artifacts, host and external
  services, and public GitHub support requests, including retention and user
  controls. ([#18])
- OpenAI plugin listing links to the privacy policy, GitHub issues for support,
  and the MIT License for terms of use. The README exposes the same links.
  ([#18])

## [4.0.0] — 2026-10-02 — Whole-manuscript refereeing and suite safeguards

### Fixed

- Package checks reject unsupported plain YAML description syntax and decode
  folded descriptions with their paragraph breaks and extra indentation before
  enforcing the host's character limit.
- Literature-cache ingestion accepts revision dates and numeric arXiv version
  labels. `--replace-metadata` can correct a stored arXiv version without leaving
  conflicting identifiers; unrelated identifiers remain available. Text searches
  normalize whitespace once before producing bounded snippets.
- Repository inspection distinguishes verification commands from declared paths
  and uses consistent fence handling for declarations, research-log structure
  and broken references, preserving findings after nested fence examples.
- Referee snapshot comparisons use one contract-file inventory for aggregate
  and individual revisions, preserving the existing digest format.

### Added

- `referee`: whole-manuscript assessment across correctness, adversarial cases,
  exposition, notation and claim calibration. Native passes review dependency
  units; final synthesis checks raw findings against the full source, dismisses
  false positives and merges duplicates. Prior leads retain original provenance.
  Focused obligations use available specialists, with direct fallbacks for
  standalone installations. Review artifacts live outside `.mathbox/`; no ledger,
  Math Scout runtime or provider SDK is required. ([#15])
- `referee`: standard-library LaTeX preparation with confined input lookup,
  comment/literal masking, source locators and immutable hashed snapshots.
  Reading stops when TeX stops; CR line endings, inline literals, nested `alltt`
  state and repeated-input limits are supported. Symlinked entry points retain
  their input lookup directory while canonical paths enforce confinement;
  out-of-bound first candidates fail rather than falling back. Comparison
  identifies unchanged text candidates across renamed main files without
  certifying freshness. ([#15])
- `referee`: role-specific user/project model and reasoning assignments through
  native controls, including final reconciliation, with disclosed alternatives
  or sequential self-review. Requested and confirmed execution settings remain
  distinct, including unknown historical identities. ([#15])
- Synthetic manuscript fixtures, preparation regressions and raw trial records;
  see [referee validation](referee-validation.md). ([#15])
- Suite boundary cases for iterator coverage, repair/integration safeguards,
  continuation persistence, delegation scope and explicit-only routing.
- Bounded suite-review evidence for catalog routing, mathematical safeguards,
  continuation persistence, actual delegated packages and an explicit live Codex
  program; [validation scope](../evals/results/suite-review-2026-10-02/README.md)
  distinguishes these checks from the unexecuted full behavioral suite.

### Changed

- Proof audits handle focused obligations and cannot close a gap with a new
  unaudited argument. Whole-paper reports use `referee`; proofreading defaults
  to review-only when corrections are not requested.
- Manuscript integration requires current durable support for the exact scope,
  with no active failed review. Explicit conditional statements retain their
  unresolved inputs; validated removals and citation corrections require support
  for the change rather than a proof of a claim no longer asserted.
- Computation audits explicitly compare claimed populations with actual iterators,
  define read-only/design/execution scope, and classify failed or stale provenance
  separately from mathematical counterexamples. New runs prefer the bounded
  runner; outside-runner records use a fillable version-2 manifest.
- Source checks separate authentication, extraction and project application,
  define implication verdicts, and record positive ledger evidence only for a
  checked implication. Retention needs authorization; full cached text stays
  outside tracked reports and deferred packets.
- Program closeouts retain every open route's untried/deferred continuation and
  resumption conditions. Delegated attempts return proposed shared-state updates
  to the coordinator, which writes them or emits one deferred packet. Attempt
  outcomes, evidence labels and route dispositions remain separate.
- Skill routing distinguishes existing audits, single attacks, sustained programs,
  whole-manuscript refereeing, setup, retrospectives and requested ledger work.
  Ledger existence alone no longer triggers research-state. README and routing
  evaluation guidance distinguish task applicability from host invocation policy.
- Conditional execution and history-migration detail moves to linked references;
  research-init and research-state entry points are smaller, referee model guidance
  loads only for prescribed settings, and children receive the shared return schema.
- Deferred persistence is called a deferred packet; its reference is now
  `references/deferred-packet.md`. The initializer's Claude asset is
  `CLAUDE.template.md`, and project templates declare route indexes and checkpoint
  revisions explicitly.
- Package checks enforce portable frontmatter and description limits, trigger
  shapes, README/catalog invocation consistency, aligned manifest descriptions
  and the current changelog release. Refereeing is included in package keywords.

### Fixed

- New ledger writes reject unknown payload fields and report allowed keys while
  existing journals replay unchanged. Documentation now names reconciliation
  `decision`, shared execution bases and generated review labels; revalidated
  evidence supersedes old records instead of retracting valid history.
- Manifest validation displays actual run status; runner help documents the
  default 60-second and 4-MiB bounds. A valid timeout record is not success.
- Literature cache matches for unversioned arXiv identifiers remain discovery
  candidates. Ingest requires identifiers, validates ISO dates and rejects version
  conflicts; text search normalizes whitespace, with misses remaining inconclusive.
- Referee passes use unique IDs, disjoint return files and explicit coverage and
  concern fields. Snapshot manifests expose portable per-file contract hashes for
  local reuse; historical manifests without them remain supported conservatively.
- Repository inspection recognizes filled charter/status/claims/verification/route
  path maps, includes declarations and cache alternatives in brief views and full
  semantic classifications in complete views, and ignores fenced history examples.
- Retrospective reconciliation preserves narratives without a durable home or with
  active pin conflicts, follows hierarchical history links, and reports omitted
  issue counts and the strongest currently supported statement.

## [3.2.0] — 2026-09-24 — Deferred handoff ingestion

### Added

- `research-state`: deferred handoff ingestion for hosts that can inspect a
  project but cannot run the helper or write files. Such a host returns one
  `mathbox-deferred-v1` packet; `ingest PACKET.json --dry-run` validates it and
  `ingest PACKET.json` applies it locally. The packet is pinned to the exact
  ledger head it was written against. It may create new text artifacts and add
  one guarded index entry, but only at locations that the optional `deferred`
  section of `.mathbox/config.json` allows. Artifacts are hashed during staging,
  and proposals go through ordinary batch validation. The local command
  generates event IDs, hashes and timestamps; the packet never supplies them.
  See the [deferred packet contract](../skills/research-state/references/deferred-packet.md).
  ([#12])
- `research-program`, `research-attempt`, `proof-audit` and `literature-check`
  emit a deferred packet when persistence is authorized but the host cannot
  execute or write. They say that the packet has not yet been applied. ([#12])
- Regression tests for ingestion and a behavioral evaluation for a web host.
  ([#12])

### Changed

- The README is reorganized around installation, the skill inventory, optional
  local tools, repository layout and development. Release history now lives in
  this changelog. ([#13])

## [3.1.0] — 2026-09-23 — Compact workflows and route continuation

### Added

- `research-state`: `record-batch` prevalidates a batch of distinct events and
  appends them in one pass. Aliases let events in the batch refer to each
  other, and `--dry-run` previews the batch. ([#9])
- `research-state`: a read-only `pin-impact PATH` query that lists the claims
  and evidence that pin a project file. ([#9])
- `research-program`: program closeout. It writes one checked synthesis of the
  decisive outcomes and a compact view of current decisions, and links the
  exact route artifacts. A new
  [closeout template](../skills/research-program/assets/program-closeout.template.md)
  supports it. A retrospective closeout separates the historical cutoff from
  the assessment made at migration time. Routes not assigned to the program
  stay linked but are left out of program verdicts. ([#9])
- `research-program`: a short program- or phase-level entry point above the
  route-level indexes for long programs. Small projects can keep a flat index.
  ([#9])
- `research-init`: a reviewed
  [migration workflow for existing repositories](../skills/research-init/references/existing-repo-migration.md)
  that respects ledger pins. It adds a bounded planning pass, a content
  crosswalk, preservation of history, and validation before and after the
  migration. It never rewrites ledger events, and it never turns historical
  prose into proof. ([#9])
- Reopening guidance: a premature route closure, or a legacy closure for
  resource reasons only, can be corrected by an append-only reopening that
  states whether any mathematical premise changed. ([#11])
- The evaluation fixture `evals/fixtures/inconclusive-continuation.md` and
  behavioral and routing cases for unfinished work, budget limits, reopening,
  and valid obstructions. ([#11])

### Changed

- `research-state` and the repository inspector print a brief report by
  default: counts, actionable IDs, and how many items were omitted. Use
  `--full` for the complete Markdown report, or `--json` (ledger) or
  `--format json` (inspector) for JSON. ([#9])
- The `research-init` templates keep mutable progress out of `AGENTS.md`, and
  the skills now favor current summaries, looking up only the history they
  need, and checkpointing only material route changes. ([#9])
- `research-attempt` writes route outcomes only to the designated route index.
  ([#9])
- `research-program`, `research-attempt` and `research-state` separate the
  outcome of an attempt from the disposition of its route. An inconclusive
  attempt no longer closes a route while a proposed continuation is still
  untried. Before closing an unresolved route, agents account for known
  continuations and for the scope of any obstruction. Deferred work keeps a
  concrete next action and a condition for resuming it. The ledger event
  schema is unchanged. ([#11])
- `research-init` treats a `CLAUDE.md` bridge as optional, because Claude Code
  v2.1.277 and later loads `AGENTS.md` directly. It still checks that an
  existing `CLAUDE.md` imports `@AGENTS.md`. ([#10])

### Removed

- The repository-root `CLAUDE.md` shim. Claude Code now reads `AGENTS.md`
  directly. ([#10])

## [3.0.1] — 2026-09-16 — Review- and obligation-aware handoffs

### Added

- `research-state`: `check --summary` for compact integrity checks. ([#8])
- Routes accept optional `resolves` metadata. It lets route discovery find a
  route aimed at a registered sub-obligation, including a route owned by a
  parent claim, and it scopes runs to that obligation. ([#8])
- Handoffs expose active review events and review conflicts in both JSON and
  Markdown, instead of reducing them to a single summary flag. ([#8])
- A separate `state.route_context` closure lists prerequisites that only a
  route uses. The theorem dependency graph stays unchanged. ([#8])

### Fixed

- Conditional and failed reviews now apply the same way to every kind of
  evidence. Previously, a conditional review could leave bounded computation
  evidence labeled `computation-recorded`. ([#8])

## [3.0.0] — 2026-09-08 — Research programs and versioned evidence

A redesign around sustained research programs and versioned evidence. See the
[design rationale](design-v3.md) and the [validation report](validation-v3.md).
([#7])

### Added

- The skill `research-program` pursues a substantial goal across distinct
  proof, counterexample, source and computation routes. It starts each route
  from an explicit checkpoint, keeps partial results, reconciles parallel or
  delayed returns from a common base, and continues after failed attempts.
- The skill `research-state` keeps an optional, append-only, versioned ledger
  in the research project's `.mathbox/` directory. It records exact claim
  revisions, optional bindings to statement files, transitive dependencies,
  hashed evidence, review provenance kept separate from the evidence, and the
  lifecycle of programs and runs. From these it generates dependency-impact,
  stale-evidence and handoff views. Generated labels such as `proof-recorded`
  and `source-recorded` describe recorded evidence, not certified proofs. See
  the [ledger command contract](../skills/research-state/references/ledger.md).
- `computation-audit`: a bounded
  [experiment runner](../skills/computation-audit/references/runner.md). It
  records the actual argv, hashes of the inputs and the scientific results,
  bounded logs and the finite scope, and it can apply POSIX memory, CPU-time
  and CPU-affinity limits. It emits version 2 computation manifests.
- `research-attempt`: structural moves, each with an exact mathematical
  obligation. They cover coefficient changes, naturality, homotopy versus
  homology, spectral-sequence obstructions, gluing, mechanisms uniform in a
  parameter, and counterexample design.
- `research-init`: the repository inspector detects research roles under other
  file names, ambiguous live files, computation manifests, path and cache
  conventions, and migration material that needs review or quarantine. It
  does not follow symlinked files.
- `scripts/check.py`, a standard-library regression gate for package
  contracts, the inventory of synthetic fixtures, and the behavior of the
  ledger, experiment runner, inspector and literature cache. A GitHub Actions
  workflow runs it on Python 3.10 and 3.13.
- Synthetic evaluation fixtures under `evals/fixtures/`, the
  [evaluation protocol](../evals/README.md), and recorded task-trial evidence
  under `evals/results/v3/`.

### Changed

- `proof-audit` independently reconstructs the claimed object, its domain and
  its absolute degrees. A computation done on a convenient substitute does not
  count as evidence for the original claim. A coverage claim must match the
  iterator that was actually run, not a sample or a parity check.
- `literature-check` separates finding a source from verifying it. It searches
  equivalent and historical terminology and follows citation chains to primary
  sources.
- `manuscript-integrate` propagates accepted changes through a project map of
  semantic dependents instead of relying on filename proximity.
- `validate_manifest.py` rejects an unfilled template as evidence unless
  `--template` is passed. Complete version 1 records remain valid; the report
  lists the provenance they cannot establish and does not upgrade them to
  version 2.
- The Python helpers require Python 3.10 or later.

## [2.2.0] — 2026-09-04 — Literature cache and research records

### Added

- `literature-check`: a persistent literature cache inside the project, in
  `.research-cache/literature/`, ignored by Git. It stores PDFs and extracted
  text addressed by content, looks up exact source identifiers before fetching
  a source again, and keeps arXiv versions distinct. The helper uses
  `pdftotext` when it is available. It never fetches sources or handles
  credentials, and it refuses to write any file that Git would track. See
  [source-cache.md](../skills/literature-check/references/source-cache.md).
  ([#5])
- Other research-facing skills send questions about external mathematical
  sources to `literature-check`. `research-init` records the project's policy
  on retaining cached sources. ([#5])
- Research attempts, findings, corrections and decisions are stored as
  immutable standalone records under `research/records/`. `RESEARCH_LOG.md`
  becomes a compact, append-only index of links to them, with normalized
  dated filenames. ([#6])
- A lossless migration workflow, gated on approval, for long-form legacy logs.
  ([#6])

### Changed

- The Codex short description is under 30 characters. ([#4])

## [2.1.0] — 2026-09-02 — Generalization gates and plugin namespacing

### Added

- A mandatory generalization probe after bounded cases succeed. Another finite
  case is allowed only if it distinguishes named alternatives, audits a
  different code path, or enters a new regime. ([#1])
- Behavioral regression evals for `research-attempt`, `computation-audit` and
  `research-retrospective`. ([#1])

### Changed

- A next-step field states a mathematical question and a uniform route or
  discriminator, not a command to run. Live status holds only the current
  state; past verification narratives belong in logs or manifests. ([#1])
- The `mathbox:` namespace is used consistently for plugin invocations in
  Codex and Claude Code, and plugin installs are distinguished from standalone
  fallbacks throughout the manifests, OpenAI metadata, cross-skill references
  and evals. ([#2])

## [2.0.0] — 2026-08-28 — Initial public release

First public release. It is packaged as the `mathbox` plugin for Claude Code
and Codex, with eight skills that can each be installed on their own:
`research-init`, `research-attempt`, `proof-audit`, `literature-check`,
`computation-audit`, `manuscript-integrate`, `proofread-math` and
`research-retrospective`.

### Added

- The Claude plugin manifest and the marketplace catalog. The repository root
  is also the plugin root.
- Codex packaging and presentation metadata, and the icon
  `assets/mathbox.svg`.
- One canonical copy of each skill under `skills/`, with portable `SKILL.md`
  frontmatter (`name` and `description` only) and OpenAI invocation policy in
  `agents/openai.yaml`.
- Shared contributor instructions in `AGENTS.md`, and the MIT license.

## Pre-release development (2026-04 to 2026-08)

This history predates versioned releases; the project was first called
"Research Toolbox".

- April–June 2026: early skills for math proofreading, LaTeX typesetting and
  translating notes.
- July 2026: `proofread-math` rewritten with evals, and the typesetting skill
  reworked. `research-init` was added, followed by the research suite:
  `research-attempt`, `proof-audit`, `literature-check`, `computation-audit`,
  `manuscript-integrate` and `research-retrospective`. The typesetting and
  translation skills were removed.
- August 2026: packaged as a plugin, renamed `mathbox`, and prepared for
  release as 2.0.0.

[Unreleased]: https://github.com/nidrissi/mathbox/compare/v5.0.0...HEAD
[5.0.0]: https://github.com/nidrissi/mathbox/compare/v4.7.0...v5.0.0
[4.7.0]: https://github.com/nidrissi/mathbox/compare/v4.6.0...v4.7.0
[4.6.0]: https://github.com/nidrissi/mathbox/compare/v4.5.0...v4.6.0
[4.5.0]: https://github.com/nidrissi/mathbox/compare/v4.4.0...v4.5.0
[4.4.0]: https://github.com/nidrissi/mathbox/compare/v4.3.0...v4.4.0
[4.3.0]: https://github.com/nidrissi/mathbox/compare/v4.2.0...v4.3.0
[4.2.0]: https://github.com/nidrissi/mathbox/compare/v4.1.0...v4.2.0
[4.1.0]: https://github.com/nidrissi/mathbox/compare/v4.0.2...v4.1.0
[4.0.2]: https://github.com/nidrissi/mathbox/compare/v4.0.1...v4.0.2
[4.0.1]: https://github.com/nidrissi/mathbox/compare/v4.0.0...v4.0.1
[4.0.0]: https://github.com/nidrissi/mathbox/compare/v3.2.0...v4.0.0
[3.2.0]: https://github.com/nidrissi/mathbox/compare/v3.1.0...v3.2.0
[3.1.0]: https://github.com/nidrissi/mathbox/compare/v3.0.1...v3.1.0
[3.0.1]: https://github.com/nidrissi/mathbox/compare/v3.0.0...v3.0.1
[3.0.0]: https://github.com/nidrissi/mathbox/compare/v2.2.0...v3.0.0
[2.2.0]: https://github.com/nidrissi/mathbox/compare/v2.1.0...v2.2.0
[2.1.0]: https://github.com/nidrissi/mathbox/compare/v2.0.0...v2.1.0
[2.0.0]: https://github.com/nidrissi/mathbox/releases/tag/v2.0.0
[#1]: https://github.com/nidrissi/mathbox/pull/1
[#2]: https://github.com/nidrissi/mathbox/pull/2
[#4]: https://github.com/nidrissi/mathbox/pull/4
[#5]: https://github.com/nidrissi/mathbox/pull/5
[#6]: https://github.com/nidrissi/mathbox/pull/6
[#7]: https://github.com/nidrissi/mathbox/pull/7
[#8]: https://github.com/nidrissi/mathbox/pull/8
[#9]: https://github.com/nidrissi/mathbox/pull/9
[#10]: https://github.com/nidrissi/mathbox/pull/10
[#11]: https://github.com/nidrissi/mathbox/pull/11
[#12]: https://github.com/nidrissi/mathbox/pull/12
[#13]: https://github.com/nidrissi/mathbox/pull/13
[#15]: https://github.com/nidrissi/mathbox/pull/15
[#18]: https://github.com/nidrissi/mathbox/pull/18
[#19]: https://github.com/nidrissi/mathbox/pull/19
