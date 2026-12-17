# Model attribution

Attribute new immutable work such as route records, proofs, source checks,
audit and referee reports, closeouts, saved handoffs and authored JSON.
Use the first reliable row for the producing agent's own run. Put the
`**Model ID:**` byline near the top of Markdown. The values below are examples.

| What the host exposes | Markdown byline | JSON `model_id` |
| --- | --- | --- |
| Exact execution model ID | `**Model ID:** example-v1` | `"example-v1"` |
| Model family or designation only, with or without a host name | `**Model ID:** GPT-6 (exact ID unavailable)` | `null` |
| Host identity alone | `**Model ID:** Codex (model unspecified)` | `null` |
| No reliable identity | `**Model ID:** unknown` | `null` |

Copy an exact ID only from execution metadata. Use the family row only
when the host's system context names the model running this session, such
as “Session model: GPT-6”. A product persona such as “You are Codex, an
agent based on GPT-6” can outlast a model or provider switch, so it
establishes the host only. Keep the qualification even if the designation
looks like an ID. A requested model, configuration default, display nickname
or unsupported self-identification supplies no execution evidence. Use the
observed identity even when it differs from the request. Do not inspect
private settings or add collectors, hooks or dependencies to discover it.

In authored JSON use the contract's existing exact-ID field in place of
`model_id` when specified. Keep it null without an exact ID. In open JSON
records you may preserve partial evidence separately as `model_family`
and/or `model_host` strings, omitting unavailable values. Respect fixed
schemas. For other formats such as `.tex`, `.bib` and `.txt`, use an
accompanying Markdown or JSON record.

Each delegated contributor attributes its own work. Attribute a new
synthesis or appended section to its own author. Never transfer a
coordinator's identity to a worker or vice versa. Preserve original
attribution, including qualifications, on reused or extracted text.
When collecting unattributed text, mark the original author `unknown`
in the new record. Credit the collector separately with
`**Extracted by:**` using the same hierarchy. Never backfill or relabel
historical artifacts or imported material.

Leave live dashboards, registries, charters, history and route indexes,
and instruction files unattributed. Ordinary manuscript edits and chat
replies need no field. Deterministic helper outputs (runner manifests and
logs, inspector, cache and snapshot output, ledger check and handoff output)
retain software provenance. Attribute the authored assessment separately.
Keep ledger events, proposals and transport envelopes unchanged. Attribute
only the authored artifact content they carry.
