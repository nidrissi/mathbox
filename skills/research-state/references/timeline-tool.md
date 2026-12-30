# Filing and reading a checkpoint timeline

Use the [checkpoint format](timeline.md) directly or with the optional
[timeline.py](../scripts/timeline.py) helper. Set `TIMELINE` to its path
in the installed skill. It uses the Python 3.10+ standard library and
works with prose records, with either ledger version, and before ledger
initialization. It needs a host such as Linux or macOS with directory
descriptors and no-follow operations. Filing also requires hard links.
Where the helper cannot open paths safely, it stops with exit 2. Use
the format directly only if the host can meet the same file safeguards.
No command reads session logs, follows artifact references or changes
ledger files.

## File one checkpoint

After the real writes, collect project-relative output paths and any
assigned event IDs from the receipts. Use only material authorized for
retention in this project. The following illustrates the first checkpoint
in a conversation.

```bash
python3 "$TIMELINE" --root PROJECT add <<'JSON'
{
  "started_at": null, "client": "Codex", "model_id": "Codex (model unspecified)",
  "skill": "proof-audit", "request": "Test the claimed implication in Lemma L.",
  "base": null, "targets": ["L"], "inputs": ["proofs/L.md"],
  "outputs": ["reviews/L.md"],
  "steps": [
    {"at": null, "by": "agent", "action": "Found that the proof cancels zero.", "basis": "proofs/L.md, line 5"}
  ],
  "outcome": "Reported the gap. No revision requested."
}
JSON
```

`add` takes one UTF-8 JSON object on standard input. Supply a skill,
paraphrased request, at least one step, outcome and actual outputs even
when earlier context is missing. Identify any gap in `limits`.
The helper supplies
`schema_version`, `recorded_at` and, on the first write, a random `session`
and `part` 1. It prints only the new relative path. For example, after
`s02b8874e973608aa-1.json` add `"session": "s02b8874e973608aa", "part": 2`
to the next input in the same conversation. It never needs previous files.
References are saved in one spelling, so `./proofs//L.md` becomes
`proofs/L.md`. Both manual and filed references must remain nonempty
after normalization. Absolute or drive-prefixed paths, `..`, `file:` URLs
and leading `~` or environment variables are refused, including after
`./` or with suffixes such as `%TEMP%.bak/log.md`. As for the ledger,
the umask decides who else can read new files.
A collision fails without replacing anything. If filing fails after a
ledger append, preserve the receipts and address only the missing timeline.
Never repeat an append for this reason.

## Reconstruct on demand

```bash
python3 "$TIMELINE" --root PROJECT show --ref proofs/L.md
python3 "$TIMELINE" --root PROJECT show --ref E000043 --json
python3 "$TIMELINE" --root PROJECT show --session s02b8874e973608aa
python3 "$TIMELINE" --root PROJECT show --steps --ref L
python3 "$TIMELINE" --root PROJECT check
```

`show` lists checkpoints by observed start in UTC, unknown starts last.
Filing time, alias and part break ties for display. `--session` selects
one conversation in part order. `--ref` matches a whole base, input,
output or target, whatever the spelling of a relative path. Both filters
can apply together.

`--steps` interleaves dated steps across selected checkpoints. Unknown
times appear last as `?`. Use the original part and step numbers to place
them within their exchange. Tied or imprecise times cannot resolve order.
Within one checkpoint, a coarser time that could follow the earlier steps
stays after them: `10:16Z` listed after `10:16:30Z` is shown second.
Times that clearly contradict the listed order are sorted as dated.
`--json` returns the complete checkpoints, or individual steps with
`session`, `part` and one-based `step` when combined with `--steps`.
Step rows keep only attribution specific to that step.

Follow links through inputs, outputs and prior parts. Cite each turning
point by filename and step number. Compare overlapping intervals and
dated steps across files before deciding order. Verify adoption against
the actual revisions. Separate reported recollections from direct exchanges.
If there are no matches or coverage is partial, say so. Work from the
authorized records and leave missing exchanges unknown.

`check` and `show` are read-only and validate names and format. With
`--session`, the reader opens files only for that alias. Otherwise it checks
the whole directory, even with `--ref`. A missing archive in an accessible
project means zero checkpoints.

- Exit 1 means malformed files were skipped. Leave them in place. File a
  correction as a new checkpoint if needed. Repair or remove the original
  only if the researcher asks.
- Exit 2 means bad input or an I/O failure, including a permission error.
  It takes precedence if other files are malformed. Resolve access errors
  before deciding that a record is missing or needs correction.

For individual file errors, standard error names each problem and output
still covers the readable, valid entries. Report the gap since a skipped
file could hold a match. Success says nothing about completeness,
attribution, referenced bytes or mathematical validity.
