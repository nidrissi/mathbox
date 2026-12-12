# Read a handoff

The ledger helper projects current evidence and checks pins each time. Run
`handoff --goal CLAIM --check` once for both the goal and a project-wide
issue count. Use `--compact` for JSON suitable for a first read. Keep the
[view module](../scripts/research_handoff.py) with the
[entry point](../scripts/research_state.py) in a copied installation.

| Need | Read |
|---|---|
| Decision about a target | First claim in the brief, its exact contract, `blocked_by` and individual evidence rows |
| Proof review | Exact evidence ID, pinned artifact, scope, revision, review ID, outcome, report and any stale or missing inputs |
| Progress from other work | Latest reconciliation per target, earlier conflicts, open runs, unreconciled results and route continuation |
| All details about the goal | `--json handoff --goal CLAIM`, including `state`, `routes`, `closed_routes` and `run_evidence` |
| All integrity and freshness issues | `--json check`, including records outside the goal |

With `--check`, exit 1 means at least one issue anywhere, even when
`check.scope_issues` is zero. `check.global_issues` includes those in scope.
Without `--check` a successful handoff exits 0 even with issues. Exit 2
indicates an error. A clean integrity check can coexist with a refutation,
a disputed claim or a failed review.

For a relocated statement, the brief, `--compact` and `--full` handoffs
give the effective path with the original locator. The full JSON preserves
the recorded statement path and lists the relocation separately. Read the
archive when a released original path now contains different text.

The compact response bounds sample counts, keeps the requested contract
verbatim and clips supporting prose with an ellipsis. Inspect omitted counts
and expand before relying on an absence. Use complete review objects in the
full JSON. The older aggregate `claim.review` can combine information from
different evidence records. The compact view attaches each review to the
record it actually examined. `independent_pass` requires a fresh independent
pass on that evidence with no outstanding challenge, stale evidence or
blocked proof input. Review objects remain visible even when the flag is
false. Inspect the reports, mandatory claim dependencies and any
counterexample before drawing a conclusion.

For example, suppose a proof E4 states that one of two consecutive integers
is even. The only independent review E3 covers a computation E2 of
$n(n+1)\bmod 2$ for $0\leq n\leq 20$. Verify the actual proof and the
bounds. A short answer could be

> The universal parity claim has a direct argument in E4. One of $n$ and
> $n+1$ is even. E3 checked only E2's 21 cases. E4 still needs an independent
> review under this project's promotion rule.

Avoid inventing such a rule, review or next step. If all that survives is
the run and its status, say what remains unverified.

## Keep kinds of dependence separate

- A claim's `dependencies` are mandatory. Under v2 an individual proof can
  also name exact `requires` records. Inspect `blocked_by_evidence` per proof.
  The selected support graph includes alternatives for navigation. Losing an
  input on one path may leave a different proof usable.
- `route_context` helps explain proposed work. A ready route, a completed run
  or a linked auxiliary theorem cannot discharge the goal on its own.
  Inspect `outdated_targets` if a revision changed the route's scope.
- `run_evidence` maps result event IDs to recorded outputs or legacy
  suggestions. `recorded` uses explicit links. `matching-artifact` uses the
  same normalized recorded path and SHA-256, excluding manifest inputs.
  This can return several candidates, including inactive records. Use these
  only to navigate. A linked record's activity and the current claim status
  are separate. A v2 result explicitly listing no outputs stays unlinked.
  For an auxiliary claim outside this view inspect its own handoff.

When resuming, read the latest reconciliation's reason and next question,
then check pending parallel returns, recorded conflicts and route blockers.
A selected program's earlier runs stay visible even when a revision removes
their route from the current goal. Reassess the route before resuming it.
A result's next question can differ from the coordinator's decision. A past
conflict might already have a disposition. Check the sequence and the exact
artifacts before reporting it as open. Report the gap between the changed
result and the target. Preserve any project-specific checkpoint or status file.
