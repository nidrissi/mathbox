# Adopt the ledger without rewriting a project

1. Inspect instructions, current claims and exact supporting artifacts. Resolve
   which files currently carry authority. Do not initialize a ledger merely
   because a project contains mathematics.
2. State a concrete mapping from existing claim IDs to exact ledger contracts.
   Preserve IDs where valid. Separate differently quantified/restricted claims;
   leave ambiguous historical assertions unresolved.
3. Under the user's authorized setup/edit scope, initialize `.mathbox/`. Record
   leaves before consumers. Pin only evidence actually checked against the claim;
   an old “proved” label without an accessible argument stays conjectural.
4. Import source checks and finite runs with their original scope and provenance.
   Do not manufacture independent review metadata or upgrade historical evidence.
5. Run brief `check` and `status` first, then compare the relevant exact claim
   contracts through full or JSON detail with the old claims file. Explain disagreements
   using evidence strength, never timestamps alone. If replacing the old view,
   preserve its substantive material and designate the new authority explicitly.
6. Keep the compact research log and existing immutable route records. The ledger
   stores claim/evidence transitions; the records store reusable mathematics.

Do not infer that an old launched process is still running. If lifecycle history
is useful, register a program and route run using an existing ledger event as `base_event` (the import checkpoint if no
historical event exists), and the historical commit in `base_revision`,
then add an `unknown` observation unless liveness was actually observed. Import
parallel proposals through the current ledger's single writer. Preserve each
run's base/result revision and record explicit conflicts; never infer precedence
from import order or merge two numbered event directories.

Migration is optional. A project can retain Markdown tables and use the same
evidence distinctions manually. There is deliberately no automatic prose parser
that turns confident historical summaries into proof events.

## Enable proof-specific inputs

Use helper 2.0 or later on every host that reads or writes the project.
`init` and existing projects stay on `recorded-evidence-v1` until an explicit
changeover. Even a new empty project can compare and opt in. Confirm project
authority for the change and preserve a restorable copy of the config, journal
and artifacts. Resolve this skill's `scripts/research_state.py` as `TOOL`.

```bash
python3 "$TOOL" --version
python3 "$TOOL" --root PROJECT --json migrate > comparison.json
```

The comparison only reads the project. Save it outside the ledger and
inspected artifacts. Review both projections in full. Compare claim states,
mandatory dependencies, disputes, evidence and review IDs, stale records,
relocation checks, run statuses and route eligibility. A missing issue can be
as significant as a new one. Inspect every `outdated_targets` entry before
resuming a route. Keep unexplained differences unresolved and investigate.

After review, use the same comparison file to enable v2.

```bash
python3 "$TOOL" --root PROJECT migrate --apply --expect-preview comparison.json
python3 "$TOOL" --root PROJECT --json status
python3 "$TOOL" --root PROJECT handoff --goal CLAIM --check
```

Skip the goal command if no claim is registered. The helper repeats both
projections under the writer lock. It refuses a stale comparison or differing
results. It atomically updates only `.mathbox/config.json`, retaining local
write policy, keeping `schema_version` at 1 and setting
`projection.semantics` to `recorded-evidence-v2`. The pinned `legacy_head`
identifies the exact end of the old history. No event, timestamp or hash is
rewritten. Unrecognized old payload fields acquire no new meaning. Old
helpers reject the upgraded projection. Use
[`mathbox-deferred-v2`](deferred-packet.md) for subsequent packets.

