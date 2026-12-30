# Checkpoint timeline

When filing a substantive new entry, save **one** JSON file in
`.mathbox-timeline/` at the project root if scope and privacy rules
permit. Group the record, proof, reports and applied ledger events of one
checkpoint, even across skills. A ledger-only batch counts too. Workers
return key contributions to the coordinator, who files once.

Skip chat-only work, scratch work, routine edits, automatic outputs,
read-only work and previews. Respect narrower assignments and opt-outs.
On a non-writing host, pass the facts separately to the receiving writer.
Keep the timeline outside deferred packets, evidence pins, manuscripts,
indexes and live views. List the file with the checkpoint’s changes.
Follow project retention and Git policy. Never initialize a ledger for it.

## Write from the current exchange

Note UTC time at the start and at significant changes when observable.
`started_at` is the first observed work on this checkpoint. `recorded_at`
is filing time. Use UTC ISO 8601 with `Z` at the known precision.
Give a step an `at` time only from direct observation or an explicit source.
For unknown or inferred times use `null` and give any bounds or partial
dates in `basis`. Keep known order. Never substitute filing, commit or
file times for earlier exchanges. Separate discovery, report and receipt.

Give each conversation a project-local alias of `s` plus 16 random
lowercase hex digits (Python `"s" + secrets.token_hex(8)`).
Reuse it from context, incrementing `part` from 1. If continuity is
uncertain, start a new alias and describe the known connection. Create
`<session>-<part>.json` exclusively, without traversing symlinks. Never
overwrite a collision or search old files to guess the next part. Correct
history in a new file citing the original output. If filing fails, report
the gap and retry only the missing file.

Use the fields below with single-line text. Only times, `base`, `client`,
`model_id`, `effort`, `parent`, `requested_protocol`, `exposure` and
`limits` may be `null`. Describe any other unknown in words.
`effort`, `targets`, `requested_protocol`, `exposure` and `limits` are optional.

```json
{
  "schema_version": 1,
  "session": "s02b8874e973608aa", "part": 2,
  "started_at": "2026-04-08T10:14:00Z", "recorded_at": "2026-04-08T10:31:25Z",
  "client": "agy", "model_id": "Claude (exact ID unavailable)", "effort": null,
  "skill": "research-attempt",
  "request": "After an explanation over the rationals, the researcher asked whether 2x = n always has an integer solution for integer n.",
  "base": "E000042", "targets": ["C", "R"],
  "inputs": ["notes/rational.md"], "outputs": ["proofs/parity.md", "E000043"],
  "requested_protocol": "Start afresh", "exposure": "Saw the earlier rational argument.",
  "steps": [
    {"at": "2026-04-08T10:16Z", "by": "agent", "action": "Proposed x = n/2 for all integers n.", "basis": "exchange"},
    {"at": "2026-04-08T10:19Z", "by": "researcher", "action": "Challenged integrality for odd inputs.", "basis": "exchange"},
    {"at": null, "by": "agent", "action": "Tested input one and withdrew the unrestricted formula.", "basis": "proofs/parity.md"}
  ],
  "outcome": "Kept the formula for even n only. Independent review remains open."
}
```

- Paraphrase the initial purpose and follow-up assignment. Include decisive
  intervening exchanges in the next authorized checkpoint. Give one or
  more ordered `steps` covering proposals, objections, failures, redirects,
  interruptions, resumptions and decisions as relevant. Say what changed,
  why, what was adopted or rejected and what remains open.
- Use project-relative paths and actual IDs. Separate inputs from outputs
  (at least one). Include earlier records carried forward, base revision,
  target/program/run IDs and exact revision, hash or locator where available.
  Keep paths and IDs searchable as separate strings. Put locators and
  hashes in `basis`. Link only applied events. Use `[]` for empty lists.
- Each step names the speaker or role and its basis (direct exchange,
  worker return, artifact locator, reported recollection or unknown).
  Distinguish origin from relay, worker from synthesis and requested
  blindness from actual exposure. For a worker or model change add
  `parent`, `client`, `model_id` and `effort` on that step as applicable.
  Use local role names. Distinguish imported work from local uptake.
  Record uncertain links and gaps in `limits`.
- Keep client separate from model. Follow [attribution.md](attribution.md)
  for the writer and each contributor. Record only observed settings.
  Use only project-safe summaries. Never copy prompts, transcripts, private
  reasoning, personal data, machine paths, provider IDs for sessions or
  users, secrets or usage data. Do not mine logs to build the timeline.

## Read only on explicit request

Keep timeline files out of startup, search, handoff, review packets and ordinary
retrospectives. For a requested timeline, follow exact inputs and outputs
across sessions. Check the cited revisions. Flag missing coverage and
uncertain order. Filing order, a shared topic or a different model cannot
establish causation, priority, independence or mathematical validity.
