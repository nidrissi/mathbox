# Which recorded arguments survive?

Use this optional, read-only view for one goal on `recorded-evidence-v2`.
Keep [research_support.py](../scripts/research_support.py) beside the
[ledger helper](../scripts/research_state.py). Check with `--version` for
helper 2.1 or later. No migration or external dependencies are needed for
an existing v2 ledger.

```bash
python3 "$TOOL" --root PROJECT handoff --goal T --check
python3 "$TOOL" --root PROJECT alternatives --goal T
python3 "$TOOL" --root PROJECT alternatives --goal T --withdraw K
python3 "$TOOL" --root PROJECT --json alternatives --goal T --withdraw-evidence E000010
```

Use IDs from the project. Compare the same head, revisions and artifacts.
Repeat either withdrawal option to combine losses in one scenario. A claim
loss disables every record for that premise. An evidence loss disables only
that supporting record, including uses of its exact ID. If it was the
premise's last available support, the premise stays as an open assumption.
Both leave the ledger untouched. To challenge a counterexample, inspect its hypotheses
and evidence under the [ordinary review rules](ledger.md#reviews-and-corrections).

## Example

Let $F$ be an endomorphism of $V$ and $U$ a subspace. The project needs
surjectivity (T). Both recorded arguments require finite dimension (H).

- P cites one proof reducing $\ker F\cap U=0$ to injectivity on $U$ (A)
  and another identifying the intersection with $\ker F$ under
  $\ker F\subseteq U$ (K). Together these imply injectivity.
- Q cites injectivity from a left inverse (B). Both arguments finish by
  rank-nullity using H.

The named unresolved sets are $\{H,A,K\}$ and $\{H,B\}$. With K unavailable,
P loses an exact input while Q remains conditional on H and B. Loss of H
alone blocks both. The minimal losses in the original comparison are
$\{H\}$, $\{A,B\}$ and $\{B,K\}$. Other implications might exist. For
instance B actually implies A and K, but the ledger cannot silently use
that argument in P.

## Interpret the result

- All proofs and sources for a claim require its mandatory dependencies.
  A premise without an available proof or source is an **open assumption**,
  along with its prerequisites. Its unavailable records stay listed beside
  it, so a failed proof never leaves a premise worse off than no proof.
  Open assumptions are fixed before any claim is withdrawn. A withdrawn
  claim is never assumed, and neither is a claim whose recorded argument
  used it. An unsupported goal itself supplies no path. A proof with a
  stale artifact, a failed or conditional review or an inactive exact input
  stays unavailable, including as an exact input to another proof. Read
  the blockers on the claim and the individual record. A current counterexample record
  blocks the claim unless it has a failed review. Inspect disputed records
  separately. Missing evidence alone cannot refute a claim.
- A proof's `requires` names exact records. An alternative only helps where
  the claim itself is required. A computation can supply an exact input
  to a recorded coverage argument. Its claim remains open without a
  qualifying proof or source. Inspect bounds, coverage and actual evidence.
- For simultaneous premises, union one sufficient set per premise.
  For alternatives, collect the sets. Remove duplicates and strict supersets
  at each step. Retain the individual proof rows even when another route
  needs fewer inputs. A minimal loss hits every remaining sufficient set.
  These are conditional statements about the listed arguments. Recheck
  the mathematics before relying on any of them. `next` continues to use
  reach for prioritization.
- In JSON, `minimal_inputs: [[]]` means some recorded path needs no further
  unresolved premise. Then `minimal_cuts: []` because no loss of an open
  premise blocks that path. With no available path the values are reversed.
  Read `claims` for exact IDs, per-record `inputs` and blockers. An open
  assumption has `open_assumption: true` and lists any `unavailable_support`.
  The recorded status describes the actual ledger before hypothetical losses.
- `--limit N` bounds enumeration, including intermediate candidates and
  output rows. Each set costs its size, at least one unit. The default is
  10,000 and the maximum is 50,000. Incomplete results show completed rows
  only. A null result is unknown. A legacy proof in scope has unknown
  inputs even after migration. Do not infer cuts from a partial family.
- Exit 1 means `complete: false` or project issues, including outside this
  goal. Read `reason` if present and run `--json check` for the issues.
  Exit 2 indicates invalid input or ledger, including v1, unknown IDs
  or a cycle. On v1 use the [handoff](handoff.md) and original artifacts.
  Do not migrate a ledger just to run this experiment.
