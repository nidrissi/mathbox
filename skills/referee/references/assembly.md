# Assemble and verify a prepared review

Resolve [assemble_review.py](../scripts/assemble_review.py) and
[review_artifacts.py](../scripts/review_artifacts.py) in the installed
skill. Use Python 3.10+ and the standard library. The helpers run locally
without a model, provider credentials or a ledger. They record evidence
and check consistency. They cannot establish actual reading, independence,
mathematical correctness or authenticity against an adversarial writer.

## Collect observations

Use a fresh [snapshot](preparation.md) for each review. Keep the same
installed review contract through preparation, assembly and finalization.
Put observations in
`RUN/passes/<pass_id>.json` using [output-contract.md](output-contract.md).
Each reviewer supplies its own coverage. The assembler computes the snapshot
and byte digests, preserves those original files, writes one
`receipts/<pass_id>.json` per observation and assembles `findings.json`.
It fills uncovered lane/unit cells as `not_reviewed`. Keep interruptions,
exposure and failures visible. Only confirmed checks count toward coverage.
Use separate passes for units with different completion states. A partial
pass leaves all its assigned cells unverified. If a return is malformed,
preserve the original in the interrupted run. Record the failure or rerun
that scope in a fresh directory.

Run the first command once the assigned returns are in. Inspect the resulting
inventory before assigning final synthesis.

```bash
python3 <skill-directory>/scripts/assemble_review.py RUN
python3 <skill-directory>/scripts/review_artifacts.py RUN --json
```

Supply any extra inputs **on that first assembly**.

- Save prior leads in `RUN/prior-leads.md` and pass `--prior-lead L001` once
  per ID. Preserve verbatim text, scope, revision and historical attribution.
- When a launch confirms settings unavailable to the reviewer or reveals a
  conflict, use `--coverage FILE`. Supply a JSON object with a `coverage`
  array for those passes. Copy each original coverage object, include its
  `pass_id` and full `model_assignment`, change only confirmed actual settings
  and append a note giving the evidence. Keep the native launch return.
  The assembler rejects a byline label such as `unknown` or
  `GPT-6 (exact ID unavailable)` in a pass's `actual_model`. Keep that pass
  and supply its coverage with `actual_model` null, or the launch-confirmed
  exact ID, plus a note recording the reported label.
- For each eligible prior pass use `--reuse ORIGIN PASS_ID REASON`. Point
  `ORIGIN` to an actual prepared directory. Supply the pass ID and a concrete
  reason covering dependencies, exposure and applicable settings. Leave the
  destination pass file to the assembler. For example, on identical inputs
  and after checking the relevant records, run

  ```bash
  python3 <skill-directory>/scripts/assemble_review.py NEW_RUN --prior-lead L001 --reuse OLD_RUN notation "Same source, contract, inputs, visible leads and reviewer settings."
  ```

## Reconcile and publish

Check each finding and prior lead against the source. Save the final
reviewer's `RUN/synthesis.json` and the report author's
`RUN/report-draft.md` using [output-contract.md](output-contract.md).
Review the drafts before running both commands.

```bash
python3 <skill-directory>/scripts/assemble_review.py RUN --finalize
python3 <skill-directory>/scripts/review_artifacts.py RUN --require-complete --json
```

Deliver `report.md` and `reconciliation.json`. Finalization binds the report
bytes to the synthesis, findings, receipts and named provider attempts.
It flags incomplete coverage visibly in the report. Keep these files together
with the snapshot, raw passes, receipts, any prior leads and any referenced
`attempts/` files. Never edit a published report or overwrite an earlier run.

The reader accepts a direct native or Math Scout run directory. With
`--snapshot-only` it checks preparation alone. By default a consistent
interrupted or partial review exits 0 with its status. Add
`--require-complete` to exit 1 for unfinished synthesis, unchecked cells,
partial or failed passes, or historical evidence. Invalid records exit 2.
Use `--json` for the missing lane/unit pairs, incomplete pass IDs, reusable
observations on the same inputs, conditional dependencies and manual quote
locators. A complete inventory can still contain conditional obligations.

## Resume or migrate

Preserve the previous directory. Prepare another run and check the
[revision rules](preparation.md#incremental-comparison). Only an intact
version 2 receipt for an originally complete pass can support reuse.
The assembler copies the exact original observation, receipt and any
referenced provider return. The new row records the justification and
current unit IDs. Rerun a changed scope, ambiguous mapping or missing check.
Recheck visible leads and dependencies even when the helper finds matching
identities. Scout separately checks the actual provider request.

The reader accepts version 1 reviews in place. Old raw files and missing
metadata stay unchanged. Those reviews lack version 2 receipt and report
bindings. Preserve useful findings as attributed prior leads, then perform
fresh checks. Never add coverage retroactively or promote a copied old file
to a fresh observation. PDF, pasted text and hosts without execution use a
manual inventory with explicit limits and no claim of executable verification.
