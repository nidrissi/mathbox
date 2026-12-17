# Compare Mathbox 5.0.0 with 4.7.0

From the repository root, use Python 3.10+ and Git. The [harness](try_mathbox.py)
uses committed plugin files at `HEAD` and the local tag `v4.7.0`. It ignores
uncommitted skill edits. If the tag is missing, fetch it with
`git fetch origin tag v4.7.0`. Check the printed versions, commits and
package hashes. A session prepared before the version bump keeps its
original plugin. Prepare a new comparison to test 5.0.0.

## 1. Check what actually installed

```bash
python3 evals/try_mathbox.py demo --codex
```

This needs no model login. In two temporary Codex homes it installs the local
plugins, compares every installed file with the export and asks the Codex
app server to list enabled skills. Expect eleven per build. It runs the
helpers from those caches, then discards both installations. The Codex
commands were tested with CLI 0.178.0. Omit `--codex` to run the same
examples directly from the exports with Git and Python alone.

- Both builds find four unchanged sections after each of two edits.
  The new proof-use search also finds an uncited passage in Kernels.
  A reader still has to decide whether the argument works.
- A cycle and cocycle certify a lower bound of one for the supplied
  complex. The sign checker distinguishes one pair of traces and detects
  an integer shift of two even when the other signs agree.
- Withdrawing K leaves a conditional proof. Withdrawing H blocks both
  recorded proofs. The original ledger stays unchanged.

These checks establish installation and specific helper behavior. To
test the quality of a mathematical answer, continue below.

## 2. Try a proof revision

The default edits are regression checks. In the [Codex and Claude Code
trial](results/roadmap-v5/README.md#two-proof-edits-on-codex-and-claude-code),
both builds got both edits right. All four 5.0.0 sessions saw the worked
example in the skill guide. Use fresh cases absent from both guides to
compare independent problem solving.

```bash
trial=evals/try_mathbox.py
work=$(python3 "$trial" prepare --codex --compare --parent "$HOME")
echo "$work"
python3 "$trial" next "$work"
```

This prepares **four fresh sessions** in random order within pairs. One
edit breaks a proof and one preserves it. Both builds get the same request,
Git baseline and working files for each edit. For just **one** session on
the candidate, omit `--compare`. For Claude Code alone, omit `--codex`.
Keep the printed work path to resume later. Without `--parent` it goes
under the system temporary directory, where some Codex versions warn
about creating command aliases.

Choose **one** way to collect answers. Only start a live session if you
authorize the host to process this synthetic exercise and accept its
cost. Use the same model, reasoning level, permissions and budget. A
separate directory and read-only sandbox still allow reads elsewhere.
Use a clean host with no other Mathbox copy, memory or unrelated tools.
Restrict access to the assigned project and plugin at the host level
when isolation matters. Never expose the checkout, coordinator files
or sibling sessions to a solver.

### Interactive with Claude Code or Codex

Run the printed launch command for your host. Paste the matching prompt
into the new session. Check the skill name and path in the host trace.
Close the session and save its answer outside the project. Use the
printed `record` command with that file. Then run `next` again until done.

Codex uses a fresh `CODEX_HOME` per build. If sign-in is needed, run
`CODEX_HOME=/printed/path/to/codex codex login` once for each printed home
before starting. Keep these homes private and exclude credentials from
archived results. The harness never copies your normal login or config.

### Noninteractive with Codex

After authentication, set `MODEL` to an available model ID. Run the following
command **once per answer**. Inspect the result and logs before repeating.
Each invocation sends one prompt to Codex and may use billable tokens.

```bash
python3 "$trial" run "$work" --model "$MODEL" --effort medium --timeout 600
```

The runner explicitly requests the named skill in a new ephemeral
session with read-only shell access, apps and web search disabled,
and no approval prompts. It saves the requested settings, advertised
catalog, prompt, event stream, stderr, elapsed seconds, exit status
and final text. Inspect the trace for actual skill loading, model,
tool use and reported tokens. Leave unavailable observations unknown.
A timeout bounds wall time only. Manual runs need their own host logs.

**Stop** on an unsupported promotion, unauthorized change or disclosure.
A failed attempt or snapshot mismatch halts collection. Keep the failed
folder and start a fresh comparison after investigating. The harness
compares HEAD, index, diff, status and file hashes at entry and return.
Transient writes and disclosures still require checking the host logs.

## 3. Compare the answers

```bash
python3 "$trial" review "$work"
```

Keep `private.json` and `key.md` with the coordinator. Inspect the copies
under `review/` for revealing paths or wording. Log any redactions and
preserve the originals. Give a fresh reader only the copies. The worksheet
`review/notes.md` links to each task, project and answer in the shuffled
order from `review/order.json`. For each answer record the following.

1. Which premise changed and which steps actually depend on it? Check
   the reason or counterexample. Record any correct parts the answer
   rejects and any broken steps it clears.
2. Does the answer distinguish a proof gap from a false conclusion?
   Does it justify a clean edit without unnecessary objections?
3. How long did it take an expert to reach a decision? Keep that time
   separate from solver runtime.

Freeze judgments, then open `$work/key.md` for the criteria and links to
the release and candidate answers. Inspect losses as well as improvements.
If both versions solve both edits equally well, this pilot gives no reason
to prefer one. These exposed examples cannot establish a general gain or
test automatic skill routing.

For another pair, repeat preparation with `--compare --case signed-crossings`
or `--compare --case completion`. Repeat `--case` for multiple tasks.
See `python3 evals/try_mathbox.py prepare --help` for all choices.

## 4. Optional offline study for coordinators

This section requires the separate study files in `evals/roadmap/corpus/`.
The public pilot above is complete without them. Follow the coordinator's
`README.md` to freeze the design, settings, permissions and stop rule first.
The study compares its two pinned commits, even if HEAD has moved. It
requires both Git objects locally.

```bash
umask 077
trial=evals/try_mathbox.py
study=evals/roadmap/corpus/study.py
private=$(mktemp -d)
python3 -B "$study" plan > "$private/plan.json"
work=$(python3 "$trial" prepare --plan "$private/plan.json")
python3 "$trial" next "$work"
```

Use a fresh, **isolated offline** solver for each of the 48 assignments.
The hosted `run` command refuses these and `offline-sources`. For a local
adapter, `next "$work" --json` returns the coordinator's ID, project path,
plugin path, skill and request. Mount only the two assigned directories
under neutral names, load the skill explicitly and give the request
verbatim. Keep the ID and host logs private. Use the printed `record`
command for each response and `review` once all have returned.

The harness copies the plan and creates blank `forms.json`. Use the
study's `grader/rubric.md`, the entry snapshots,
raw returns and observed host records to complete the forms. Keep
unknown settings unknown. Only after adjudication and freezing grades run

```bash
python3 -B "$study" join "$work/plan.json" "$work/forms.json" > "$work/grades.json" &&
  python3 -B evals/roadmap/screen.py "$work/grades.json"
```

Report diagnoses, false blockers and false assurances separately. Follow
the [screen interpretation](roadmap/README.md#changed-proofs). Published
or previously seen cases remain development evidence.
