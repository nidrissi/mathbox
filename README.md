# Mathbox

Mathbox includes two independently installable tools for mathematical
research and manuscript review.

- **Mathbox plugin** provides eleven Agent Skills for Claude Code, Codex, and
  Antigravity. The skills cover research, verification, computation, literature
  work, manuscript refereeing and integration, and proofreading. Each skill has
  its own evidence standard and stopping condition and can be installed on its
  own. [Skill list](#skills)
- **Math Scout CLI (`math-scout`)** reviews LaTeX manuscripts through Anthropic,
  OpenAI, or both and produces a first-pass referee report. It shares manuscript
  preparation, five review lanes, receipt assembly and offline verification with the
  Mathbox `referee` skill. [Quick start](#math-scout) · [CLI guide](math-scout/README.md)

Both tools help organize the evidence. Check the underlying mathematics before
relying on a conclusion.

[Changelog](docs/CHANGELOG.md) · [Upgrade guide](docs/upgrade.md) ·
[Design review](docs/revamp.md) · [v3 design](docs/design-v3.md) ·
[v3 validation](docs/validation-v3.md) ·
[v5 roadmap](docs/roadmap-v5.md) · [Implementation and trials](docs/roadmap-v5-implementation.md) ·
[Referee validation](docs/referee-validation.md) ·
[Compare 5.0.0 with 4.7.0](evals/try-mathbox.md) · [Evaluation protocol](evals/README.md)

[Support](https://github.com/nidrissi/mathbox/issues) ·
[Privacy policy](PRIVACY.md) · [Terms of use (MIT License)](LICENSE)

## Installation

### Math Scout

In this checkout, use Python 3.11+ and start by inspecting the review plan
locally. Run these commands from the repository root with the manuscript path
relative to `math-scout/`.

```bash
cd math-scout
uv sync --locked
uv run math-scout plan path/to/paper.tex
```

Planning and `verify review/` need no credentials. `estimate paper.tex --remote`
and `review paper.tex` can send manuscript text to the listed providers.
Check the [privacy details](math-scout/README.md#privacy) and
[credential setup](math-scout/README.md#credentials) first.

**Upgrading from Scout 0.7.0** · That release sends text for token counting
on `--dry-run`. This checkout maps `--dry-run` to offline planning. Use
`math-scout --help` to check the commands available in your installation.
[Math Scout on PyPI](https://pypi.org/project/math-scout/) ·
[Usage and options](math-scout/README.md#usage)

### Claude Code

Add this repository as a marketplace and install the plugin:

```text
/plugin marketplace add nidrissi/mathbox
/plugin install mathbox@mathbox
```

Start a new session, run `/skills`, and try:

```text
/mathbox:proof-audit Audit the proof of Lemma 3.2 and isolate the first unproved implication.
```

The repository root is also the plugin root, so you can test a checkout
without installing it:

```bash
git clone https://github.com/nidrissi/mathbox.git
claude --plugin-dir ./mathbox
```

### Codex

Add this repository as a marketplace and install the plugin with a current
Codex CLI:

```bash
codex plugin marketplace add nidrissi/mathbox
codex plugin add mathbox@mathbox
```

This works before Mathbox is published in the public plugin directory. The
catalog at [`.agents/plugins/marketplace.json`](.agents/plugins/marketplace.json)
points to the repository root, which contains the Codex manifest and all eleven
skills. No separate plugin copy is needed.

For a local checkout, run `codex plugin marketplace add ./mathbox` from its
parent directory instead. To install through the ChatGPT desktop app, restart
the app after adding the marketplace, open the Plugins Directory, select
**Mathbox** as the source, and install **Mathbox**.

Start a new session and try:

```text
$mathbox:proof-audit Audit the proof of Lemma 3.2 and isolate the first unproved implication.
```

When installing standalone skills, the built-in skill
installer can install the skills directly:

```text
$skill-installer Install every skill under skills/ from https://github.com/nidrissi/mathbox.
```

This installs standalone skills rather than the plugin, so you invoke them by
bare names such as `$proof-audit`.

### Antigravity

Install the plugin directly from GitHub with the Antigravity CLI (`agy`):

```bash
agy plugin install https://github.com/nidrissi/mathbox
```

The repository root is also the Antigravity plugin root via
[`.antigravity-plugin/plugin.json`](.antigravity-plugin/plugin.json), which
exposes all eleven skills under `skills/` without duplicating them. To install
from a local checkout:

```bash
git clone https://github.com/nidrissi/mathbox.git
agy plugin install ./mathbox
```

To verify the plugin layout locally, run `agy plugin validate ./mathbox`.

Invoke a skill with its slash command.

```text
/proof-audit Audit the proof of Lemma 3.2 and isolate the first unproved implication.
```

### Standalone skills

You need Git and a host that supports Agent Skills. Python 3.10+ is needed
only for the optional helper scripts. Clone the repository somewhere stable:

```bash
git clone https://github.com/nidrissi/mathbox.git "$HOME/.local/share/mathbox"
skills_dir="$HOME/.local/share/mathbox/skills"
```

Then link one skill, or all of them, into each host you use:

```bash
mkdir -p "$HOME/.agents/skills" "$HOME/.claude/skills" "$HOME/.gemini/config/skills"

# One skill
ln -s "$skills_dir/proof-audit" "$HOME/.agents/skills/proof-audit"         # Codex
ln -s "$skills_dir/proof-audit" "$HOME/.claude/skills/proof-audit"         # Claude Code
ln -s "$skills_dir/proof-audit" "$HOME/.gemini/config/skills/proof-audit"  # Antigravity

# All skills, all three hosts
for skill_file in "$skills_dir"/*/SKILL.md; do
  skill_dir=${skill_file%/SKILL.md}
  skill_name=${skill_dir##*/}
  ln -s "$skill_dir" "$HOME/.agents/skills/$skill_name"
  ln -s "$skill_dir" "$HOME/.claude/skills/$skill_name"
  ln -s "$skill_dir" "$HOME/.gemini/config/skills/$skill_name"
done
```

These commands never overwrite an existing skill with the same name. On
native Windows, use WSL or copy the directories instead of linking them.

### Updating and pinning

Update the plugin through the host's plugin manager. To refresh the Codex Git
marketplace, run `codex plugin marketplace upgrade mathbox`, then install the
updated entry with `codex plugin add mathbox@mathbox`. You can inspect the
marketplace with `codex plugin marketplace list`. To pin its Git source, use
`codex plugin marketplace add nidrissi/mathbox --ref <ref>` with a branch,
release tag, or commit containing the Codex catalog; older releases without
`.agents/plugins/marketplace.json` do not expose this catalog.

To update a standalone checkout, run
`git -C "$HOME/.local/share/mathbox" pull --ff-only`. For a
reproducible setup, check out a [release tag](docs/CHANGELOG.md) before
linking.

The skills use the mathematical software your project already has. Installing
Mathbox does not install SageMath, LaTeX, or other project dependencies.

## Skills

| Skill | Use it to… | Invocation |
|---|---|---|
| [`research-program`](skills/research-program/) | pursue a substantial goal across distinct routes, continue after failed attempts, or close out a program or phase | automatic |
| [`research-attempt`](skills/research-attempt/) | pursue one bounded proof, counterexample, reduction, source, or computation route | explicit |
| [`research-state`](skills/research-state/) | track exact proof inputs, compare alternative arguments, prepare ledger handoffs and reconstruct saved checkpoint timelines on request | automatic |
| [`research-init`](skills/research-init/) | set up or migrate a research repository's agent architecture | explicit |
| [`research-retrospective`](skills/research-retrospective/) | review a project read-only and choose the next bounded routes | explicit |
| [`referee`](skills/referee/) | assess an entire manuscript across five review dimensions and reconcile a calibrated referee report | automatic |
| [`proof-audit`](skills/proof-audit/) | check a proof, trace a proposed cut or compare a revision and referee reply with the live text | automatic |
| [`literature-check`](skills/literature-check/) | find a theorem for a specific step, verify what a source proves, check a bounded novelty claim, or cache a source locally | automatic |
| [`computation-audit`](skills/computation-audit/) | design, run, or audit a computation that supports a claim | automatic |
| [`manuscript-integrate`](skills/manuscript-integrate/) | transfer an already validated result into the authoritative LaTeX manuscript | explicit |
| [`proofread-math`](skills/proofread-math/) | fix grammar, typography, LaTeX, references, or local typos whose correction is forced | automatic |

A host may select an **automatic** skill for a matching task. Codex enforces
**explicit** skills through `allow_implicit_invocation: false` in
`agents/openai.yaml`; request `$mathbox:<skill>` (or its standalone name) to
load one. Claude Code and Antigravity use the description/body's explicit-request
boundary.
A plain task matching an explicit-only skill may therefore have no directly
loaded skill in Codex. Other workflows can use their documented direct fallback
when host invocation rules do not permit loading a specialist.

Use `/mathbox:<skill>` in Claude Code, `$mathbox:<skill>` in Codex, or `/<skill>`
in Antigravity. Standalone skills use bare names with the host's invocation
prefix. Invocation policy does not override host tool or delegation
authorization. See the [routing evaluation protocol](evals/README.md#routing-protocol).

### Safeguards

- [Revision review](skills/proof-audit/references/revision.md) checks deleted steps, unchanged uses and reply accuracy. Asking whether to edit leaves the manuscript untouched.
- [Research handoffs](skills/research-state/references/handoff.md) distinguish individual proof reviews, computation bounds and pending parallel work.
- [Computation](skills/computation-audit/SKILL.md) supports only its audited assertion and range.
- [Proof audits](skills/proof-audit/SKILL.md) inspect raw evidence and preserve unresolved gaps.
- [Proofreading](skills/proofread-math/SKILL.md) changes only conservative local errors.
- [Refereeing](skills/referee/SKILL.md) reconciles whole-paper findings; reviewer agreement is not proof.
- [Integration](skills/manuscript-integrate/SKILL.md) requires current support for established claims.
- [Literature checks](skills/literature-check/SKILL.md) verify exact implications and bound novelty reports.

### Model attribution

New immutable records, proofs, source checks, audit and referee reports,
closeouts and saved handoffs use the best evidence available to their
author. Read the following examples in priority order.

| Evidence for this run | Markdown byline | JSON `model_id` |
| --- | --- | --- |
| Exact execution model ID | `**Model ID:** example-v1` | `"example-v1"` |
| Session designation or family named by the host | `**Model ID:** GPT-6 (exact ID unavailable)` | `"GPT-6 (exact ID unavailable)"` |
| Host alone | `**Model ID:** Codex (model unspecified)` | `"Codex (model unspecified)"` |
| No reliable attribution | `**Model ID:** unknown` | `null` |

Use the exact ID from execution metadata when available, followed by
the host's session designation and then the family in its own persona. For
example, “You are Codex, an agent based on GPT-6” gives the qualified
GPT-6 value above. Requests, defaults, nicknames and user-supplied
personas supply no execution evidence. Open authored JSON can also
record `model_family` and `model_host` separately.

In native Codex, if the exact ID is missing and local access is allowed,
each skill can check the current turn with its bundled
[Python helper](skills/proof-audit/scripts/codex_model.py). It uses
`CODEX_THREAD_ID` to open only the matching local session log, checks
the active turn's usage against its context and prints only the model ID.
Switching models mid-thread changes the credit for new work. Missing or
conflicting evidence leaves the fallback order above intact.

Referee JSON reserves `model_assignment.actual_model` for exact IDs.
Native passes can retain partial evidence in coverage notes. Math Scout
uses provider response metadata.

Delegated and reused work keeps its own attribution. A synthesis credits
its author. Leave historical and imported material, live files, deterministic
helper outputs and ledger events unchanged. Each skill bundles the same
[attribution rules](skills/proof-audit/references/attribution.md).

### Checkpoint timelines

When project permissions allow, the skill filing a substantive entry also
saves one small [JSON file](skills/research-state/references/timeline.md)
in `.mathbox-timeline/` at the project root. For example, an attempt and
its proof might record the result of a calculation. The separate timeline
can show who suggested it, which objection changed the method, and when
the researcher asked to try the revised argument.

The files link actual inputs, outputs and ledger IDs. They distinguish
observed UTC times from filing time, group related checkpoints under a
local conversation alias and separate worker reports from later decisions.
Ordinary research, status checks, handoffs and reviews skip them. They
carry no proof status. Keep manuscripts, review leads and evidence
outside the archive. Existing projects need no ledger or migration.

**Git tracking follows your project's policy.** Saving a checkpoint
neither commits the timeline file nor adds a rule to `.gitignore`.
Unless an existing rule ignores the file, `git status` can show it and
`git add .` from the project root will stage it. Mathbox's repository
inspector and computation runner skip timeline files in their own Git
checks, even if Git already tracks them.

To reconstruct a timeline, ask `research-state` or run the
[local reader](skills/research-state/references/timeline-tool.md) from
this checkout on a host with Python 3.10+ and directory-relative no-follow
operations. Use a project-relative path, event ID or target as the filter.

```bash
python3 skills/research-state/scripts/timeline.py --root PROJECT show --ref proofs/parity.md
python3 skills/research-state/scripts/timeline.py --root PROJECT show --steps
python3 skills/research-state/scripts/timeline.py --root PROJECT show --json
```

These are summaries of saved work. Read-only conversations, scratch work
and direct ledger commands create no timeline by themselves. There is no
transcript collection, token accounting or automatic backfill. To carry
the history across machines, keep these files with the project when
permitted. Review dates and paraphrases for sensitive details before sharing.
To opt out, tell the agent or put “Do not save checkpoint timelines” in
the project instructions.

### Example prompts

Each line below is a separate Codex prompt. Use `/mathbox:` in Claude Code
and `/` in Antigravity as the prefix before the skill name.

```text
$mathbox:research-program Pursue this conjecture through distinct proof and counterexample routes. Preserve the original goal and continue after failed attempts.
$mathbox:research-state Check which claims depend on Lemma K, which evidence is stale, and what to attack next.
$mathbox:proof-audit Does the edited lemma justify the unchanged examples and the new reply? Review only.
$mathbox:research-init Plan a migration of this repository's AGENTS.md and live status; preserve history and inspect ledger pins before editing.
$mathbox:referee Referee this entire manuscript and reconcile mathematical, notation, claim and exposition findings against the full source.
```

For a disputed step, start with the actual inference. These three requests
work separately, even in a project with no ledger.

```text
$mathbox:proof-audit We deleted the standing square. Which arguments about ranks, kernels and dimensions still work? Quote each decisive passage. No edits.
$mathbox:research-attempt Keep the given source isomorphism. Find a weaker sufficient condition for transporting kernels, prove it, and give an example where the original square fails.
$mathbox:literature-check Find a source for extending an isomorphism between the images to the target spaces. Compare the closest mismatch. Use the supplied sources only.
```

## Optional local tools

These tools are Python helpers bundled with the skills and use only the
standard library. Projects that keep plain Markdown status files work without
them.

- [Research ledger](skills/research-state/references/ledger.md): append-only claim/evidence tracking, brief views, [verified archive relocations](skills/research-state/references/migration.md#register-archived-originals) and [deferred packets](skills/research-state/references/deferred-packet.md).
- [Checkpoint timeline](skills/research-state/references/timeline-tool.md) records and filters decisions across conversations with or without a ledger.
- [Experiment runner](skills/computation-audit/references/runner.md): bounded execution and v2 provenance records, including observed status.
- [Literature cache](skills/literature-check/references/source-cache.md): authorized, ignored local PDFs/text with metadata and hash checks.
- [Repository inspector](skills/research-init/SKILL.md): read-only inventory before setup or migration.
- [Manuscript preparation](skills/referee/references/preparation.md): immutable lexical snapshots and conservative reuse candidates.
- [Review assembly](skills/referee/references/assembly.md) binds each observation to its scope, checks quotations and produces a verifiable coverage inventory.
- [Proof uses](skills/referee/references/proof-uses.md) shows candidate passages and earlier versions in JSON or an offline page. Read the actual argument before accepting a link.
- The [witness checker](skills/computation-audit/references/witnesses.md) verifies a homology class or both rank bounds on small matrices.
- The [Koszul sign checker](skills/computation-audit/references/finite-checks.md) compares crossing traces and integer shifts.

To try the goal view from this checkout, create an isolated synthetic project
and inspect the proof, its finite computation and the pending run.

```bash
project=$(python3 evals/prepare_project.py evals/fixtures/goal-handoff.json)
python3 skills/research-state/scripts/research_state.py --root "$project" handoff --goal Z --check
```

Exit 1 is expected for this example. An unrelated record has gone stale.
The requested proof still has its original bytes. Only the finite table has
an independent review. Add `--compact` for JSON or use
`--json handoff --goal Z` to see the full projection.

To compare [alternative proofs](skills/research-state/references/alternatives.md),
try withdrawing one premise from a different synthetic project.

```bash
project=$(python3 evals/prepare_project.py evals/fixtures/alternatives.json)
python3 skills/research-state/scripts/research_state.py --root "$project" alternatives --goal T --withdraw K
```

The first proof loses its input `E000010`. The second still needs B and H.
The withdrawal is hypothetical and leaves the ledger unchanged.

## Repository layout

```text
mathbox/
├── .agents/plugins/marketplace.json  # Codex marketplace (repository-root plugin)
├── .antigravity-plugin/  # Antigravity plugin manifest
├── .claude-plugin/       # Claude plugin manifest (explicit skill list) and marketplace
├── .codex-plugin/        # Codex package and presentation metadata
├── .github/workflows/    # CI and tag-based releases for both products
├── assets/mathbox.{svg,png}  # plugin icon (SVG for Codex/Antigravity, PNG for Claude)
├── docs/                 # changelog, design notes and validation reports
├── evals/                # evaluation protocol, synthetic fixtures and recorded trials
├── math-scout/           # Python CLI, provider adapters and offline tests
├── scripts/check.py      # Mathbox package and regression gate
├── skills/<skill-name>/
│   ├── SKILL.md          # canonical workflow contract
│   ├── agents/openai.yaml  # OpenAI presentation and invocation policy
│   ├── evals/            # behavioral and routing probes
│   ├── references/       # supporting material
│   ├── assets/           # optional templates or data
│   └── scripts/          # optional deterministic helpers
├── AGENTS.md             # contributor instructions
└── LICENSE
```

The repository keeps exactly one copy of each skill. The Codex manifest points
to `skills/`, the Claude manifest lists each skill directory, and Antigravity
discovers the skills under `skills/`. Relative links keep working whether a
skill is copied, linked, loaded as a plugin, or converted by OpenAI. Claude
Code and Codex add the `mathbox:` namespace when loading the plugin.
`SKILL.md` frontmatter uses only the portable `name` and `description` fields.

## Development

```bash
python3 scripts/check.py            # static package checks and regression suites
python3 scripts/check.py --static   # static checks only
```

The check verifies software contracts, not mathematical behavior. For
behavioral and routing evaluation, follow the
[evaluation protocol](evals/README.md).

When a skill's contract changes, update its instructions, supporting files,
behavioral evals and routing evals together. When a skill is added, renamed or
removed, update this README in the same change. Record user-visible changes
under **Unreleased** in the [changelog](docs/CHANGELOG.md). The full
contributor and validation rules are in [`AGENTS.md`](AGENTS.md).

Both CI suites run on every pull request and every push to `main`, including
changes to the referee resources that Scout bundles in its wheel. A pull request
must pass against the current base before merging. CI checks the changed lines
for whitespace errors and validates the plugin with Claude and Antigravity.

To release Mathbox, update the plugin manifests and Claude marketplace version
in a PR. Move the Unreleased notes to a dated, themed section and update the
changelog comparison links. After the required checks pass and the PR merges,
push `vX.Y.Z` at the merged commit. Both products’ full CI matrices run again
on the tagged commit before publication. GitHub protects both products’ release
tags against updates and deletion. The Mathbox workflow publishes the changelog
section as GitHub’s Latest release. To preview the title and
notes locally, run `python3 scripts/release_notes.py mathbox vX.Y.Z /tmp/notes.md`
with the prepared version. Scout releases use `math-scout-vX.Y.Z` tags. Both
tags can point to the same commit. [Scout release instructions](math-scout/CONTRIBUTING.md#packaging-and-releases)

Upstream references:
[Agent Skills specification](https://agentskills.io/specification) ·
[Antigravity plugins](https://antigravity.google/docs/plugins) ·
[Claude Code plugins](https://code.claude.com/docs/en/plugins) ·
[ChatGPT and Codex plugins](https://learn.chatgpt.com/docs/build-plugins) ·
[Plugin packaging and marketplaces](https://developers.openai.com/plugins/build/plugins#package-and-distribute-plugins) ·
[Submitting a Claude plugin to OpenAI](https://developers.openai.com/plugins/guides/submit-claude-plugin)

## License

[MIT](LICENSE) © 2026 Najib Idrissi-Kaïtouni.
