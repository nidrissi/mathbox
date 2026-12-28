# Deferred packet for a non-executing host

A deferred packet carries work from a session that can inspect and reason
about an initialized project but cannot execute the helper or write project
files. It is a persistence proposal, not a record that persistence happened.
The receiving local command applies it without another model pass.

## Packet

Inspect `.mathbox/config.json` before choosing the envelope. Projects with
`recorded-evidence-v1` or no projection use `mathbox-deferred-v1`.
Projects that [enabled v2](migration.md#enable-proof-specific-inputs) use
`mathbox-deferred-v2` with the same top-level keys. A format mismatch fails
even when migration left the head unchanged. Recheck the intended contracts
and prepare proposals for the current projection.

On v2 every proof must list exact evidence IDs in `requires` (empty for a
direct proof) and include `coverage` for computation inputs. Every run result
must list its produced `evidence` IDs (empty if none). Use earlier batch aliases
for newly produced records. See [exact proof inputs](ledger.md#exact-proof-inputs-on-v2).

Return one complete JSON object. The following example uses v1.

```json
{
  "format": "mathbox-deferred-v1",
  "base": {
    "event_id": "E000137",
    "event_sha256": "0000000000000000000000000000000000000000000000000000000000000000"
  },
  "artifacts": [
    {
      "path": "research/records/2026-09-24-obstruction.md",
      "content": "# Obstruction\n\n**Model ID:** Codex (model unspecified)\n\nThe complete durable route record.\n"
    },
    {
      "path": "proofs/obstruction-lemma.md",
      "content": "# Obstruction lemma\n\n**Model ID:** Codex (model unspecified)\n\nThe complete argument.\n"
    }
  ],
  "index_append": {
    "path": "research/index.md",
    "expected_tail": "- 2026-09-20 — Earlier route\n",
    "content": "- 2026-09-24 — [Obstruction](records/2026-09-24-obstruction.md) — conditional\n"
  },
  "proposals": [
    {
      "type": "evidence",
      "actor": "chatgpt-web",
      "payload": {
        "claim": "C_OBSTRUCTION",
        "kind": "proof",
        "summary": "Conditional obstruction lemma; see the argument and its stated hypothesis.",
        "artifacts": [{"path": "proofs/obstruction-lemma.md"}]
      }
    }
  ]
}
```

The all-zero hash is illustrative. Copy `event_id` and `sha256` from the
highest-numbered `.mathbox/events/NNNNNN.json` into the base; never hash the
file bytes or infer the digest. For initialized state without events use `null`
for both. Ingest rejects either value differing from the current ledger head.

Attribute each new Markdown artifact inside its content, following
[attribution.md](attribution.md). A `.tex`, `.txt` or `.bib` artifact gets a
companion `.md` artifact in the same packet carrying its author's byline.
The example assumes only the host name is known. Use the producing
agent's own evidence, independently of the proposal actor. Leave the
envelope, `index_append` and proposals unattributed.

`artifacts` contains complete UTF-8 text for **new** files strictly inside an
artifact root configured under the local write policy below, with a `.md`, `.tex`, `.txt` or `.bib` suffix. No
path component may start with `.`, and agent instruction files such as
`AGENTS.md`, `CLAUDE.md`, `GEMINI.md` or `SKILL.md` are refused anywhere.
Paths cannot escape the project or traverse symlinks, and one artifact cannot
lie inside another. Existing files cannot be replaced, and no artifact may land
on a path that an active pin depends on (including a missing pinned file, a
relocated original that is not released, a registered archive destination, or a
case variant of any of these): a packet must not stale or silently restore
existing evidence. Do not embed the
conversation; write the actual durable proof, report, or route record. Keep
licensed or private source material under its existing retention policy.

`index_append` is either `null` or one guarded append to an **existing** UTF-8
file listed in `index_files`. `expected_tail` is the exact last line, including
its newline; use `""` only for an empty index. LF and CRLF terminators compare
equal, and the entry is written with the index's own terminator. `content` is
one complete, nonempty line ending in a newline. The index guard rejects a
changed tail. Ingest also refuses an append that would stale a current claim,
evidence, review, or run-result pin. Already-stale pins without a relocation do
not block index appends. Bind such records to a stable claim-scoped artifact
rather than to the index. Use the project's designated route index and follow
its immutable-entry convention.

`proposals` is a nonempty `record-batch` proposal list in dependency order.
The same `alias` and `{"$event":"alias"}` references work within the packet.
Proposals omit generated event IDs, timestamps, event hashes, snapshots, and
manifest closure fields. The helper supplies them, checks proposal validity,
and pins staged artifacts from their exact UTF-8 bytes. Existing artifacts may
also be referenced. Give such a reference a `sha256` only when a tool reported
the exact SHA-256 of the inspected bytes; never compute or guess one. Ingest
rejects a supplied hash that differs from the local file. Without one, ingest
pins the local copy, which may differ from the inspected one, and lists it under
`unverified_existing_pins`. A packet does not certify the mathematics in any
artifact.

`artifact-relocation` proposals are explicitly **local-only** and rejected by
`ingest`, including dry-run and proposals-only packets. Use local
guarded `record-batch` under project authority as described in
[migration.md](migration.md#register-archived-originals).
Existing registered relocations are honored when validating prerequisites for
new evidence/reviews. Neither a staged artifact nor an index append can alter
an active relocated pin's unreleased original or registered destination, even
when the current bytes no longer match the pinned hash. A packet cannot repair
those stale bytes either. Released originals and inactive references do not
reserve paths. A missing active pin cannot become a parent directory for a
new document. This includes unreleased originals and archive destinations,
even through case or Unicode spelling variants. A
packet cannot create an archive and register its relocation in the same ingest.

This version does not accept arbitrary file replacements, deletes, binary data,
commands, or patches. A workflow that needs edits to existing live files must
handle those edits separately under the project's normal authority rules.

## Local write policy

The receiving project decides where a packet may write. Its
`.mathbox/config.json` may contain, beside the schema fields:

```json
"deferred": {
  "artifact_roots": ["proofs", "reviews", "research/records"],
  "index_files": ["research/index.md"]
}
```

Read these lists from the inspected config. Without `artifact_roots`, a packet
creates no files; without `index_files`, `index_append` must be `null`. A
proposals-only packet that references existing files needs no policy. If the
work needs a location the policy does not open, say so instead of emitting a
packet that ingest will refuse. Opening a location is a local decision, never
part of a packet.

## Local ingest

After resolving this skill's `scripts/research_state.py` as `TOOL`:

```bash
python3 "$TOOL" --root PROJECT --json ingest PACKET.json --dry-run > preview.json
python3 "$TOOL" --root PROJECT ingest PACKET.json --expect-preview preview.json
python3 "$TOOL" --root PROJECT ingest -
```

The last form reads one JSON packet from standard input. Packets are read as
UTF-8 whatever the locale; a byte-order mark is ignored. The default output is
the compact `record-batch` summary, the index path, and the artifact and
`unverified_existing_pins` path lists, each capped at eight with an omitted
count. `--json` before `ingest` prints the complete events and lists.
The [preview guard](ledger.md#preview-and-guard-local-writes) also checks
the request, generated event contents, existing file bindings, new artifacts
and complete staged index bytes before writing. Without the saved preview,
ingest still checks the packet's required base and supplied hashes.
Before a real ingest, check that every unverified existing pin holds the
content the remote host inspected, for example that it has no uncommitted edit.

Dry-run takes the writer lock and validates the whole packet without leaving
files or events. Ingest validates everything under that lock, creates each
artifact exclusively so that no existing entry is replaced, replaces the index
atomically with its old bytes plus the new entry, then appends the prepared
events. If an event write reports a failure, the helper rechecks the
journal under the writer lock. A published prefix, unreadable head or
unexpected state leaves the artifact and index writes in place for inspection.
Before the first event, a handled failure attempts to remove newly
created artifacts and restore the prior index while their bytes still match
the writes. An interruption can leave those writes in place even when zero
events landed. Retry the unchanged packet only after verifying the original
head and the complete rollback of its file and index writes.

Otherwise, match the recorded prefix, artifact bytes and index entry to the
original packet. Leave verified writes in place. Build a packet against the
observed head with only outstanding writes and proposals, substituting actual
event IDs for aliases in the prefix. Check that each outstanding proposal still
applies to the intended claim contract, dependencies and artifact bytes.
For each surviving file used by a proposal, include the exact observed
`sha256` in its artifact reference so ingest checks the bytes again.
Revalidate affected proposals if those inputs have changed or cannot be
matched. Resolve unexpected writes before appending. If all work landed,
report the verified receipts.

## Response shape

Give the mathematical finding and its limits in ordinary prose. State that the
packet has **not** been applied. Make the complete packet the last fenced block
in the response, using a `json` fence. Include no ellipses, placeholders,
pseudo-content, or text after that block. If the exact ledger head or required
artifact content is unavailable, say so instead of inventing a packet.

When project rules permit a [checkpoint timeline](timeline.md), give the
receiving writer the brief, project-safe turning points in the prose before
the packet. Keep its format unchanged. Only after successful ingest can
the writer link the actual event IDs, distinguishing original work from
local filing. Direct ingest alone creates no timeline.
