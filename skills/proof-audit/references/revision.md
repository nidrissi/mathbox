# Review a mathematical revision

Answer the author's question at the requested scale. A question about
changing a file gives permission to review it. Wait for edit authorization
before changing it. Keep the project, worktree and sent correspondence intact.

## Establish the versions

Identify the requested base, candidate, referee requests, response and
authoritative sources. For a working tree, examine staged and unstaged
changes, relevant untracked inputs and included files. Check deletions.
State unresolved version choices and inaccessible sources. Where a fresh
reading matters, read the resulting passage before prior objections when
possible. Disclose prior exposure and distinguish self-review from an
independent audit.

When a reader's first obstacle matters, first try to reconstruct the disputed
sentence from the manuscript through that sentence alone. Withhold later
explanations, earlier verdicts and project notes in an authorized fresh
reading. If already exposed, say what you saw and label the reconstruction
as retrospective. Then check the obstacle against the **full** source.
A later definition may warrant a forward pointer. An undefined term after
the full check needs a definition. A missing inference even with the term
defined is a proof obligation. None follows from a prefix alone.

Match moved passages by explicit label or stable project ID and nearby
text. Keep old and new locators and available digests. Check scope even
when the bytes match. Show both sides of splits and merges. Leave duplicate
unlabelled copies unresolved until context distinguishes them. A label reused
for another result cannot carry forward a review.

## Trace the effect

1. Read the passage as a new reader. What does it promise, and where must
   the reader supply a missing idea? For an exposition question, locate the
   first such transition and describe the smallest useful signpost. Keep
   optional prose preferences separate from mathematical defects.
2. Compare the old and new promises under the exact hypotheses. For a
   proposed cut, name what would disappear and what would justify the
   surviving step. Verify a replacement citation in the required form.
   Inspect the strongest downstream use, including implicit uses without
   labels. Follow affected statements, abstract, examples, other papers in
   scope and the letter. Stop tracing a branch once its obligation is
   unchanged or the effect is accounted for. Name any uninspected consumers.
3. Test the smallest affected case and a nearby result expected to survive.
   An invalid proof can have a true conclusion. Require an admissible
   witness and a failed conclusion before reporting a refutation. Preserve
   the verdict on the submitted argument when independent support exists.
4. Match each supplied referee request to both the live text and the
   reply. Check the exact formula the recipient will see. Compare
   hypotheses and conventions across translations. For a sign convention,
   calculate a case where the rules differ. If a copy has circulated,
   preserve it and prepare any requested correction separately.

## What the proof uses

Select the few uses that decide the question. Read the governing prose on
**both** revisions, including scopes such as “throughout”, exceptions and
where a section convention expires. Cite it if it changes the inference.
Match explicit references against actual reasoning. Look for an uncited
substitution as well as a citation used only for contrast. Distinguish
mathematical input, conditional input, background and explicit exclusion.
State whether the connection came from a reference, annotation, recorded
input or your reconstruction. Keep direct steps even if a longer path
exists. Resolve apparent cycles in the reasoning itself.

For example, consider linear maps $f:F_0\to F_1$ and $g:G_0\to G_1$.
In the original Comparison section, the line before Lemma `compare` assumes
$a_1 f=g a_0$ throughout. A revision drops that line. The new lemma gives
only isomorphisms $a_i:F_i\to G_i$.

| Supplier → consumer | Exact use and decision |
|---|---|
| Revised `compare` → Images, first display | The citation introduces $g=a_1 f a_0^{-1}$ by right composition. This needs the missing square. The final goal is only equality of ranks. |
| Comparison, deleted line → Kernels, transport sentence | Even without a citation the argument uses $ga_0x=0$ iff $fx=0$. This no longer follows. |
| Revised `compare` → Dimensions, opening line | Only $a_0$ is needed for equal source dimensions. This argument survives. |
| Revised `compare` → Aside, contrast sentence | The scalar identity uses no comparison. Leave it alone. |

With all spaces $k$, both comparisons identities, $f=1$ and $g=0$, the ranks
and kernels differ. If the lemma still asserts a diagram isomorphism, the
same example refutes it too. If the standing square merely changed wording,
the example violates it. Check the inverse implication for kernel transport
using injectivity of $a_1$ and use surjectivity of $a_0$ for equality.

For a quantity, follow its actual substitutions to the last use. Keep the
parameter list, domains and exceptional values at every step. For example,
$u_n(x)\le C_n$ for each arity does not give one $C$ for all arities.
The first use of a common bound fails for $u_n(x)=n$ on a singleton.
If $C_n\le 2-1/n$ for $n\ge1$, the common bound $2$ works on that range.

If translation is itself risky, isolate the stated premises, conclusion
and argument. Check each premise against the source and check that the block
preserves every restriction and conclusion in return. Use a second reading
when possible. A block which adds finite type to justify dualization must be
discarded. Reopen the original passage before judging the source.

For a cut, show the particular old inference, the replacement and what it
must establish. Where useful, attach the old derivation by locator or give
a one-sentence bridge outside the manuscript. State whether that bridge
was checked, remains conditional or would require new research. A citation
to existence of some comparison cannot replace a prescribed map.

Keep this in the reply unless saving an audit is authorized. A short Markdown
table beside that audit, outside `.mathbox/`, suffices. For a prepared review
carry its source digest, unit and concern IDs when available. Preserve quote
anchors, receipts and the ledger. An inferred use stays a lead until checked
and separately recorded with authorization. No ledger is needed.

## Give one answer

Lead with what can be cut, whether the change works or which requests
remain open. For each consequential finding give a locator, origin, effect,
decisive evidence and smallest sufficient response. Distinguish introduced
defects from inherited ones exposed by the change. State scope, provenance
and unchecked obligations. A clean revision can have a short answer.

If edits are later authorized, check the exact files again. Preserve correct
wording and unrelated changes. Apply only the local corrections allowed by
the audit contract. Route a genuinely new proof to a bounded
`research-attempt`, verify the resulting revision, then use
`manuscript-integrate` for explicitly requested propagation of validated
results. When a specialist is unavailable, preserve its boundaries.
Recheck changed uses and any response against the final diff.
