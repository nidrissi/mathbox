---
name: proofread-math
description: >-
  Conservatively proofread mathematical prose and LaTeX for grammar, typography, syntax, notation consistency, cross-references and uniquely forced local mathematical typos. Use for explicit proofreading requests, including a revised passage or letter, and final self-review of theorem-, proof- or equation-heavy edits. Exclude argument structure, correctness audits, checking a reply against the paper, referee reports and source verification.
---

# Conservative mathematical proofreading

Proofread; do not invent, replace, shorten or substantively repair proofs. Preserve the mathematics, notation, macros,
authorial voice, language variant, and project conventions.

Only for a requested durable report, note the first observed UTC time
and key decisions for one [timeline file](references/timeline.md) if
permitted. Skip this for routine edits. Do not read `.mathbox-timeline/`.

## Select the mode

- **Edit mode:** the caller explicitly asks to correct a file or pasted text.
- **Review-only mode:** the caller asks for findings, comments, or a check
  without edits. This takes precedence even for hunks you just edited.
- **Self-review mode:** invoked after a broader edit; inspect only the changed
  hunks and enough context to resolve notation, references, and prose. Correct
  routine issues only inside changed hunks; report issues elsewhere.

When corrections are not explicitly requested, default to review-only mode. For pasted LaTeX in edit mode,
return corrected LaTeX. For repository files, do not rewrite unrelated text.
If coverage is partial, state the exact scope reviewed.

Keep a request to proofread a revised letter or passage within these limits.
For a request to assess whether a cut preserves an implication, explain
where an argument loses the reader or check a response against a paper,
use the bounded revision review in `proof-audit` when available. If absent,
distinguish the requested substantive check from routine proofreading.

## Workflow

1. Read applicable instructions, nearby definitions/statements, macros, labels,
   and neighboring prose needed to judge the scope.
2. Establish local English, theorem, notation, punctuation, and formatting
   conventions.
3. Review prose and display integration.
4. Review LaTeX structure, environments, delimiters, labels, references,
   citations, and custom commands. If the material defining a reference or
   macro is unavailable, report it as unverified and identify the missing
   context. An excerpt alone cannot establish that a target or command is
   undefined elsewhere.
5. Review local mathematical consistency without auditing correctness, which
   belongs to `proof-audit`.
6. Apply only minimal, high-confidence edits; do not normalize equivalent LaTeX
   or replace correct wording by preference.
7. Re-read every changed sentence/display in context. For a neutral edit
   compare the before and after math tokens, effective macro definitions,
   label targets and local bindings using the [edit check](references/checklist.md#after-an-authorized-edit).
   Include unchanged uses of a changed definition. Flag any semantic change
   or unresolved context before calling a change neutral.
8. Run documented, proportionate validation when available; never invent a
   build or install dependencies.

Citation syntax is proofreading; substantive source questions use available
`literature-check`, or return the exact source obligation if unavailable.

The detailed checklist is in [checklist.md](references/checklist.md).

## Mathematical-token policy

A change to an operator, relation, sign, coefficient, variable, index, exponent,
subscript, superscript, quantifier, hypothesis, conclusion, domain, codomain, or
proof step is a **mathematical-token change**. Apply the same policy to wording,
punctuation, and grouping whenever an edit would change mathematical meaning,
such as the scope of a condition or which terms an operator acts on.

Make one only when the intended correction is uniquely forced by immediate
context, isolated and typographical, and does not require a new argument or
alter downstream reasoning. List every such change explicitly under
“Mathematical-token changes,” including edits made entirely in prose.

Otherwise leave the source unchanged and report the issue. A repeated pattern
alone does not justify changing a sign or index. An unbound symbol may signal a
missing definition. A proof gap is not a proofreading error; use the
available `proof-audit` skill when the caller wants investigation.

## Reviewer notes

Report unresolved issues outside the manuscript by default. Add inline comments
only when explicitly requested, using a compiler-safe project convention or:

```latex
% REVIEWER NOTE: [precise issue and what must be verified]
```

Do not introduce rendered TODO commands unless the project already requires
them.

## Output

Before saving a durable record, proof, report or authored JSON, follow
[attribution.md](references/attribution.md). Use the author's exact
execution ID when available. In native Codex, check the current turn with
[codex_model.py](scripts/codex_model.py) before falling back to the session
designation, host persona family or host alone, in that order. Keep the same
qualified value in Markdown and JSON `model_id`. With no reliable identity,
use `unknown` in Markdown and `null` in JSON.

In review-only mode, return findings for either pasted text or files. Leave
the source untouched and omit a rewritten copy. Order findings by
mathematical/meaning-changing risk, LaTeX errors, then language/typography.
If there are no objective findings, say so.

For edited repository files, report:

```text
Proofread: [file or scope]
- Routine edits: [categories or none]
- Mathematical-token changes: [location and exact change or none]
- Unresolved issues: [location and issue or none]
- Validation: [command/result or not run with reason]
- Coverage: [only when partial]
```

In edit mode for pasted text, return corrected source first, then the same
categories. Leave correct text as supplied.
