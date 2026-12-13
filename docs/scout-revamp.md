# Math Scout design review

For the changes in this checkout, see the [upgrade guide](upgrade.md) and
[Scout commands](../math-scout/README.md#usage). The examples and proposed
contracts below refer to the original assessment.

Make a local review plan the first thing a researcher sees. It should answer
three questions before any provider receives text. Which files will leave the
machine? Which checks will run? What can this revision reuse?

Keep the [shared referee snapshot](../skills/referee/references/preparation.md),
five review dimensions, blind correctness and adversarial passes, raw receipts,
and provider-confirmed attribution. These already let a researcher inspect
what was checked and share review records between Scout and the plugin. Keep the
[standalone wheel](https://github.com/nidrissi/mathbox/blob/05e67a8fac4a7b38923e681ca62b1fdfb87d132e/math-scout/hatch_build.py) and separate releases.

This proposal concerns Scout 0.7.0 at `05e67a8`. The observations below use
synthetic LaTeX, [the workflow test double](https://github.com/nidrissi/mathbox/blob/05e67a8fac4a7b38923e681ca62b1fdfb87d132e/math-scout/tests/test_workflow.py)
and [mock SDK streams](https://github.com/nidrissi/mathbox/blob/05e67a8fac4a7b38923e681ca62b1fdfb87d132e/math-scout/tests/test_providers.py). They establish
what Scout constructs and saves. No live requests, billing measurements or
judgments of mathematical quality were involved.

## First, separate manuscript data from instructions

[`request_for` and `final_request`](https://github.com/nidrissi/mathbox/blob/05e67a8fac4a7b38923e681ca62b1fdfb87d132e/math-scout/src/math_scout/workflow.py#L276-L329)
place extracted manuscript context in the first system block. A comment in a
two-section paper’s preamble appeared in **all nine** Anthropic system and
OpenAI developer payloads when rendered through the respective adapters.
Send preamble, abstract and theorem index as labeled user content alongside
the source. Keep findings and leads in user content. Reserve privileged
messages for trusted review instructions. Test both request shapes and
remeasure cache reuse after the move.

[`execute`](https://github.com/nidrissi/mathbox/blob/05e67a8fac4a7b38923e681ca62b1fdfb87d132e/math-scout/src/math_scout/workflow.py#L846-L879) copies exception
text into coverage notes sent to synthesis. With an OpenAI exposition pass
and Anthropic synthesis, a marker in a simulated OpenAI error reached the
Anthropic request. Store diagnostics locally with appropriate redaction.
Send only a failure category and the affected scope to the next provider.
Keep prior leads confined to synthesis.

Fix three reproducible errors alongside these changes.

- Feed [the OpenAI adapter](https://github.com/nidrissi/mathbox/blob/05e67a8fac4a7b38923e681ca62b1fdfb87d132e/math-scout/src/math_scout/providers/openai.py#L266-L279)
  an `openai_stream` fixture cut just before `response.completed`. The CLI
  raises `RuntimeError` without saving a receipt or coverage. A malformed
  completed response also loses its raw text and metadata during SDK
  parsing. Preserve available response data before parsing, record incomplete
  coverage and return a resumable failure.
- On a CR-only manuscript, [`clip_spans`](https://github.com/nidrissi/mathbox/blob/05e67a8fac4a7b38923e681ca62b1fdfb87d132e/math-scout/src/math_scout/workflow.py#L218-L236)
  reported line 1 for units beginning on lines 4 and 6. Use the preparation
  helper’s `line_breaks` and check CR, LF and CRLF fixtures.
- [Truncation fallback](https://github.com/nidrissi/mathbox/blob/05e67a8fac4a7b38923e681ca62b1fdfb87d132e/math-scout/src/math_scout/reviewer.py#L491-L502)
  selects `xhigh` after `max` for Opus and Sonnet 4.6, a combination
  [Scout’s own table rejects](https://github.com/nidrissi/mathbox/blob/05e67a8fac4a7b38923e681ca62b1fdfb87d132e/math-scout/src/math_scout/providers/anthropic.py#L50-L62).
  Choose the next supported, distinct request. Test every registered
  model and effort, including cases with no valid retry.

## Then, make network access and repeat runs explicit

The [documented dry run](https://github.com/nidrissi/mathbox/blob/05e67a8fac4a7b38923e681ca62b1fdfb87d132e/math-scout/README.md#cost) skips generation and
sends text for token counting. A fresh two-section run produced nine count
requests, including the supplied prior lead in the last one. On an unchanged
mixed-provider resume, [`main`](https://github.com/nidrissi/mathbox/blob/05e67a8fac4a7b38923e681ca62b1fdfb87d132e/math-scout/src/math_scout/cli.py#L198-L228)
scheduled both provider access checks even though only Anthropic synthesis
remained. Users can already [validate an existing run offline](https://github.com/nidrissi/mathbox/blob/05e67a8fac4a7b38923e681ca62b1fdfb87d132e/math-scout/README.md#review-files-and-migration)
but cannot inspect the next run’s plan without credentials.

Build on [`plan`](https://github.com/nidrissi/mathbox/blob/05e67a8fac4a7b38923e681ca62b1fdfb87d132e/math-scout/src/math_scout/workflow.py#L492-L511).
Resolve scope, reuse and dependencies before opening clients. Have all four
proposed commands use the same plan or its recorded result.

| Proposed command | Contract |
|---|---|
| `math-scout plan paper.tex` | Read files and existing evidence locally. Show skipped units, definite calls, conditional calls, reuse reasons, recipients and the evidence each would receive. Support `--json`. |
| `math-scout estimate paper.tex --remote` | Show who receives the text and require confirmation or `--yes` before sending it for token counting. Separate known requests from projections. |
| `math-scout review paper.tex` | Confirm the recipients and work, preflight required models and execute. Recheck conditional calls after section findings arrive. |
| `math-scout verify review/` | Check a stored run offline and distinguish damaged artifacts, incomplete coverage and a completed review. A successful check gives no correctness guarantee. |

A completed run with matching inputs, settings and validated receipts should
return its existing report with zero API calls. Today an unchanged successful
run still schedules a new synthesis.
[Archiving before generation](https://github.com/nidrissi/mathbox/blob/05e67a8fac4a7b38923e681ca62b1fdfb87d132e/math-scout/src/math_scout/workflow.py#L779-L789)
preserves history but removes the visible report if the new synthesis fails.
Make `--refresh-synthesis` explicit. Stage the new attempt separately, validate
it, then atomically update a pointer to the latest successful run. Each
completed directory should remain directly readable by the shared reader.
An interrupted refresh must leave its predecessor accessible.

Check the full chain before returning a stored report. In separate changes
to a simulated run, the shared reader accepted an unrelated one-line
report with a model ID and a reconciliation whose named synthesis receipt
had gone missing. Scout already checks reviewer receipts during reuse.
Extend that protection to synthesis, bind the report bytes and expose the
[coverage and reuse verdicts](revamp.md#use-one-writer-for-referee-reviews)
through both readers.

A simulated exposition pass with `status: complete` and the limitation
“Second paragraph unchecked” [remained complete](https://github.com/nidrissi/mathbox/blob/05e67a8fac4a7b38923e681ca62b1fdfb87d132e/math-scout/src/math_scout/workflow.py#L816-L845)
and was reused on the same input. Request structured unchecked scopes
separately from external dependencies that remain conditional. Treat a
nonempty list of unchecked scopes as partial regardless of the status label.
Keep partial reports visibly incomplete and retry failed or partial passes.
If section findings are unchanged on retry, reuse matching whole-paper
passes as today. Regenerate them and synthesis when the manuscript changes.

## Replace the advertised maximum with a cost breakdown

[`print_costs`](https://github.com/nidrissi/mathbox/blob/05e67a8fac4a7b38923e681ca62b1fdfb87d132e/math-scout/src/math_scout/reviewer.py#L506-L588) warns about
unknown prices, yet a run with only unpriced models still ends with
`Max total cost: $0.00 to $0.00 with retries`. Show an unknown total and any
priced subtotal. Separate measured counts from scenarios for cache writes, rate
thresholds and eligible retries. Reconcile estimates against recorded usage
after execution.

Pending work can move the estimate either way. After two failed local passes
returned unchanged findings on retry, Scout counted five requests and issued
three. In the other direction, [the dry branch](https://github.com/nidrissi/mathbox/blob/05e67a8fac4a7b38923e681ca62b1fdfb87d132e/math-scout/src/math_scout/workflow.py#L798-L887)
omits pending coverage rows from synthesis even when the eventual issue list
is empty. Include known scope and assignment fields in projections, then
recount the actual downstream payload before committing to a large call.

The following offline probe measures UTF-8 bytes in text blocks. It excludes
SDK framing and schemas. Run it from `math-scout/` in the development environment.

```python
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
sys.path.insert(0, "tests")
from test_workflow import Stub, run_dry_run, run_pipeline

def size(req):
    return sum(len(b.text.encode()) for b in req.blocks)

for n in (40, 80):
    with TemporaryDirectory() as d:
        p = Path(d) / "p.tex"
        body = "".join(rf"\section{{S{i}}}\begin{{theorem}}${i}={i}$\end{{theorem}}"
                       for i in range(10, 10 + n))
        p.write_text(r"\begin{document}" + body + r"\end{document}")
        stub = Stub()
        run_dry_run(stub, p)
        result = run_pipeline(stub, p, assume_yes=True)
        assert not result.failures and not result.issues
        context = sum(len(r.blocks[0].text.encode()) for r in stub.calls)
        print(n, len(stub.calls), context, size(stub.counts[-1]), size(stub.calls[-1]))
```

| Units | Calls | Repeated context bytes | Dry synthesis bytes | Simulated synthesis bytes |
|---:|---:|---:|---:|---:|
| 40 | 123 | 1,099,128 | 44,181 | 136,945 |
| 80 | 243 | 4,329,288 | 63,821 | 248,225 |

With one statement per section, doubling units nearly quadrupled repeated
context. A second offline probe used the 80-unit fixture. Across all
generation requests, text blocks totaled 7,270,469 bytes. Minifying just
the context and inventory JSON reduced this to 5,748,744 bytes. Factoring
out identical fields and encoding repeated values in reversible column
tables brought it to 3,737,560 bytes. Decoding recovered the original
JSON data. This measures bytes only. A model could struggle to follow the
compact representation.

Compare both encodings against the current requests on the same
manuscripts and settings. Track provider counts, cache use,
truncation, missed dependencies and independently confirmed defects.
Shorter identifiers alone leave quadratic growth. Then test
selective dependency retrieval with full context whenever dependencies are
unclear. Retain the full source for whole-paper and final passes. Reject a
change that drops evidence or misses consequential cross-section defects.

## Migration and acceptance

Introduce the commands alongside current syntax. In the next breaking
release, map `math-scout paper.tex` to `review` and `--dry-run` to offline
`plan`, even with `--yes`. Document the switch to `estimate --remote` for scripts
that need token estimates. Preserve historical directories. Include message roles
in the [revision key](https://github.com/nidrissi/mathbox/blob/05e67a8fac4a7b38923e681ca62b1fdfb87d132e/math-scout/src/math_scout/workflow.py#L619-L635)
as well as individual request fingerprints. List every invalidated pass in
the plan before asking for a new run.

Require offline tests with networking and credentials disabled, mixed-provider
resumes, forced interruptions, partial coverage and unknown pricing. Run the
same cases against the installed wheel and copied referee skill where
applicable. For prompt changes, compare real reviewed manuscripts with
permission. In particular, [Scout 0.6.0](https://github.com/nidrissi/mathbox/blob/05e67a8fac4a7b38923e681ca62b1fdfb87d132e/math-scout/CHANGELOG.md#L79-L85)
removed the preference for few findings and the
[shared protocol](../skills/referee/references/review-protocol.md#finding-discipline)
restored it. A [small native trial](revamp-evidence.md#finding-policy)
found the same four defects under both instructions and no issues on
the corrected note. Repeat on clean papers and papers with several
independent defects across providers.
Judge missed material defects, unsupported objections and reviewer time
before choosing either policy.
