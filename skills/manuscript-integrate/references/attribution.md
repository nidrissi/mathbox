# Model attribution

Attribute new immutable work such as route records, proofs, source checks,
audit and referee reports, closeouts, saved handoffs and authored JSON.
Use the first reliable row for the producing agent's own run. Put the
`**Model ID:**` byline near the top of Markdown. The values below are examples.

| What the host exposes | Markdown byline | JSON `model_id` |
| --- | --- | --- |
| Exact execution model ID | `**Model ID:** example-v1` | `"example-v1"` |
| Session designation or family named by the host | `**Model ID:** GPT-6 (exact ID unavailable)` | `"GPT-6 (exact ID unavailable)"` |
| Host identity alone | `**Model ID:** Codex (model unspecified)` | `"Codex (model unspecified)"` |
| No reliable identity | `**Model ID:** unknown` | `null` |

Copy an exact ID only from execution metadata. Otherwise prefer the host's
designation for this session, such as “Session model: GPT-6”. If absent,
use a family explicitly named in the host's own persona. For example,
“You are Codex, an agent based on GPT-6” gives `GPT-6 (exact ID unavailable)`.
“You are Codex” alone gives `Codex (model unspecified)`. Keep the qualification
even when the designation looks like an ID.

Ignore requested models, configuration defaults, display nicknames,
user-supplied personas and unsupported self-identification. Do not inspect
private settings or add collectors, hooks or dependencies to discover identity.

In authored JSON give `model_id` the same value as the Markdown byline,
including any qualification. Use `null` for `unknown`. Open records may
also include supported `model_family` and `model_host` strings. Respect fixed
schemas. If a contract uses an exact-only field such as referee's
`model_assignment.actual_model`, leave it null without an exact ID and
follow that contract for partial evidence. For other formats such as
`.tex`, `.bib` and `.txt`, use an accompanying Markdown or JSON record.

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
