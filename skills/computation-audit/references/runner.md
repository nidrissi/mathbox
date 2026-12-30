# Reproducible bounded runs

Use `scripts/run_experiment.py` only for a command the user has authorized. It
is a provenance helper, not a sandbox or mathematical oracle. It does not fetch
dependencies, execute commands from manifests, capture environment variables,
or install SageMath/other software.

Keep contracts, inputs, manifests and outputs outside `.mathbox-timeline/`.
Use the actual code and data as evidence. Verify that the command itself
also respects this boundary.

Create a contract JSON with these fields (this is a concrete small example):

```json
{
  "model_id": "GPT-6 (exact ID unavailable)",
  "claim_id": "C_PARITY",
  "mathematics": {
    "assertion_tested": "n(n+1) is even for each tested n",
    "coefficient_domain": "Z, exact integers",
    "conventions": "ordinary integer multiplication",
    "inputs": ["integers n with -100 <= n <= 100"],
    "bounds": {"n_min": -100, "n_max": 100},
    "non_claims": ["Does not establish the assertion for all integers"]
  },
  "execution_artifacts": ["checks/parity.py"],
  "software": [{"name": "computation Python", "version": ""}],
  "randomness": {"used": false, "generator": "", "seed": null}
}
```

Record actual software versions in a real contract: `software` is required and
each entry needs a name and a version. The runner records its own interpreter
separately and cannot infer the version of the program it launches. State a
seed and generator when random sampling is used; the runner records them but
does not configure the child program's RNG.

For an agent-authored contract or hand-filled manifest, set `model_id` as in
[attribution.md](attribution.md). This example assumes the host persona
names GPT-6. Replace the manifest asset's empty `model_id` with the exact ID,
qualified family or host, or `null` for unknown attribution. Full validation
checks the format. Only the author can verify the source of the label.
The runner does not collect or propagate model identity. Leave its manifests,
results and logs unchanged.

`mathematics.inputs` describes mathematical inputs and may include objects or
families that are not files. The optional top-level `execution_artifacts` is a
machine-checkable list of project-relative code, import, convention, and data
files. When it is present, it must exactly match the repeated `--input` paths;
when absent, the manifest reports that this cross-check was unavailable. The
runner cannot infer the dependency closure of arbitrary programs or authenticate
a declared mathematical bound.

```bash
python3 <skill-directory>/scripts/run_experiment.py \
  --root /path/to/project --contract /path/to/project/contract.json \
  --input checks/parity.py --output computations/parity-001 \
  --result computations/parity-001/table.json \
  --timeout 30 --max-output-bytes 1048576 \
  --max-memory-bytes 1073741824 --max-cpu-seconds 20 \
  --max-cores 1 --max-threads 1 -- python3 checks/parity.py
python3 <skill-directory>/scripts/validate_manifest.py \
  /path/to/project/computations/parity-001/manifest.json --root /path/to/project
```

The example assumes `checks/parity.py` itself creates
`computations/parity-001/table.json`; `--result` declares and checks that file but
does not redirect stdout or synthesize the result.

`<skill-directory>` is the resolved installed computation-audit directory. The output directory must be new and inside
the project. Every repeated `--result` is a project-relative regular file that
the command must create below that fresh directory. Results cannot be inputs or
runner-owned `manifest.json`, `stdout.txt`, or `stderr.txt`. Missing, symlinked,
or non-file results make an otherwise successful run unsuccessful. Use
distinct project-relative paths for v2 inputs, logs, results and the manifest.
Repeated separators and `.` components name the same file. A file cannot
double as a directory or an artifact in another role. With `--root`, the
validator checks artifact hashes and rejects symlinks in the manifest path
and in v2 artifact paths, including parent directories below the project root.
It also compares file identities. Two hard links name one file even when
their normalized paths differ. The runner records a declared result linked
to an input, log or earlier result in `invalid_results` and omits it from
hashed outputs. An otherwise successful run then has status `result-invalid`.
Separate files may have identical bytes.
You can check a direct external copy of the manifest against project artifacts.
Ledger registration requires the actual project-relative manifest.

