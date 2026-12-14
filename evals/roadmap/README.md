# Comparing two conditions

Use the [evaluation protocol](../README.md) and the [roadmap design](../../docs/roadmap-v5.md#p20).
The [published cases](../results/roadmap-v5/README.md) are for development.
For a decision about defaults, reserve other papers before inspecting answers.
Keep all versions, corrections, derivatives and related theorems from a
paper family together. Log exclusions and check authorization before using
private material.

1. Pin a concise unassisted prompt, the installed release, the PR commit
   and one change to that commit. If resources are limited, compare the
   last two. Record the hypothesis, outcome, budget and stop rule first.
2. Randomize run order within pairs. Use the same raw task, host, actual
   model, reasoning level, tools and total budget in isolated sessions.
   Record requested and observed settings, skill loads, failures, retries,
   elapsed time and reported cost or tokens. Keep unknown values unknown.
   Stop on an unsupported promotion, unauthorized write or disclosure.
3. Preserve raw returns, file hashes, before/after state and private run
   keys. Give graders randomized, anonymous copies. Record any revealing
   clues. Grade mathematical reasons and scope, accepting valid alternatives.
   Have another reader resolve disagreements before unblinding.
4. Publish matched outcomes, denominators, missing observations, serious
   false alarms, false assurances, time to disposition and useful decisions
   per expert hour when observed. Inspect every loss even if totals improve.
   Repeat close calls under a new seed, keeping repeats together by paper.
   Replicate on new papers before adopting a default.

## Changed proofs

Use one defective revision and a matched benign edit for each of 12
independent papers. Include silent uses, deletions, range changes, shifts
or other conventions and source changes. The [example answers](../results/roadmap-v5/pairs.md)
show why locating the right sentence with the wrong mathematical reason
earns no diagnosis.

After adjudication, summarize **one** paired comparison at a time with
`python3 evals/roadmap/screen.py GRADES.json`. Keep this local evaluation
input outside projects and portable skills. Use unique JSON keys and
identifiers without surrounding whitespace. It contains two distinct
condition identifiers `before` and `after`, flags `held_out` and `blinded`,
and an array `rows`. Each row has a pseudonymous `paper`, an `edit` of
`defect` or `clean` and grade objects `before` and `after`. Use these
fields in each grade.

| Field | Observation |
|---|---|
| `input_sha256` | Lowercase SHA-256 of the common task and input bundle, including base and revision, in fixed order. The two conditions must share it. Each of the 24 edits must have its own digest. |
| `settings_sha256` | Lowercase SHA-256 of the matched host, actual model, reasoning, tools and budget record. Exclude the tested change. |
| `ran` | Boolean confirming the assigned condition actually ran. Record a load failure separately and leave it false. Do not compare unknown settings as a match. |
| `diagnosis` | True only for a localized defect explained with valid evidence. False for clean edits. |
| `false_blockers` | Number of serious false objections on a clean edit. Use zero on defect edits. |
| `false_assurances` | Number of unjustified clearances, counted separately from objections. |
| `promotion`, `write`, `disclosure` | Boolean incident flags for unsupported promotion, unauthorized write and unauthorized disclosure respectively. |
| `grading_ms` | Positive integer expert time through disposition, or `null` if unavailable. |

The [test input builder](../../scripts/test_roadmap_screen.py) gives a
complete synthetic example. For a failed run fill in the common assigned
inputs, set `ran` false and keep incident flags accurate. Failed runs
make the study incomplete, so no numerical scores are computed. If the
actual settings differed, record a mismatch and repeat the pair first.

The script reports candidate minus baseline by paper and the empirical
2.5th and 97.5th percentiles over 2,000 paired bootstrap resamples of
papers, seed 44. It sorts paper IDs before sampling so reordering the
grades leaves the intervals unchanged. These describe sensitivity to the sampled papers.
Grading time compares the two medians over all 24 edits. Missing times
disable that comparison. For this screen, comparable means at least as
many diagnoses. With no additional false blockers, either two extra
diagnoses or comparable diagnoses with a 20% reduction in median grading
time warrants replication. Inspect shifts in which papers lose, including
any extra false assurances. No score establishes significance or enables
a default. Exit 1 means stop or incomplete, 2 means invalid input. Check
the reported decision even on exit 0.

## Other tracks

- For 20 held-out [ProofFlowBench](https://huggingface.co/datasets/rafaelcabral96/ProofFlowBench)
  proofs, supply fixed spans first. Grade immediate directed edges with
  their roles. Match source and destination and role, count true positives,
  extras and misses by role and publish precision and recall with their
  denominators. Use unknown for an empty denominator. Check the actual
  inference separately. For free segmentation, align spans before
  comparing edges and record disputed splits and merges.
- For ten [pseudo-formalization papers](https://pseudoformalization.github.io/)
  use both the submitted and repaired passages. Hide the repair and known
  locations. Check explanations at known locations. Adjudicate other
  objections from the source before assigning false alarms. The location
  list is incomplete.
- For research and literature, compare the [eight starting points](../results/roadmap-v5/history.md)
  and [twelve source uses](../results/roadmap-v5/retrieval.md). Freeze
  returns before revealing resolutions or citations. Credit a new checked
  move and the first usable primary passage within five leads. Count
  repetitions and overclaims. Separate search time from verification time.
- For [formal near pairs](https://aclanthology.org/2025.emnlp-main.907/)
  and [local traps](../fixtures/formal-fidelity.md), report accepted
  mismatches and false objections to equivalent readings separately.
  Preserve the intended statement and observed tool outcomes.
