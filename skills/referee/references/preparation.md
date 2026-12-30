# Deterministic manuscript preparation

Resolve [prepare_manuscript.py](../scripts/prepare_manuscript.py) in this installed
skill. Python 3.10+ and the standard library suffice; it runs no TeX, models or
network requests and emits no review verdict.

```bash
python3 <skill-directory>/scripts/prepare_manuscript.py paper.tex --root PROJECT --output RUN
python3 <skill-directory>/scripts/prepare_manuscript.py paper.tex --root PROJECT --output NEW_RUN --previous RUN/manifest.json
python3 <skill-directory>/scripts/prepare_manuscript.py paper.tex --root PROJECT --output RUN --split-level subsection
```

`--root` is the authorized input boundary, defaulting to the main file's directory.
With it, relative manuscript paths resolve against that root; otherwise against
the current directory. `--output` and `--previous` remain caller-relative.
Inputs resolve from the main directory, then the including file as a lenient
fallback. Confine paths/symlinks before reading; never open refused content or widen
the boundary without authority.

Keep the main file, included files, previous manifest and review directory
outside `.mathbox-timeline/`. Both requested and resolved paths count.
If an include reaches the archive, stop and report the coverage gap.
Request a self-contained source outside the archive before continuing.

Missing inputs, cycles, dynamic filenames, invalid UTF-8, unclosed literals or
arguments and exceeded limits fail with exit 2. Limits are 32 levels, 512 unique
files, 4096 expansions, 16 MiB expanded characters and 16 MiB per input file.
Write failures may leave an incomplete directory; the manifest is written last.
Retry with a fresh directory. Existing output paths, symlinks and `.mathbox/`
outputs are refused.

The run contains immutable `manifest.json`, `full-source.tex`, `context.json`
and `sections/*.tex`. Add the [review artifacts](output-contract.md) beside
them. Keep snapshot files and earlier runs unchanged.

## Inventory and limitations

Units start at sections by default. Use `--split-level subsection` when sections
are too long for one focused pass or revisions are expected to stay local. Each
subsection becomes a unit, and a section's text before its first subsection is a
lead-in unit. A lead-in containing just a plain heading, labels, whitespace and
comments is marked unreviewable. A section without subsections keeps its
section-level unit and `id`. Group coupled units into one pass by dependency.

Include substantive front matter after `\begin{document}`. Review nonempty
`verbatim`, `Verbatim`, `lstlisting`, `minted`, `\verb` and `\lstinline`
listings. Each such listing in the body belongs to exactly one reviewable
unit, including in otherwise skipped sections. Check preamble listings in
whole-paper passes and use `unit_id: null` for findings there.

Inside a listing, `%` is literal and apparent TeX commands are inert until the
closing marker. For `minted`, `Verbatim` and `comment`, the helper requires
the marker on its own line, allowing surrounding spaces and tabs. A quoted
`\end{minted}` in code cannot close the listing. For `verbatim` and
`lstlisting`, the first exact closing marker can follow content on the same
line. Ordinary TeX comments and `comment` environments contribute no content.
`alltt` still processes commands.

The schema-1 manifest carries `main`, `split_level`, hashed `sources`,
`source_files_sha256`, expanded `source_sha256`, `global_context_sha256`,
`source_map`, `units`, `limitations`, `comparison`, global `contract_sha256` and
a portable `contract_files` map of relative skill paths to SHA-256 values.
`preparation_version` 2 tracks visible listings separately from TeX structure.
Version 1 can omit a listing from front matter or mark its unit unreviewable.
Prepare a fresh snapshot and recheck coverage before relying on such a review.

Unit keys used for review are `id`, `sha256`, `identity_sha256`, `file`,
`reviewable`, `skip_reason` and `location`, plus title/kind and expanded spans.
Copy `id` exactly: its kind/title/text identity plus occurrence is independent
of position. Duplicate identities are ambiguous. Cite author labels, original locators and
exact quotes, never extracted numbering/offsets. Source maps resolve multi-file units.

Inspect skipped bibliography/acknowledgment material before excluding it from
proof coverage. Treat the context as an index. Check macro-defined headings,
conditionals, catcodes, custom literals, `includeonly`, `TEXINPUTS`, import paths
and bibliography/graphics/package contents manually. External listings such as
`\lstinputlisting` and `\inputminted` also need manual inspection within the
authorized boundary. Disclose affected coverage.

## Incremental comparison

`--previous` validates metadata only and never reads paths named in it. It reports
candidate unchanged/added/removed/ambiguous units, main/context/contract changes,
`contract_files_changed` (null for old manifests lacking per-file hashes),
`previous_split_level`/`split_level_changed` (old manifests count as `section`)
and `whole_paper_invalidated`. Any source/inventory/main/context/contract change
requires fresh whole-paper notation/claims passes and final reconciliation.
Prepare a revision at the previous run's split level; after a level change only
sections without subsections can remain candidates.

`candidate_unchanged` records text identity only. Before reusing a local pass
across revisions, require its complete original observation and receipt,
`self_contained: true`, empty `unchecked_scopes` and `conditional_dependencies`,
and matching, unambiguous unit IDs in both snapshots. The main file, global
context and entire review contract must match. Check definitions, conventions,
dependencies, source and computation evidence, and current locators. Record
the reason for reuse. Preserve legacy v1 returns as historical leads only.

The provider runner stores revised snapshots under `review/revisions/` and
also checks actual inputs, locators and execution settings. A prepared
snapshot can be inspected in either installation.