The command uses project root as its working directory and runs as an argv array
with `shell=False`. Shell pipelines need an explicitly authorized shell
invocation. Do not put credentials in argv or emitted logs.

The runner writes `stdout.txt`, `stderr.txt`, `manifest.json`, and any command-
generated result files. It hashes declared results only after the child exits.
It records the Git commit and dirty state, supplied-input hashes before and after
execution, UTC start, elapsed time, process exit code, effective limits, and
actual run status. Before creating the output directory, `repository.dirty`
checks the containing Git worktree, excluding checkpoint timelines from
tracked and untracked comparisons. It honors `status.showUntrackedFiles`.
Timeline-only changes leave an otherwise clean worktree clean. An
unavailable or failed comparison counts as dirty.

When a parent process already has a stricter hard limit, the
manifest records the effective enforced limit. The runner validates the record,
writes it to a unique temporary file, publishes it atomically using a hard link
in the same directory, then reopens it and rechecks the artifact hashes. This
preserves a worker's own `manifest.json` even if it appears during validation.
An existing manifest, a filesystem without hard links or a failed publication
check causes a recording error. Inspect any files left in that run directory
before attempting a new run in a fresh directory.

Wall-clock time and combined log bytes are always bounded: defaults are
60 seconds and 4 MiB (4194304 bytes), overridden by `--timeout` and
`--max-output-bytes`. Set suitable bounds for long Sage runs before execution. The following caps
are optional:

- `--max-memory-bytes` uses POSIX `RLIMIT_AS` and bounds each process's address
  space. A program can turn allocation failure into an ordinary nonzero exit, so
  the manifest reports that ambiguity rather than claiming an out-of-memory event.
- `--max-cpu-seconds` uses POSIX `RLIMIT_CPU`. It is inherited but is a per-process,
  not aggregate-process-tree, CPU budget. A matching limit signal receives
  `resource-limit`; a hard-limit `SIGKILL` is recorded as consistent with, but
  not uniquely diagnostic of, that cap.
- `--max-cores` restricts inherited CPU affinity where the platform provides it.
  The recorded number is the effective cap after any stricter parent affinity.
- `--max-threads` sets conventional numerical-library thread variables in the
  child environment. Libraries may ignore them, so the manifest keeps that risk.

Unsupported requested POSIX limits fail before the output directory is created;
no requested hard limit is silently dropped. On POSIX, timeout or log overflow
kills the process group including descendants. If the kernel refuses that signal,
the runner terminates the direct process and records the surviving-descendant
risk. On other platforms, termination is limited to the direct process; use an
appropriate project runner for process trees.

Statuses distinguish `completed`, `failed`, `timeout`, `output-limit`,
`launch-failed`, `inputs-changed`, `resource-limit`, `result-missing`, and
`result-invalid`. A command failure remains the primary status even if it also
omits a declared result; the missing result and failed check remain explicit in
the record. Exit codes: 0 completed; 1 recorded unsuccessful run; 2 invalid input
or recording failure. A failed run can be a valid provenance record. Even a
completed run requires review of the implemented assertion and output before
being registered as finite evidence. It never automatically records a proof.

The runner and hand-fillable template use version 2: structured software
versions, observed before/after input hashes, status and hashed outputs.
A complete hand-filled record can link in research-state after validation;
missing observations cannot be invented. Historical v1 records remain readable
with their reported provenance limits. With `--root`, ambiguous project/manifest-
relative v1 outputs are rejected; absent project outputs may fall back to the
manifest directory. V1 pins only as an ordinary ledger artifact.

`--template` checks scaffolds, not evidence. A valid record can document failure;
interpret its status and mathematical contract separately.
