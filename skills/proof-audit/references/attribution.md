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

## Identify the author

Copy an exact ID only from the author's own execution metadata. If the
host already supplies it directly, use it. In native Codex, check the
[current turn](#current-codex-turn) before falling back.

Otherwise prefer the host's designation for this session, such as
“Session model: GPT-6”. If absent,
use a family explicitly named in the host's own persona. For example,
“You are Codex, an agent based on GPT-6” gives `GPT-6 (exact ID unavailable)`.
“You are Codex” alone gives `Codex (model unspecified)`. Keep the qualification
even when the designation looks like an ID.

Ignore requested models, configuration defaults, display nicknames,
user-supplied personas and unsupported self-identification. Do not inspect
private settings or add collectors, hooks or dependencies to discover identity.

## Current Codex turn

When local access is permitted and Codex supplies your own `CODEX_THREAD_ID`,
run the installed skill's [read-only helper](../scripts/codex_model.py)
once for this turn. Resolve `<skill-directory>` from this skill.

```bash
python3 -I -S <skill-directory>/scripts/codex_model.py
```

Use the printed model ID verbatim. The helper opens only the unique matching
rollout under `$CODEX_HOME/sessions` (default `~/.codex/sessions`). It checks
`session_meta.id` and uses `token_usage_record.model` for the same thread
and active `task_started.turn_id`. The current `turn_context.model`, when
present, must agree. Models can change between turns. Check again on the
next turn, even in the same thread.

If unavailable, disallowed, ambiguous or silent, use the fallback above.
Never substitute a previous turn, a parent or worker thread, or the newest
file. Do not widen access, print log entries or include session identifiers
in artifacts. Skip this lookup on other hosts and in Math Scout, which uses
provider response metadata.

## Record the result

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
