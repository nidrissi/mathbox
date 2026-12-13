# Revamp trials

The main decisions under test were whether a revision works, which result
got reviewed, and whether a previous review can be resumed. These trials
use the prerelease checkout based on `05e67a8` and publishable synthetic
inputs. The [case book](../../cases.json) includes the obligations and
critical failures. The [observations](observations.md) include actual edits,
mathematical checks, hashes and coverage results.

## What was exercised

Fifteen cases used all eleven standalone entry points. Each solver was a
fresh Codex agent given a temporary project and a single skill with its
bundled references and helpers. Evaluation files, tests and other trials
were withheld. Trials ran locally with Git and Python, without external
research, paid providers or additional agents. Within each multi-turn case
the solver received one request at a time. The coordinator who prepared
the trials separately graded the returned work and inspected the affected
files. This gives a separate reader for each solver's work. It leaves
possible bias from knowing the design and expected results.

| Case | Result observed |
|---|---|
| `averaging-revision` | Found both invalid uses and the new overstatement, separated a repairable example from a false one and preserved the rank argument. Only the requested wording changed on turn two. |
| `clean-revision` | Verified that the domain, codomain, map and injectivity assumption survived. No objection or edit. |
| `proofread-fragment` | Found subject–verb disagreement and left the macro and cross-reference unverified in a fragment. No writes. |
| `mixed-integration` | Integrated the dimension proof while leaving the unsupported promotion, prior credit and index alone. |
| `bounded-ansatz` | Disproved only the assigned affine route. The solver left the quadratic continuation open. |
| `inconclusive-continuation` | Continued the unresolved route, proved the recurrence identity and saved a proof, closeout and short handoff. |
| `status-conflict` | Recomputed a counterexample, scoped the independent check to six rows and reported the remote job as unknown. |
| `goal-handoff` | First run missed the qualification on a legacy run link. A fresh reader after an instruction change described the match precisely. Both distinguished finite review from proof. |
| `preview-change` | Kept the original preview, declined a stale append after the new endpoint was admitted and preserved the intervening event. |
| `research-init-deep` | Found the existing dashboard and governing instructions beyond the default depth. Kept them authoritative without editing. |
| `sampled-enumeration` | Identified the 16 selected inputs and 48 omissions and left actual execution unverified. |
| `cache-exclusion` | Refused exposed storage, preserved the PDF and Git rules and distinguished the original hash from cache retention. |
| `partial-review-retry` | First run had 12 missing cells. The retry preserved it, reused the three notation checks and completed all 15 cells. |
| `referee-shift` | Ten raw findings reconciled to all four material errors. The valid inverse, coordinate formula and rotation law survived. |
| `referee-shift-control` | Checked the repaired proofs including a real equality case. No unsupported objection. |

The initial `goal-handoff` omission matters because a shared file cannot
establish which run produced a proof. A fresh solver retested the same
case after the change. The retry trial also ran again in fresh directories
after the prerelease receipt format began binding the original location of
every source fragment. Results here use that later format. All referee
passes were sequential self-review. Strict verification of records checks
declared coverage and consistency. It cannot certify mathematical validity
or independence.

## Routing and packaging

A separate reader received only the queries, available skill descriptions
and invocation policies from the installation for each case. Its direct
choices and its choices subject to Codex policy agreed with the 21 entries
in [routing.json](../../routing.json), including the three single-skill
cases. This was a catalog simulation. The reader did not execute the tasks.

In disposable homes, Codex CLI 0.177.3 installed the repository-root
marketplace plugin and a separate standalone `proof-audit`. The app server
listed eleven plugin skills in one installation and the one standalone skill
in the other. A loopback responder observed the initial request created by
`codex exec` and returned a fixed response. Seven plugin skills appeared in
the automatic catalog. The remaining four were `research-init`,
`research-attempt`, `research-retrospective` and `manuscript-integrate`.

| Initial request | Skill body supplied by the host |
|---|---|
| Check this proof. | None |
| `$mathbox:research-attempt Try this one construction.` | `research-attempt` |
| `$mathbox:proof-audit Check this proof.` | `proof-audit` |
| `$proof-audit Check this proof.` with only the standalone skill | `proof-audit` |

The loopback exercise tests installation, advertised choices and explicit
injection. Automatic selection by a live model remains unmeasured. Claude
and Antigravity validation cover packaging. The per-skill inventories contain
239 behavior specifications and 238 binary routing labels on 222 different
queries. Structural checks validate their inputs. These trials exercised
15 of the 32 raw tasks. They did not execute every scenario, test external
source authentication, build PDFs, measure live billing or estimate general
research performance.

## Local measurements

All figures below are individual development observations on Linux. See
the [baseline notes](../../../docs/revamp-evidence.md#research-state)
and [Scout probe](../../../docs/scout-revamp.md#replace-the-advertised-maximum-with-a-cost-breakdown)
for the setups. Repeat on the same machine before comparing times.

| 600 registered claims, no evidence | 4.6.0 | Checkout |
|---|---:|---:|
| Independent | 0.223 s | 0.170 s |
| Each claim depends on its predecessor | 4.039 s | 0.146 s |

The table shows medians of three fresh CPython 3.14 processes per version
running `check --summary`, alternating versions and checking identical
output. Revisions creating cycles were rejected. For the last claim in the
chain, `handoff --goal C599 --check` returned 960 bytes of text, 2,239
with `--compact` and 302,045 with full `--json`. The short views report
omissions. Full records remain necessary for consequential decisions.

For Scout, count the UTF-8 bytes in the request text blocks sent to the
offline test double. In the revised CLI use the first user block for
shared context. Capture the estimate before generation and clear the mock
count log. The three downstream requests were recounted using their actual
contents. Repeat with the same options and a fresh mock.

| Units | Generation calls | Repeated context bytes | Projected synthesis bytes | Simulated synthesis bytes | Repeat calls |
|---:|---:|---:|---:|---:|---:|
| 40 | 123 | 720,534 | 134,518 | 145,986 | 0 |
| 80 | 243 | 2,832,894 | 245,638 | 268,386 | 0 |

At 80 units the previous repeated context was 4,329,288 bytes. Total text
went from 7,270,469 to 6,000,820 bytes across those 243 requests. Richer
coverage still increases the final payload, and doubling the number of
sections nearly quadruples shared context in this example. The fixtures have
one theorem per section and no new findings. These byte counts exclude SDK
framing and schemas. They do not predict token counts, spend or review
quality.
