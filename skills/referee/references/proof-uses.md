# Inspect one disputed use

Prefer two passages in the reply for a short argument. For a longer
prepared source, [proof_uses.py](../scripts/proof_uses.py) prints candidates
to standard output. It uses the same [preparation](preparation.md) and
[review reader](../scripts/review_artifacts.py) as the assembler. Run it
against an actual snapshot directory. No ledger, provider, server or TeX
execution is involved.

```bash
python3 -B <skill-directory>/scripts/proof_uses.py RUN --label compare --term 'a_0' --previous OLD_RUN
```

- Select a statement by unique label or use `--at N` for its
  `expanded_start` in `context.json`. Inspect the exact statement, preceding
  excerpt, source and statement hashes, unit and original file and line.
  Read the full scope and exceptions, including later conventions.
- Look at references such as `\ref`, `\eqref`, `\autoref`, `\cref`,
  `\cpageref`, `\crefrange`, `\vref[here]{label}` and `\hyperref[label]`. A comma
  separates labels in `\cref{a,b}` but belongs to the single label in
  `\ref{a,b}`.
  Repeat `--term` with a distinctive literal from the actual substitution.
  In the square example, inspect the kernel transport using $a_0$ even
  though it has no citation. A reference for contrast can be excluded.
  Keep mathematical and conditional inputs separate from background.
- Check nearby text and project IDs when matching versions. The earlier
  run can supply several candidates by label or by the masked statement
  without labels. Use `--previous-at N` for another candidate identified
  manually, for instance through a stable project ID. Repeat it for a
  possible merge. For a split, inspect each successor with the same
  predecessor. Keep duplicate matches unresolved pending inspection.
- Add `--html` for a static local page. Follow internal links to quoted
  passages and open the details for imported roles and assessments.
  Hidden text is still in the file. Withhold annotated reports from blind
  readers. Only save output when authorized, outside both review runs and
  `.mathbox/`. Do not publish confidential material.

## Optional annotated quotes

Use `--links FILE` for a local JSON object like the one below. Replace
the placeholders with the current source digest from `manifest.json`,
the supplier's actual offset, and the consuming unit's exact ID and
unique verbatim quote. An annotation can point to an uncited use.

```json
{
  "source_sha256": "<expanded source digest>",
  "supplier_start": 318,
  "links": [
    {
      "origin": "human",
      "id": "reader-2",
      "role": "excluded",
      "unit_id": "<unit id>",
      "quote": "For contrast with Lemma~\\ref{compare}, no diagram is needed here."
    }
  ]
}
```

Use unique JSON keys and one row per observation. Put conflicting roles
in separate rows. Give the original ID from a human annotation
(`human`), a supplied KnowTeX edge (`knowtex`), an already checked ledger
input (`ledger`, preserve exact evidence and revision IDs), or a final
concern (`concern`). In the last case the reader requires a valid review,
the matching concern and its exact quote. The role is always a proposed
classification supplied by the annotator. Choose `mathematical`,
`conditional`, `background` or `excluded`. External IDs are text.
Independently verify their provenance and current applicability.

Rows on one line may refer to different inferences. Compare their separate
anchors and resolve disagreements in the source. A match before the supplier
can be a standing assumption or a forward reference. Literal and reference
search covers prepared body units, with the scanner's limits on macros,
comments and listings. It can miss indirect uses and return false matches.
The helper stops above 200 hits or 1 MiB of annotations. Narrow the search
or inspect by hand. A missing hit cannot clear a dependency. Never count
this as a pass, alter a receipt or add inferred edges to a ledger.