Every inherited statement dependency stays mandatory for every proof.
For example, if B previously depended on A, setting `requires: []` on a
new proof of B preserves A. To remove an unnecessary dependency, first
inspect `impact B` and the proof artifacts. Revise B's full contract with
the corrected dependencies and a reason. This stales old evidence. Record
only independently revalidated arguments under the revised contract,
listing [exact proof inputs](ledger.md#exact-proof-inputs-on-v2). A direct
argument can now survive losing an alternative path via A.

Before any v2 event exists, a rollback can restore the preserved config
after verifying the head still equals `legacy_head`, checking local policy
and stopping other writers. Once a v2 event exists, use a compatible reader
or a separately verified export preserving all proof and run links. Changing
the version back would discard those semantics. Never edit or truncate the
journal to force a downgrade.

## Register archived originals

For byte-identical files already moved into an archive, use
[artifact relocations](ledger.md#artifact-relocations), not replacement evidence.
Immutable Markdown records may become the new live authority under project policy,
but cannot replace a historical LaTeX source pin unless they have exactly the
pinned bytes. Do not recreate the old paths, rewrite old events, edit a pinned
manifest, or issue another terminal result for a completed run.

Resolve the source checkout's supporting helper as `TOOL` and inspect its version
and the consumer's state without modifying that consumer:

```bash
python3 "$TOOL" --version
python3 "$TOOL" --root PROJECT --json check
python3 "$TOOL" --root PROJECT --json pin-impact proofs/lemma-2.tex
```

Relocations require helper 1.1 or later with `artifact-relocation-v1`.
The batched lookup and guarded append below use helper 2.0. Start from a
reviewed `archive-map.json` of exact original paths, archive locations and
recorded hashes. The all-zero hash below is illustrative.

```json
[
  {
    "path": "proofs/lemma-2.tex",
    "destination": "archive/2026-01/proofs/lemma-2.tex",
    "sha256": "0000000000000000000000000000000000000000000000000000000000000000"
  }
]
```

The following standard-library script prepares a proposal array from active pin
references returned by the verified journal. It writes only the requested proposal
file. Set the actor and reason to the actual migration provenance before recording.
The map is selection input, not authority: unmatched hashes fail here, and recording
still independently checks each original event/slot and the actual destination bytes.

```bash
python3 - "$TOOL" PROJECT archive-map.json relocations.json <<'PY'
import json
from pathlib import Path
import subprocess
import sys

tool, root, mapping, output = sys.argv[1:]
proposals, selected = [], set()
rows = json.loads(Path(mapping).read_text(encoding="utf-8"))
if not rows:
    raise SystemExit("Empty archive map")
reports = json.loads(subprocess.check_output(
    [sys.executable, tool, "--root", root, "--json", "pin-impact", "--",
     *(row["path"] for row in rows)], text=True))
for row, report in zip(rows, reports.get("paths", [reports]), strict=True):
    refs = [ref for ref in report["references"]
            if Path(ref["path"]).as_posix() == Path(row["path"]).as_posix()
            and ref["sha256"] == row["sha256"]]
    if not refs:
        raise SystemExit(f"No recorded active pins match {row['path']} and its hash")
    pins = []
    for ref in refs:
        identity = (ref["event"], ref["slot"])
        if identity in selected or ref["relocation"] is not None:
            raise SystemExit(f"Duplicate or already relocated pin: {identity}; inspect replacements")
        selected.add(identity)
        pins.append({key: ref[key] for key in ("event", "slot", "path", "sha256")})
    proposals.append({"type": "artifact-relocation", "actor": "researcher", "payload": {
        "pins": pins, "destination": {"path": row["destination"], "sha256": row["sha256"]},
        "reason": "Original source moved unchanged into the immutable proof archive."}})
Path(output).write_text(json.dumps(proposals, indent=2) + "\n", encoding="utf-8")
print(f"Prepared {len(selected)} pin references in {len(proposals)} declarations")
PY
```

For inactive historical evidence or superseded claim revisions, inspect the original
events and construct explicit slots manually; active `pin-impact` intentionally
omits these. Registration does not reactivate them. A later move must name the
current declaration in each pin's `replaces`; never feed archive paths back into
the map as if they were original pin identities.

Preview and inspect all declarations, then append under the consumer project's
existing authorization. These commands register locations and never move files:

```bash
python3 "$TOOL" --root PROJECT --json record-batch relocations.json --dry-run > preview.json
python3 "$TOOL" --root PROJECT record-batch relocations.json --expect-preview preview.json
python3 "$TOOL" --root PROJECT --json check
python3 "$TOOL" --root PROJECT check --summary
python3 "$TOOL" --root PROJECT status
python3 "$TOOL" --root PROJECT handoff --goal CLAIM
python3 "$TOOL" --root PROJECT next --full --goal CLAIM
python3 "$TOOL" --root PROJECT --json pin-impact archive/2026-01/proofs/lemma-2.tex
```

Count references separately from files: one moved file may back several pins,
such as two artifact slots of one evidence event, a completed run's result and a
manifest input, and every exact pin needs its own entry. Check that each run
recovers its original outcome and that any remaining snapshot, dependency or
review conditions remain visible. If a batch append is interrupted, inspect the
committed prefix and prepare only the remaining declarations; replaying already
recorded declarations is a conflict, not an idempotent update.

To archive an old version while revising the live file in place, copy the old
bytes to the archive first, then register the relocation with
`"release_original": true` on each affected pin; register it before the edit
when possible, so the record precedes the change. If an archived file later
returns to its original path, register a return as described in
[ledger.md](ledger.md#artifact-relocations) instead of keeping a duplicate copy.

Project scripts or validators that read pinned paths directly may still expect
the original locations. Update them under the project's own authority to accept
verified relocation references, keep rejecting genuine integrity or freshness
problems, and never delete valid files to reproduce an earlier failure count.
