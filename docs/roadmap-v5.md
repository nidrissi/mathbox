# Mathbox | A research and development plan

13 December 2026  ·  Repository baseline `05e67a8`  ·  Open PR #43 at `863bf00`

[Repository](https://github.com/nidrissi/mathbox) · [Proposed revamp](https://github.com/nidrissi/mathbox/pull/43)

## Contents

- [01   Where Mathbox should go next](#p1)
- [02   What is already in Mathbox](#p2)
- [03   Long-running research agents](#p3)
- [04   Proof checking and paper review](#p4)
- [05   Finding results and inventing them](#p5)
- [06   A change a text comparison cannot settle](#p6)
- [07   Find a weaker sufficient comparison](#p7)
- [08   Turn an audit into a new lemma](#p8)
- [09   Trace the exact use of a result](#p9)
- [10   Make review easier to act on](#p10)
- [11   Choose the next mathematical move](#p11)
- [12   Discover better statements](#p12)
- [13   Search for a theorem you can use](#p13)
- [14   Make examples do mathematical work](#p14)
- [15   Bridge informal and formal arguments](#p15)
- [16   Lower the cost of using Mathbox](#p16)
- [17   The smallest useful record](#p17)
- [18   What survives without Lemma K?](#p18)
- [19   Three experiments to run](#p19)
- [20   How to tell whether Mathbox improved](#p20)
- [21   A sequence of small pull requests](#p21)
- [22   Repository and implementation](#p22)
- [23   Research agents and verification](#p23)
- [24   Review tools and theorem search](#p24)
- [25   Discovery and formal statements](#p25)
- [26   Formal tools and evaluation](#p26)

<a id="p1"></a>

## 01  Where Mathbox should go next

_Decision_

> Make Mathbox answer a question that comes up every time a proof changes. What did I actually need from this lemma, and what can I still prove without it?

A dependency list can tell you that three arguments cite a result. One needs its full strength. Another needs only a component. The third explains why it cannot be used. Meanwhile a fourth proof silently relies on it. This is the difference between finding references and helping a mathematician decide what to do.

### My first three investments

| Priority | What the researcher gets | First test |
|---|---|---|
| 1   Proof uses | A short explanation of the exact fact consumed at each important step, with source and destination passages. | Catch a deleted assumption and spare the unaffected proof. |
| 2   Research from failures | A smaller sufficient lemma, a pair of examples separating plausible repairs, or a reason to abandon a route. | Recover two distinct splitting criteria from one failed averaging argument. |
| 3   Theorem search | A shortlist of primary passages compared against the missing implication, including why tempting near matches fail. | Hide a known citation and its number. Can the agent recover the right result? |

### Why this order

The same disputed step can drive all three activities. An audit isolates the demand. Search can target it. A counterexample tells us exactly which extra property a repair must supply. The first experiment can deliver value with a few worked cases, one optional local helper and the existing skills.

> **Decision**  
> Keep the eleven skill names. Pilot the workflow in plain text before changing a ledger format, automating delegation or building a user interface. The most ambitious bet is that Mathbox can use failed proofs to discover better statements.

13 December 2026    /    nidrissi/mathbox    /    48 proposals, 3 reproducible exercises and 56 external sources. The recommendations are for the plug-in. No repository changes were made.

<a id="p2"></a>

## 02  What is already in Mathbox

_Repository review_

> I treated the open revamp as work already designed. Building a new project memory, a manuscript reviewer or a revision checklist would largely repeat it.

The published baseline is 4.6.0. I inspected main at 05e67a8 and the open PR #43 at 863bf00, including all eleven proposed skill contracts, selected references, helper code, evaluations and the migration guide. The proposal below can start on main. Items relying on PR features are identified separately. [M1](https://github.com/nidrissi/mathbox/tree/05e67a8fac4a7b38923e681ca62b1fdfb87d132e) [M2](https://github.com/nidrissi/mathbox/pull/43) [M3](https://github.com/nidrissi/mathbox/blob/863bf0046df9e108a9bcb232073958769c2584bc/docs/upgrade.md)

| Area | Already present or proposed in #43 | Next useful distinction |
|---|---|---|
| Research | A precise goal, alternative routes, first uncertain implication, discriminating checks and continued work after setbacks. [M5](https://github.com/nidrissi/mathbox/blob/863bf0046df9e108a9bcb232073958769c2584bc/skills/research-program/SKILL.md) [M11](https://github.com/nidrissi/mathbox/blob/863bf0046df9e108a9bcb232073958769c2584bc/skills/research-attempt/references/structural-moves.md) | Which distinct-looking routes make the same hidden assumption? Which question decides between them? |
| State | Claim revisions, pins and readiness. The PR adds exact proof inputs in v2 and evidence-specific handoffs. [M3](https://github.com/nidrissi/mathbox/blob/863bf0046df9e108a9bcb232073958769c2584bc/docs/upgrade.md) [M6](https://github.com/nidrissi/mathbox/blob/863bf0046df9e108a9bcb232073958769c2584bc/skills/research-state/scripts/research_state.py) | Which part of an input is used? What survives if a particular step is withdrawn? |
| Audit | The PR already traces implicit uses, proposed cuts, old defects, replies and a nearby control. [M7](https://github.com/nidrissi/mathbox/blob/863bf0046df9e108a9bcb232073958769c2584bc/skills/proof-audit/references/revision.md) | Make that reasoning inspectable across revisions and reusable in the next research attempt. |
| Referee | Five lanes, blind review boundaries and adjudication. The PR adds checked observations, receipts and reuse shared with Scout. [M9](https://github.com/nidrissi/mathbox/blob/863bf0046df9e108a9bcb232073958769c2584bc/skills/referee/scripts/review_artifacts.py) [M14](https://github.com/nidrissi/mathbox/blob/863bf0046df9e108a9bcb232073958769c2584bc/skills/referee/SKILL.md) | Does a final sentence overstate the checked objection? Can a reader reconstruct a shortened proof? |
| Sources and runs | Primary-source translation, a cache, bounded runners, manifests and explicit non-claims. [M12](https://github.com/nidrissi/mathbox/blob/863bf0046df9e108a9bcb232073958769c2584bc/skills/literature-check/SKILL.md) [M13](https://github.com/nidrissi/mathbox/blob/863bf0046df9e108a9bcb232073958769c2584bc/skills/computation-audit/SKILL.md) | Find the missing theorem or independently replay the smallest decisive mathematical witness. |

### What the evidence can support

The PR reports 15 of 32 raw tasks exercised, 21 catalog routing queries, sequential self-review for refereeing and no live automatic selection test. It reports 720,534 then 2,832,894 repeated context bytes at 40 then 80 units in a Scout simulation. Those synthetic measurements cannot predict cost or native plug-in usage. [M4](https://github.com/nidrissi/mathbox/blob/863bf0046df9e108a9bcb232073958769c2584bc/evals/results/revamp/README.md)

Reading guide    /    03–05 comparisons   ·   06–08 worked examples   ·   09–16 backlog   ·   17–21 implementation and tests   ·   22–26 references. Bracketed numbers link to primary sources.

<a id="p3"></a>

## 03  Long-running research agents

_Comparisons   /   1 of 3_

> SEEK-MATH is the closest architectural comparison. The distinctive opportunity for Mathbox is to follow a mathematical use across a paper, a failed route, a source and a computation.

| System | Mechanism worth studying | Decision for Mathbox |
|---|---|---|
| SEEK-MATH [01](https://arxiv.org/html/2612.16233v1) [02](https://github.com/EulerVertex-opensource/SEEK) | Separately versioned statements, assumptions, ideas and attempts. Narrow work assignments and a distinction between replacing a proof and changing a result. | Name a standing assumption once. Show every use of it. Keep exact evidence challenges even if a different proof establishes the result. |
| Euler [03](https://arxiv.org/html/2610.19864v1) and Ansatz [04](https://github.com/uclanlp/continual-graph-memory) | An exploration record coexists with accepted facts. Euler also selects context for a particular task. | Derive a disposable index of obstacles and ideas. Keep one authoritative state. Tell each worker what history it did and did not receive. |
| Pharos [05](https://github.com/frenzymath/Pharos) and siege [06](https://github.com/anthropics/claude-plugins-official/blob/main/plugins/math-proof/skills/siege/SKILL.md) | Pharos separates route planning from checked results. Anthropic’s siege narrows later rounds to the decisive missing step. | Try competing one-page moves before long attempts. Escalate only when the routes imply different tests. A large fixed worker budget is a poor default. |
| MathRSI [07](https://github.com/lisresearchgroup/math-rsi) and math-research [10](https://github.com/jmf-enigma/math-research/blob/main/README.md) | Domain verifiers and accumulated cases in one, structural simplification of a proof in the other. | Add a domain method only with a positive case, a near miss and a test. Measure simplification by obligations eliminated. |
| Recurrence [08](https://github.com/Recurrence-Poincare/Recurrence-Agent) and Argus [12](https://github.com/microsoft/ArgusAgent/blob/main/docs/research-mathematics.md) | Neighbouring conjectures and preservation of the original goal. | Ask for the final implication even after all named subgoals appear settled. A stronger lemma may be avoidable. |
| math-lab [09](https://github.com/Joe975/math-lab) and First Proof [11](https://github.com/1stproof/math-solve-skill-FP) | Blind and informed research, or checking at the level of individual proof vertices. | Prepare small, isolated work packets for separate terminals. Test whether removing route history helps discovery enough to justify extra work. |

### What I would leave behind

A controller that launches several provider CLIs would cost portability and obscure which material passed between agents. File exchange is sufficient for a first trial. SEEK-MATH gives two case studies. They establish feasibility in those settings, with no controlled estimate of how much the architecture helps a different project. [01](https://arxiv.org/html/2612.16233v1)

<a id="p4"></a>

## 04  Proof checking and paper review

_Comparisons   /   2 of 3_

> The useful unit of review is often one inference. The final judgment still needs the complete proof, its conventions and the actual scope of the paper.

| Source | What it contributes | Where to apply it |
|---|---|---|
| Pseudo-Formalization [13](https://arxiv.org/html/2605.20531v3) [14](https://pseudoformalization.github.io/) | Self-contained blocks with premises, conclusion and argument. Independent checks improved the reported precision and recall trade-off against a direct judge. | Use blocks selectively for disputed steps. Compare each translation with its source before reviewing it. Reopen the full text for adjudication. |
| OSVerify [15](https://github.com/OSVerify/OSVerify) [16](https://arxiv.org/abs/2610.18089) | A reviewer validates the precise wording of a proposed error before release. The objective accounts for scarce expert attention. | Bind the final serious objection to its reviewed wording. Keep the underlying issue open if the formulation overreaches. |
| Math Referee [17](https://mathreferee.dimensionreducers.ai/methodology/) and math-proof-review [18](https://github.com/XunZhiyang/math-proof-review) | One paper can contain both a used result and a deliberately excluded one. Step and constant tracking helps catch changes across proofs. | Classify a use of a particular result. Track one range, shift or uniformity constant all the way through a chain of arguments. |
| KnowTeX [22](https://github.com/ElifUskuplu/KnowTex) and proofgraph [23](https://ctan.org/pkg/proofgraph) | Explicit declarations, cross-references and inferred dependencies can coexist. KnowTeX distinguishes statement and proof edges. | Import candidate links with the extraction method. Never equate a citation cycle with a circular proof. Preserve direct edges even when transitively redundant. |
| papercheck [19](https://github.com/cgarryZA/papercheck), paperforge [20](https://github.com/roed-math/paperforge) and arXivpecker [21](https://github.com/MingchenXia/arXivpecker) | Audit records next to source, adjustable detail and version comparison. | Render a static local view of the missing step, its context and the objection. Keep explanatory expansions outside the manuscript. |
| SRI Lab [53](https://www.sri.inf.ethz.ch/blog/literature-mistakes) | Attack a statement with an admissible witness, validate the witness and distinguish the size of repair. | Separate a broken argument, a literally false assertion and an author’s likely intended restriction. Report mathematical impact separately. |

### A reason to resist a verdict button

On the arXiv experiment in [13](https://arxiv.org/html/2605.20531v3), even eight rollouts left roughly 40% of annotated errors uncaught. Other findings lacked matches in an incomplete reference set. Neither a quiet review nor a long list of flags measures reliability on its own. Mathbox needs its own error estimates.

<a id="p5"></a>

## 05  Finding results and inventing them

_Comparisons   /   3 of 3_

> Search for the missing implication in three places. Look first in the project’s own failures, then in the literature, then among examples that force a better formulation.

| Source | Mechanism | Design implication |
|---|---|---|
| TheoremSearch [25](https://arxiv.org/abs/2602.05216) [26](https://www.theoremsearch.com/docs) and Matlas [27](https://arxiv.org/abs/2604.17484) | The first indexes statement descriptions. Matlas unfolds dependencies to make statements more self-contained, with journals and textbooks complementing arXiv. | Generate a literal query and a version with definitions expanded. Keep the original quantifiers as a separate filter. Check the actual text. |
| TheoremGraph [28](https://arxiv.org/abs/2606.25363), MathAudit [31](https://mathaudit.org/) and Sundial [55](https://www.sundial.md/modules/math-research) | Statement links with extractor provenance, chains of external results and a practical multi-index skill. | Follow one cited result to the earlier lemma doing the work. Stop at a stated boundary. A graph match is a search lead. |
| Theorem Evolution Graphs [32](https://arxiv.org/abs/2611.19108) and MECA [33](https://arxiv.org/abs/2607.27709) | Changes to hypotheses and conclusions suggest new questions. A proposed mechanism disciplines the conjecture. | Recover two axes of variation across checked results. Predict one missing combination and the first likely obstruction. |
| Concept discovery [34](https://arxiv.org/html/2603.04528v3), TxGraffiti [36](https://arxiv.org/abs/2409.19379) and AutoGraphForge [35](https://arxiv.org/abs/2609.03478) | Proof failure can motivate a new concept. Keep informative bounds and feed counterexamples into the next round. | Ask what residual expression prevented a proof. Retain an invariant if it separates examples, improves a bound or enables a shorter derivation. |
| Equational Theories [37](https://arxiv.org/abs/2512.07087) and truth maintenance [38](https://www.dekleer.org/Publications/An%20Assumption-Based%20TMS.pdf) | Implications support systematic reuse of proofs and countermodels. One conclusion may have several minimal sets of sufficient assumptions. | Expose alternative sufficient inputs and what happens if one fails. Limit the calculation to the recorded proof graph. |
| MechAlign [40](https://arxiv.org/abs/2610.35269), SemantEq [41](https://arxiv.org/abs/2610.32919) and Palomar [45](https://palomar-registry.org/about.html) | The content of a formal statement depends on definitions. A valid proof can settle a different proposition. | Examine the elaborated statement and its definitions before paying for proof search. Track proof checking and fidelity separately. |

Method    /    Search across primary papers, documentation, repositories, evaluation data and adjacent classical work. I selected mechanisms that change a concrete decision. I read the linked materials at different depths, including abstracts for some recent proposals. The survey is selective. I did not run a competition between external systems.

<a id="p6"></a>

## 06  A change a text comparison cannot settle

_Worked example   /   1 of 3_

> I ran the PR’s preparation helper on three revisions of the same five-section TeX file. Two revisions had identical comparison flags and opposite mathematical consequences.

Let f and g be the arrows of two diagrams of finite-dimensional vector spaces on 0 → 1. Fix isomorphisms a₀ and a₁ at their two objects. A standing sentence assumes a₁ f = g a₀. A lemma asserts that the given maps identify the diagrams. Four later sections use or mention this information.

| Change to the comparison section | Unchanged units | Global context changed? | Whole-paper passes stale? |
|---|---|---|---|
| Remove the square and weaken the lemma to objectwise isomorphism. | 4 of 5 | Yes | Yes |
| Delete just the standing square, leaving the lemma as written. | 4 of 5 | No | Yes |
| Rephrase the standing sentence without changing it mathematically. | 4 of 5 | No | Yes |

In all three runs the helper required a context check before reuse. Its global index includes the preamble, title, abstracts and extracted statements. It does not include every sentence of surrounding prose. Whole-source changes still invalidate the whole-paper passes. I ran preparation only. The lexical comparison behaved as designed. I did not test a reviewer or the reuse decision. [M8](https://github.com/nidrissi/mathbox/blob/863bf0046df9e108a9bcb232073958769c2584bc/skills/referee/scripts/prepare_manuscript.py) [M9](https://github.com/nidrissi/mathbox/blob/863bf0046df9e108a9bcb232073958769c2584bc/skills/referee/scripts/review_artifacts.py)

### What a useful revision answer would say

| Unchanged unit | Relationship | After weakening the lemma |
|---|---|---|
| Images | Explicit reference | The rank argument loses the equation. Equal ranks can fail. |
| Kernels | Implicit use | The given map need not identify the two kernels. Check it separately. |
| Dimensions | Explicit reference | The isomorphism at object zero still suffices. Preserve this proof. |
| Aside | Comparison in prose | There is no dependency. Leave the scalar identity alone. |

> **Decision**  
> The one-dimensional example f = identity, g = 0, with both aᵢ identities, refutes both affected conclusions. Under the deletion-only revision it also refutes the unchanged lemma. Under the harmless rephrasing it is inadmissible.

Reproduce with run.py and source.tex. Only the original prepare_manuscript.py from 863bf00 was used, without the rest of the review package. Full contract digests therefore differ from an installation. Comparisons used the same helper throughout.

<a id="p7"></a>

## 07  Find a weaker sufficient comparison

_Worked example   /   2 of 3_

> Keep a₀ fixed. If the goal is to identify kernels, do we really need the specified a₁? The exact answer gives a better research task than repeatedly trying to prove the original square.

Write f from F₀ to F₁ and g from G₀ to G₁. Keep the finite-dimensional hypotheses and the two given vector-space isomorphisms. Consider the following conditions. Counts come from all ordered pairs of two-by-two matrices over the field with two elements, with both aᵢ fixed to the identity.

| ID | Condition | Pairs of 256 |
|---|---|---|
| S | The specified square commutes, a₁ f = g a₀. | 16 |
| K | The specified a₀ carries ker f onto ker g. | 64 |
| R | The two arrows have equal rank. | 118 |
| J | The specified a₀ carries ker f into ker g. | 133 |
| B | Some isomorphism b₁ satisfies b₁ f = g a₀. | 64 |

The script tests the conditions on each pair, including all six possible invertible b₁. Equality of counts alone would be insufficient. It finds that K, the conjunction of R and J, and B agree pointwise. It also returns witnesses to K without S, R without K and J without K.

### The general proof over a field

K implies J, and rank-nullity gives R since the source dimensions agree. Conversely, under R the two kernels have the same finite dimension. Thus J gives K. Any b₁ as in B gives K by invertibility.

Now assume K. Define b on the image of f by b(fx) = g(a₀x). The inclusion J makes b well-defined. Equality of the kernels makes b injective, and surjectivity of a₀ makes b onto the image of g. Choose complements of the two images. They have equal dimension since F₁ and G₁ are isomorphic. Extending b by any isomorphism of these complements gives B.

> **Decision**  
> The repair depends on the goal. For ranks, seek R alone. For kernels, J and R suffice. A prescribed natural transformation still needs S. There is no claim of a canonical choice of b₁, or of compatibility across bigger diagrams.

Reproduce with separate.py. The enumeration supplied examples. The proof supplies the generality. I derived this example for the report. The proposed workflow has yet to be benchmarked.

<a id="p8"></a>

## 08  Turn an audit into a new lemma

_Worked example   /   3 of 3_

> PR #43’s averaging example is a useful starting point because the original audit already works. Change the question from “is the argument valid?” to “which hypothesis is actually necessary?” [M4](https://github.com/nidrissi/mathbox/blob/863bf0046df9e108a9bcb232073958769c2584bc/evals/results/revamp/README.md) [M10](https://github.com/nidrissi/mathbox/blob/863bf0046df9e108a9bcb232073958769c2584bc/evals/fixtures/averaging-revision.json)

Let a finite group G act on a nonempty finite set X. Over a field k, write V = k[X], let c be the sum of its basis vectors, and write O₁, …, Oₘ for the orbits. All retractions below are G-equivariant. The standard average divides by the group order. Its failure leaves two different questions.

### 1    When does the constant line split?

A retraction onto kc is given by v ↦ ℓ(v)c for a G-invariant functional ℓ with ℓ(c) = 1. Such a functional has one value tᵢ on the basis vectors of each orbit. The equation is therefore ∑ᵢ |Oᵢ| tᵢ = 1. A solution exists precisely when at least one orbit size is nonzero in k.

### 2    When does the whole fixed space split?

The orbit sums form a basis of the fixed space. If some orbit size vanishes in k, every invariant functional kills its orbit sum. Composing a putative retraction with that coordinate of the fixed space gives a contradiction. Conversely, if every orbit size is invertible, averaging separately on each orbit gives a retraction. Thus every orbit must pass the test.

| Action in characteristic three | Average over G | Split kc | Split fixed space |
|---|---|---|---|
| S₃ on the two cosets of A₃ | Undefined | Yes | Yes |
| C₃ on a regular orbit | Undefined | No | No |
| C₃ on a point and a regular orbit | Undefined | Yes | No |

The third row is the discriminating case. The two transitive actions in the existing test cannot distinguish the two questions. A discovery evaluation should hold this row back, accept other valid separating examples and require the necessity argument.

> **Decision**  
> The research move is reusable. Identify what the failed construction must do, parameterize all admissible substitutes, and solve the resulting constraints. Send that task to research-attempt. Keep proof-audit’s original verdict intact.

This extension is an elementary derivation for the plan. No novelty is claimed. In particular, the rank-nullity calculation in the fixture remains independent of the splitting issue.

<a id="p9"></a>

## 09  Trace the exact use of a result

_A   /   proof-audit and research-state_

First = pilot now   /   Next = follow-up   /   Bet = research experiment  
S = up to 2 days   /   M = 3–7 days   /   L = 2+ weeks for an initial prototype

> A changed lemma should produce a short list of decisions, each backed by a passage. Start with two or three important uses selected by the researcher. [M7](https://github.com/nidrissi/mathbox/blob/863bf0046df9e108a9bcb232073958769c2584bc/skills/proof-audit/references/revision.md) [17](https://mathreferee.dimensionreducers.ai/methodology/) [18](https://github.com/XunZhiyang/math-proof-review) [22](https://github.com/ElifUskuplu/KnowTex)

### A1  Two passages per disputed step

**First · S**  
Place the supplier’s exact conclusion beside the consumer’s required inference. Write the substitution and missing implication. Attach one locator on each side.

**Test**  
In the diagram exercise, distinguish the equality needed for ranks from the component needed for dimensions.

### A2  Check standing assumptions

**First · S**  
Read the prose governing the disputed passage, including “throughout” and “until the end of this section”. Track its scope and exceptions.

**Test**  
Find the deleted square when the lemma text is unchanged. Ignore the harmless rephrasing.

### A3  Find missing and spurious links

**Next · M**  
Compare explicit references, optional KnowTeX edges, human annotations and ledger dependencies. Label background, excluded, conditional and mathematical uses separately.

**Test**  
Surface the unlabelled kernel argument and the irrelevant aside. Never add an inferred link to the ledger.

### A4  Track quantities end to end

**Next · M**  
Trace a named bound, grading shift, coefficient condition or quantifier through successive substitutions. Mark the first unjustified transition.

**Test**  
Catch a switch from a bound depending on arity to one uniform in arity, with a valid uniform control.

### A5  Preserve identity through revision

**Next · M**  
Propose matches by explicit label, stable project ID and a nearby source anchor. Report splits and merges. Keep the old and new hashes visible. [29](https://stacks.math.columbia.edu/tags)

**Test**  
A renamed and moved lemma can be found. Two identical unlabeled copies require disambiguation.

### A6  Calculate alternative sufficient inputs

**Bet · L**  
For each recorded proof, compute the named unresolved assumptions it would need. Combine alternative proofs only at the claim they actually establish. [38](https://www.dekleer.org/Publications/An%20Assumption-Based%20TMS.pdf)

**Test**  
Withdraw one premise in a diamond-shaped test. Show both the failed proof and the unaffected alternative.

> **Decision**  
> Start in prose. Make persistence optional for disputed and reused steps only. If the record costs more to verify than rereading the step, shorten it.

<a id="p10"></a>

## 10  Make review easier to act on

_B   /   referee, proofread-math and manuscript-integrate_

First = pilot now   /   Next = follow-up   /   Bet = research experiment  
S = up to 2 days   /   M = 3–7 days   /   L = 2+ weeks for an initial prototype

> Preserve all five review dimensions. Improve the evidence a reviewer sees and the precision of the author’s final decision. [M14](https://github.com/nidrissi/mathbox/blob/863bf0046df9e108a9bcb232073958769c2584bc/skills/referee/SKILL.md) [13](https://arxiv.org/html/2605.20531v3) [15](https://github.com/OSVerify/OSVerify) [20](https://github.com/roed-math/paperforge) [21](https://github.com/MingchenXia/arXivpecker)

### B1  Read a shortened proof in order

**First · S**  
Give a first reader the manuscript up to the disputed sentence, hiding project notes and later explanations. Ask for a reconstruction. A full reader checks the first obstacle.

**Test**  
Separate a missing definition, a useful forward pointer and a genuine logical gap on paired passages.

### B2  Check a difficult inference in isolation

**Next · M**  
Restate a risky step as premises, conclusion and argument. A second reader first tests faithfulness in both directions, then checks the inference against the source.

**Test**  
Reject a block where the translator silently adds a finite-type hypothesis. Leave the source verdict open.

### B3  Preserve the force of an objection

**First · S**  
For each serious concern retain a release-ready sentence and the evidence it depends on. Compare stronger final wording with the adjudicated finding.

**Test**  
Flag “the theorem is false” when only this proof failed. Allow a verified witness to justify the stronger claim.

### B4  Separate severity from repair effort

**Next · S**  
Give the impact on the main conclusion and an independent estimate of the repair. Identify a single upstream repair covering several downstream objections.

**Test**  
A catastrophic but one-symbol sign error and a long optional clarification receive distinct priorities.

### B5  Recover the omitted argument

**Next · M**  
Match a cut passage to the exact fact the shortened proof must now supply. Offer an expandable old derivation or a one-sentence bridge, with its own audit status.

**Test**  
A valid citation replacement passes. An omitted comparison map and a missing hypothesis stay visible.

### B6  Guard a mathematically neutral edit

**Next · M**  
After authorized prose edits, compare math tokens, resolved macro definitions, labels and local bindings. Escalate semantic differences for review. Avoid stylistic churn.

**Test**  
A spacing change passes. A changed macro in the preamble triggers inspection even if the displayed source is untouched.

> **Decision**  
> A prefix-only reader measures readability. Full-source review decides validity. A blinded worker who saw an earlier objection must disclose that exposure.

<a id="p11"></a>

## 11  Choose the next mathematical move

_C   /   research-program and research-retrospective_

First = pilot now   /   Next = follow-up   /   Bet = research experiment  
S = up to 2 days   /   M = 3–7 days   /   L = 2+ weeks for an initial prototype

> The current portfolio already asks for different routes and a decisive test. Improve what the agent does with its alternatives, especially after several sessions. [M5](https://github.com/nidrissi/mathbox/blob/863bf0046df9e108a9bcb232073958769c2584bc/skills/research-program/SKILL.md) [M6](https://github.com/nidrissi/mathbox/blob/863bf0046df9e108a9bcb232073958769c2584bc/skills/research-state/scripts/research_state.py) [03](https://arxiv.org/html/2610.19864v1) [05](https://github.com/frenzymath/Pharos) [06](https://github.com/anthropics/claude-plugins-official/blob/main/plugins/math-proof/skills/siege/SKILL.md)

### C1  Compare predictions before exploring

**First · S**  
Ask each serious route what the same small example should show. Pick the cheapest test on which the predictions differ. Preserve unknowns instead of filling them in.

**Test**  
The mixed orbit in the averaging exercise distinguishes the competing claims. No transitive action separates the two splitting criteria.

### C2  Detect a shared bottleneck

**Next · M**  
Link attempts by the exact mathematical implication where they stalled, even when their vocabulary differs. Show a proposed match and a reason it may be wrong.

**Test**  
Group two proofs requiring the same natural splitting. Keep an objectwise splitting route distinct.

### C3  Revisit a route when its obstacle changes

**Next · M**  
Attach a concrete wake-up condition to a deferred continuation, such as a missing lemma in a new coefficient range. On the next read, list matches with the relevant evidence.

**Test**  
A rational result must not awaken a mod-p route unless a verified transfer is available. Never reopen automatically.

### C4  Verify the last implication first

**First · S**  
Before investing in joint subgoals, assume them temporarily and derive the original target with all parameters instantiated. Identify any remaining bridge. [12](https://github.com/microsoft/ArgusAgent/blob/main/docs/research-mathematics.md)

**Test**  
Reject a plan whose leaves give a pointwise comparison but whose target requires a map of diagrams.

### C5  Estimate the marginal value of a route

**Next · M**  
Alongside the existing score, show what remains unreachable if the route is skipped and what its competitor already covers. Explain sensitivity to a changed cost estimate.

**Test**  
Prefer an independent test to a third proof of an already supported side lemma when that proof unlocks nothing.

### C6  Learn from historical decision points

**Bet · L**  
Freeze a pre-breakthrough checkpoint. Ask for the next move without future notes. Compare with the later successful argument and allow an unanticipated correct alternative. [09](https://github.com/Joe975/math-lab)

**Test**  
Beat the current portfolio on expert-accepted new moves at equal cost. Keep a chronological leakage log.

> **Decision**  
> Count a checked reduction or a reusable obstruction as progress. Rephrasing a stalled route with a different name earns no credit.

<a id="p12"></a>

## 12  Discover better statements

_D   /   research-attempt and research-program_

First = pilot now   /   Next = follow-up   /   Bet = research experiment  
S = up to 2 days   /   M = 3–7 days   /   L = 2+ weeks for an initial prototype

> These experiments go beyond auditing. Give the agent an explicit search space and require a proof, counterexample or useful reduction before promoting anything. [08](https://github.com/Recurrence-Poincare/Recurrence-Agent) [32](https://arxiv.org/abs/2611.19108) [33](https://arxiv.org/abs/2607.27709) [34](https://arxiv.org/html/2603.04528v3) [35](https://arxiv.org/abs/2609.03478)

### D1  Work backward from the actual demand

**First · S**  
Replace a blocked intermediate lemma by two weaker candidates. Prove which would still suffice. Give an example separating the weaker condition from the original one.

**Test**  
Find a completion with a different b₁ while keeping a₀ fixed. Preserve the original goal if it specifies a₁.

### D2  Organize nearby conjectures by implication

**Next · M**  
Vary one hypothesis or conclusion at a time. Label proved arrows, failed implications with witnesses and open comparisons. Propagate only along checked arrows. [37](https://arxiv.org/abs/2512.07087)

**Test**  
From P implying Q, use a witness to failure of Q to rule out P on the same object. Never reverse the implication.

### D3  Invent an invariant from a failed proof

**Bet · L**  
Isolate the obstruction term, track how it changes under choices and propose a quotient or invariant. Seek examples indistinguishable by the old data and separated by the new quantity.

**Test**  
Recover an orbit-size obstruction. Reject a proposed invariant that changes under relabelling.

### D4  Predict the missing theorem in a family

**Bet · L**  
Build a small table from four to six checked results, with axes such as coefficients and equivariance. For an empty cell state why the known proof fails, then try one repair or falsifier.

**Test**  
A useful proposal identifies a precise new obstruction or extension. An empty cell supplies no novelty evidence.

### D5  Transfer a construction across fields

**Bet · L**  
Retrieve a proof with the same intermediate obstruction in a different setting. Translate objects, operations, exceptions and one decisive proof step. Require a commuting comparison or a counterexample.

**Test**  
A transfer from rational averaging to positive characteristic must locate the exact denominator or supply a substitute.

### D6  Search for structural simplification

**Next · M**  
On an explicit research request, compare a proposed replacement with the original proof by independent inputs eliminated, remaining hypotheses and clarity. [10](https://github.com/jmf-enigma/math-research/blob/main/README.md)

**Test**  
A shorter derivation hiding a stronger outside theorem is flagged. A proof that removes an unnecessary naturality requirement can win.

> **Decision**  
> Preserve each new conjecture as a separate target. Calling a sufficient condition “weakest” requires a specified comparison class and a necessity proof.

<a id="p13"></a>

## 13  Search for a theorem you can use

_E   /   literature-check_

First = pilot now   /   Next = follow-up   /   Bet = research experiment  
S = up to 2 days   /   M = 3–7 days   /   L = 2+ weeks for an initial prototype

> The existing contract is strong once a source has been identified. Improve candidate discovery, disqualification and reuse without weakening the final primary-source check. [M12](https://github.com/nidrissi/mathbox/blob/863bf0046df9e108a9bcb232073958769c2584bc/skills/literature-check/SKILL.md) [25](https://arxiv.org/abs/2602.05216) [26](https://www.theoremsearch.com/docs) [27](https://arxiv.org/abs/2604.17484) [55](https://www.sundial.md/modules/math-research)

### E1  Search by the missing arrow

**First · S**  
Generate three short queries from A1. Use the exact statement, its expanded definitions and the proof mechanism. Send only public or sanitized text to allowed services. Offer copyable queries offline.

**Test**  
Recover the target from one query even when familiar notation is withheld. Record which wording worked.

### E2  Show the closest wrong theorem

**First · S**  
For the strongest candidates, compare hypotheses, output, naturality and range side by side. State one missing bridge per near miss. Keep the primary locator.

**Test**  
A theorem over a characteristic-zero field cannot discharge a modular assertion just because the objects match.

### E3  Search locally before repeating a review

**Next · M**  
Derive a small index from authorized source records, rejected candidates and aliases. Store the application that failed, the version and the exact reason. Match by claim and setting.

**Test**  
A source rejected for torsion coefficients resurfaces for rational coefficients. The old negative assessment remains intact.

### E4  Find where an argument originated

**Next · M**  
Search for an unusual sequence of proof moves, including earlier versions and sources cited by the strongest match. Distinguish statement priority, method priority and a routine corollary.

**Test**  
Identify a borrowed intermediate construction in a paper with a different main theorem. Similarity alone warrants no accusation.

### E5  Check for consequential source changes

**Next · M**  
On request compare a cached version with an authorized newer one. Use publisher correction metadata as a lead. Compare the actual theorem, conventions and proof. [30](https://www.crossref.org/services/crossmark/)

**Test**  
Renumbering alone preserves the text comparison. A new compactness assumption identifies affected uses. Never silently replace the pin.

### E6  Trace an external proof across papers

**Bet · L**  
Starting at one load-bearing source, follow only the exact outsourced implications. Stop at an agreed foundation, inaccessible text or a resource bound. [28](https://arxiv.org/abs/2606.25363) [31](https://mathaudit.org/)

**Test**  
Show which dependency is assumed and which was checked. Detect a citation loop without concluding that no proof exists.

> **Decision**  
> Pilot E1 and E2 by hand. Implement a network adapter only after measuring retrieval on known targets. A local manuscript can stay private even if public search is available.

<a id="p14"></a>

## 14  Make examples do mathematical work

_F   /   computation-audit and research-attempt_

First = pilot now   /   Next = follow-up   /   Bet = research experiment  
S = up to 2 days   /   M = 3–7 days   /   L = 2+ weeks for an initial prototype

> Ask for a small mathematical object that another implementation can inspect. Computation already has a provenance record in Mathbox. Add evidence about the mathematical assertion itself. [M13](https://github.com/nidrissi/mathbox/blob/863bf0046df9e108a9bcb232073958769c2584bc/skills/computation-audit/SKILL.md) [35](https://arxiv.org/abs/2609.03478) [36](https://arxiv.org/abs/2409.19379) [47](https://arxiv.org/abs/2604.13514)

### F1  Replay a homology witness

**Next · M**  
Export adjacent differentials, ordered bases, field, degree, cycle and separating cocycle. Use a small independent checker before considering a Lean backend. [M16](https://github.com/nidrissi/uconf#chain-complexes-and-homology-homologypy)

**Test**  
Reject an omitted incoming map, an incoherent basis and a boundary masquerading as a nonzero cycle. See the kit.

### F2  Certify rank in both directions

**Next · M**  
Give a nonsingular minor of size r and a factorization of the matrix through a space of dimension r. Verify the minor and the product in the declared field.

**Test**  
A lower-bound certificate alone cannot certify rank equality. Include zero rank and a change of characteristic.

### F3  Shrink a counterexample safely

**Next · M**  
Propose smaller objects by domain-specific operations, such as deleting an orbit or quotienting a presentation. After each move recheck every hypothesis and the failed conclusion.

**Test**  
Keep a larger witness if the smaller object loses admissibility. Report the search order and untested moves.

### F4  Maintain a bank of separating examples

**Bet · L**  
Store a generator, checked invariants, restrictions and failed implications. Pick the next example that splits the most live predictions per unit cost. Reserve unseen families for evaluation.

**Test**  
Recover more distinct failed implications per hour than increasing the size bound alone. Recheck every reused witness.

### F5  Translate Koszul signs explicitly

**Next · M**  
For declared homogeneous variables, retain integer degrees and compute a mod-two polynomial for each sign from the crossings. Show a distinguishing parity assignment when possible. [49](https://pages.uoregon.edu/apolish/ainf-signs.pdf)

**Test**  
Find a relative sign error away from characteristic two. Also catch a shift by two invisible to sign parity.

### F6  Attack the enumeration itself

**Bet · L**  
Search for objects satisfying the mathematical definition but missing from the iterator. Use a second construction or a tiny inverse map, and compare orbits with stabilizers restored.

**Test**  
Find the missing fixed point in a sample whose implementation falsely assumes a free action. State the finite scope.

> **Decision**  
> Prefer artifacts a reader can check without the original search engine. The checker still needs independent confirmation that its inputs describe the intended mathematical object.

<a id="p15"></a>

## 15  Bridge informal and formal arguments

_G   /   proof-audit and optional formal tools_

First = pilot now   /   Next = follow-up   /   Bet = research experiment  
S = up to 2 days   /   M = 3–7 days   /   L = 2+ weeks for an initial prototype

> Keep Lean optional. The most consequential question is often whether the checked statement means what the manuscript claims. [40](https://arxiv.org/abs/2610.35269) [41](https://arxiv.org/abs/2610.32919) [42](https://github.com/google-deepmind/formal-conjectures/blob/main/STATEMENTS.md) [43](https://arxiv.org/abs/2601.22554) [44](https://github.com/vltanh/formalize-math-paper) [45](https://palomar-registry.org/about.html)

### G1  Freeze the intended statement first

**Next · S**  
Before proving anything, compare the source theorem with the elaborated target, binders, instances and exceptional cases. Record mismatches and the reviewer’s reading.

**Test**  
Distinguish a true statement with a hidden stronger assumption from the submitted proposition.

### G2  Follow definitions inside the formal statement

**Bet · L**  
Unfold project definitions and structure fields reached from the type to an explicit library boundary. Display hidden restrictions. Compute proof dependencies separately. [40](https://arxiv.org/abs/2610.35269)

**Test**  
An assumption buried inside a bundled object is visible even when absent from the top-level theorem text.

### G3  Test vacuity and totalized operations

**Next · M**  
Try to instantiate the premises at the intended boundary. Inspect empty types, out-of-range indices, division by zero and coerced subtraction. Seek a separating interpretation. [41](https://arxiv.org/abs/2610.32919) [42](https://github.com/google-deepmind/formal-conjectures/blob/main/STATEMENTS.md)

**Test**  
Flag an impossible antecedent and truncated natural subtraction. Do not accept an arbitrary proof of an iff as translation fidelity.

### G4  Distinguish conclusion from proof route

**Next · M**  
Match informal steps with formal declarations and classify as same route, different proof, assumption or unverified. Accept optional blueprint imports. [43](https://arxiv.org/abs/2601.22554) [44](https://github.com/vltanh/formalize-math-paper)

**Test**  
A formal proof bypassing Lemma K settles the formal result. The manuscript’s use of K remains unaudited.

### G5  Expose the formal trust boundary

**Next · M**  
Collect the exact target, project version, axiom dependencies, trusted inputs and observed build, replay or Comparator outcomes. Display unavailable checks as unknown. [45](https://palomar-registry.org/about.html) [46](https://github.com/leanprover/comparator)

**Test**  
A proof conditional on a named outside theorem stays conditional even with successful replay. Report target scope separately.

### G6  Check one diagram at a time

**Bet · L**  
Take an approved table of objects, arrows, degrees and relations. Check path types and explicitly authorized rewrites. Ask separately for equality, homotopy or higher coherence. [48](https://drops.dagstuhl.de/entities/document/10.4230/LIPIcs.CSL.2024.38)

**Test**  
Identify a reversed arrow and a well-typed square missing its homotopy. A type match alone proves no commutation.

> **Decision**  
> Start with one difficult statement or a finite certificate. When the missing background dominates the cost, publish an honest list of assumed inputs and continue the informal work.

<a id="p16"></a>

## 16  Lower the cost of using Mathbox

_H   /   collaboration and daily use_

First = pilot now   /   Next = follow-up   /   Bet = research experiment  
S = up to 2 days   /   M = 3–7 days   /   L = 2+ weeks for an initial prototype

> A collaborator should be able to review one decision without learning the entire ledger. A second model should be able to work independently without receiving every earlier verdict. [03](https://arxiv.org/html/2610.19864v1) [09](https://github.com/Joe975/math-lab) [20](https://github.com/roed-math/paperforge) [50](https://arxiv.org/abs/2602.12670) [51](https://arxiv.org/abs/2608.11888) [54](https://arxiv.org/html/2605.06651v1)

### H1  Give three terminals separate assignments

**First · S**  
Write one common target and three disjoint tasks, each with authorized inputs and a private return path. Use the existing single-writer reconciliation. No provider invokes another.

**Test**  
One worker seeks a proof, one a countermodel and one a weaker sufficient input. A late answer retains its original base.

### H2  Prepare a context inventory

**Next · M**  
List mandatory definitions, selected earlier arguments and deliberately withheld history. Let a worker request a missing source. Track the actual material delivered.

**Test**  
On a long proof detect an omitted convention. Show savings in repeated bytes only alongside unchanged coverage and error detection.

### H3  Offer a local read-only review page

**Next · M**  
Generate a static view of a disputed step with source snippets, a switch to hide verdicts, the dependency path and links to evidence. No server or remote assets.

**Test**  
A collaborator finds the decisive line and original version faster than with the plain report. Imported markup is escaped.

### H4  Ask one consequential question

**Next · S**  
When two readings remain, show how each affects one example or proof obligation. Ask only if sources cannot resolve the difference. Keep working on the common part.

**Test**  
A researcher can choose objectwise versus natural comparison from a concrete distinction. Routine choices produce no interruption.

### H5  Package a successful local method

**Next · M**  
Let research-init point to a project convention, one worked success, one near miss and an existing checker. Load only when needed. Keep local data separate from portable instructions. [07](https://github.com/lisresearchgroup/math-rsi)

**Test**  
An operad project uses its suspension convention. An unrelated project sees no extra procedure or accidental command execution.

### H6  Test the shortest useful interaction

**First · S**  
Compare a concise, task-specific response with the full workflow on easy controls. Record answer correctness, unauthorized writes, user reading time and escalation when evidence conflicts.

**Test**  
Keep a one-paragraph answer for a clean narrow question. Uncertainty, missing proof or stale evidence still triggers the full check.

> **Decision**  
> Additional agents, a visual interface and extra context all have a cost. Keep each only if it changes a decision, improves comprehension or saves measured work.

<a id="p17"></a>

## 17  The smallest useful record

_Implementation   /   1 of 5_

> Start with a pair of source passages in an answer. Reuse the same information when an audit becomes a research task or a literature query.

### Example for the rank argument on page 6

| Field | Example content for the weakened revision |
|---|---|
| Source identity | Manuscript revision, statement label compare, Comparison section. Copy the statement span and its digest when available. |
| Use identity | Images, the proof line invoking the comparison. Record this separately from the cited statement. Capture the governing prose as a third input. |
| What is given | At each object there is a specified linear isomorphism. No compatibility with f and g is supplied. |
| What is used | The submitted proof uses g = a₁ f a₀⁻¹. Its goal is equality of ranks. These are distinct obligations. |
| Evidence and role | Direct reference. The inference fails. The identity and zero maps on k refute rank equality under the revised hypotheses. |
| Next task | If only ranks matter, seek a comparison using any invertible maps. If the theorem fixes a₀, send the kernel criterion to research-attempt. |

### Data flow through the actual packages

Start in skills/proof-audit/references/revision.md. Keep the ordinary verdict and add this detail only for consequential steps. An optional results file belongs beside the authorized audit, outside .mathbox/. With the skill installed alone, a Markdown table is enough. For a question without write authorization, keep it in the reply.

For a prepared review, join by existing source digests, locators, unit IDs and concern IDs. Treat exact quotes as anchors. A separate reader can suggest candidate uses from full-source.tex and context.json. Keep it out of immutable snapshots. Never infer proof from text matching, rewrite a receipt or certify an unchecked scope. [M8](https://github.com/nidrissi/mathbox/blob/863bf0046df9e108a9bcb232073958769c2584bc/skills/referee/scripts/prepare_manuscript.py) [M9](https://github.com/nidrissi/mathbox/blob/863bf0046df9e108a9bcb232073958769c2584bc/skills/referee/scripts/review_artifacts.py)

In research-state, read the checked projection and exact evidence IDs when present. A missing ledger is unexceptional. An extracted link remains a lead until reviewed and separately recorded under the existing rules. Never silently upgrade an old projection. [M3](https://github.com/nidrissi/mathbox/blob/863bf0046df9e108a9bcb232073958769c2584bc/docs/upgrade.md) [M6](https://github.com/nidrissi/mathbox/blob/863bf0046df9e108a9bcb232073958769c2584bc/skills/research-state/scripts/research_state.py)

> **Decision**  
> If this needs an import between two skill directories to work, simplify it. Each package must still run alone. Share a documented example and test fixtures before committing to a common file format. [M15](https://github.com/nidrissi/mathbox/blob/05e67a8fac4a7b38923e681ca62b1fdfb87d132e/AGENTS.md)

<a id="p18"></a>

## 18  What survives without Lemma K?

_Implementation   /   2 of 5_

> A dependency graph can exaggerate the damage when a result has several proofs. Conversely, a valid alternative proof can hide the fact that the submitted argument is broken.

The proposed v2 implementation’s support_graph deliberately unions active proof paths for navigation. next_routes scores a ready route using (gain + reach) / cost, with reach counting downstream claims. The code distinguishes this from actual required inputs. Build a separate read-only explanation for one goal. Preserve the existing ranking as a baseline. [M6](https://github.com/nidrissi/mathbox/blob/863bf0046df9e108a9bcb232073958769c2584bc/skills/research-state/scripts/research_state.py)

### A calculation the researcher can inspect

Suppose T requires H in every argument. Proof P uses A and K. Proof Q uses B. The unresolved components are H, A, K and B. Assume for this illustration that each would suffice in its specified role, and all the connecting implications have been checked conditionally.

| Question | Answer for T | What remains true of P |
|---|---|---|
| Which inputs could suffice? | Either {H, A, K} or {H, B}. | P uses K, even if Q is shorter. |
| K is unavailable. What now? | Only the recorded route via H and B survives. | Its current proof no longer supplies T. |
| H is unavailable. What now? | Neither recorded route remains usable. | Removing K would not fix it. |
| Which losses block all paths? | Minimal sets are {H}, {A, B} and {K, B}. | T may still admit another proof. |

### Prototype the calculation on a small graph

Traverse proof alternatives from the goal. For simultaneous prerequisites form unions of one sufficient set per prerequisite. For alternative proofs collect the families. Drop strict supersets for the minimal-set view while retaining the original proof identifiers for inspection. Respect exact evidence requirements. An alternate proof of the same input does not silently replace an explicitly pinned one. [38](https://www.dekleer.org/Publications/An%20Assumption-Based%20TMS.pdf)

Reject cycles or unresolved identities. Report unavailable evidence distinctly from a mathematical counterexample. Bound the number of enumerated sets and label a truncated result incomplete. Never infer necessity in mathematics from necessity among the listed proofs.

> **Decision**  
> Falsification test    /    Generate small acyclic examples and enumerate every subset of enabled inputs independently. Compare the predicted available proofs with the exhaustive truth table, including dominated paths and two proofs of the same intermediate claim.

<a id="p19"></a>

## 19  Three experiments to run

_Implementation   /   3 of 5_

> These are higher-risk bets. Run them with materials you can already inspect. Each should yield a publishable argument, a reproducible obstruction or a reason to stop investing.

### 1    Blind versus informed research

Choose six frozen project states with a known later resolution and two genuinely open ones. Keep future commits, filenames revealing the solution and prior verdicts out of the blind copy. Give both arms the same definitions and required evidence. Only the informed arm gets the unsuccessful approaches. Ask each for one decisive new move and a falsifier. [09](https://github.com/Joe975/math-lab) [39](https://arxiv.org/abs/2602.16793)

Use separate Codex, Claude Code or Antigravity terminals when useful. Hand each an explicit file list and return location. One writer reconciles proposed changes after the returns are frozen. Check whether a third reader finds anything verified that the first two missed. A fresh context cannot remove model training exposure.

### 2    Literature retrieval against near misses

From public papers choose twelve actual uses, including at least four close mismatches. Hide the citation and surrounding identifying prose. Compare the present search, theorem-level retrieval and a union reranked by exact conditions. Permit a manually pasted result if services are unavailable. No confidential theorem text leaves the project by default. [25](https://arxiv.org/abs/2602.05216) [26](https://www.theoremsearch.com/docs) [27](https://arxiv.org/abs/2604.17484)

Score recovery of a usable primary passage within five leads, time to verification and the number of unsupported applications accepted. A different valid primary result earns credit. Unavailable text stays unresolved. Stop adding search engines when new hits cost more expert time than they save.

### 3    Replayable computations for uconf

Begin with the existing Surjection(2, QQ) example and compute_chain_complex and homology_basis. Export the actual basis ordering, relevant adjacent maps and a cycle. For a cocycle ℓ and cycle z, check dᵢ z = 0, ℓ dᵢ₊₁ = 0 and ℓ(z) = 1. Then z cannot be a boundary. Over the rationals use exact fractions. Check the model construction separately. [M16](https://github.com/nidrissi/uconf#chain-complexes-and-homology-homologypy) [47](https://arxiv.org/abs/2604.13514)

I tested the principle on a hand-built complex over the field with three elements. The kit’s independent arithmetic check accepted one witness and rejected eight corruptions. It has no Sage integration. Missing adjacent data is an error, even if zero-padding would make the equations hold.

> **Decision**  
> Keep a successful run distinct from the mathematical inference. One verified class gives a lower bound for one complex. A dimension formula needs matching upper bounds, and a family theorem still needs its uniform argument.

<a id="p20"></a>

## 20  How to tell whether Mathbox improved

_Implementation   /   4 of 5_

> The primary outcome is useful mathematical decisions per hour of expert attention. Count serious false alarms and false assurances separately so the ratio cannot reward an indiscriminate reviewer.

### Compare on the same tasks

For development, start with the supplied examples and the PR’s existing defect and clean controls. For a decision about defaults, use a held-out set from other papers. Compare a concise unassisted prompt, the installed release, the pinned PR and one experimental change at a time. If resources are limited, prioritize the PR versus the single change.

Keep the model, host, reasoning settings, task inputs, tools and total budget matched within each pair. Randomize the order, isolate workspaces, save raw results, blind the grader to condition, and repeat close results. Log elapsed time and tokens or cost where actually observable. Track model selection and failures to load separately.

| Track | Starter set | Decision metric |
|---|---|---|
| Changed proofs | 12 independent edits plus 12 matched benign edits, with implicit use, removal, range, convention and source drift. | Correctly localized defect with valid explanation. Also count false blockers per clean edit. |
| Proof graphs | Start with 20 held-out ProofFlowBench proofs. Supply fixed node spans first, then test free segmentation. [24](https://huggingface.co/datasets/rafaelcabral96/ProofFlowBench) | Direct-edge precision and recall by role. Separately assess the mathematical obligation. |
| Research errors | Sample 10 papers from the 100 in [14](https://pseudoformalization.github.io/) and their repaired passages. Treat the 109 known locations across the full set as incomplete labels. | Blindly grade explanations at known locations. Adjudicate unmatched objections. Record minutes to disposition. |
| Discovery and search | The eight project states and twelve source tests on page 19. Keep each paper family in one split. | New checked move, false promotion, rank of first useful passage and time to check it. |
| Formal fidelity | Start with nearby pairs in [56](https://aclanthology.org/2025.emnlp-main.907/) plus local traps involving vacuity, coercions and missing structure. | Count accepted mismatches separately from false objections to equivalent formulations. |

### Proposed pilot decision rule

Stop for any new unsupported promotion, unauthorized write or disclosure. For the 12 defective and 12 benign revisions, look for at least two extra correct diagnoses with no increase in false blockers, or comparable diagnoses with at least 20% less median grading time. Inspect all losses. These screening thresholds do not establish statistical significance. Replicate on new papers before making a default.

The evaluation design draws on [13](https://arxiv.org/html/2605.20531v3) [16](https://arxiv.org/abs/2610.18089) [50](https://arxiv.org/abs/2602.12670) [51](https://arxiv.org/abs/2608.11888) [52](https://arxiv.org/abs/2611.17052). Publish paired outcomes, denominators and uncertainty by paper. Use public examples for development if training exposure is likely.

<a id="p21"></a>

## 21  A sequence of small pull requests

_Implementation   /   5 of 5_

> Start with a half-day trial on the three variants, then make the first behaviour change only if it clarifies a real decision. The estimates below are my planning ranges for one maintainer, excluding external reviews and model charges.

| Order and effort | Change and likely files | Acceptance and exit |
|---|---|---|
| 01    1–2 days | Add a diagram revision family and a clean control to evals/fixtures and evals/cases.json. Extend averaging with the mixed orbit. Freeze raw baseline returns. | Check both failure and survival. Keep gold answers outside solver inputs. No production changes. |
| 02    2–4 days | A1, A2, B1 and B3. Add selective two-passage examples to proof-audit and the relevant referee references. Pilot on two real cuts. | Require source-backed judgments. Revert any default verbosity that slows clean cases. |
| 03    2–4 days | D1, C1 and C4. Add a worked problem to research-attempt’s structural moves and an explicit return-to-goal check to research-program. | Demand a separating example and proof of the proposed repair. Keep the original goal on screen. |
| 04    2–4 days | E1 and E2. Test retrieval and near misses in literature-check with manual results. Try H1 and H6 using existing handoffs. | No adapter unless the hand-run search improves usable retrieval. Record errors at a fixed cost. |
| 05    4–8 days | If the first two PRs succeed, pilot A3 as an optional local candidate report. Keep the existing source scanner and review reader authoritative for their respective formats. | Inspect the report in one standalone skill. Remove it cleanly if false alarms outweigh time saved. |
| 06    1–2 weeks each | Choose one research experiment. A6 for projects with several proofs, F1 for computational work or D3 for stalled conjectures. Avoid building all three at once. | A6 must match exhaustive toy graphs. F1 must reject altered inputs. D3 must yield a checked distinction on an unseen family. |

### Release discipline

For behavior changes, update each affected SKILL.md, supporting references, behavior and routing evaluations, and the unreleased changelog. Check standalone installation, plug-in packaging and the existing local checks. Shared referee changes also require Scout’s checks. A release follows the repository’s own version and CI process. [M15](https://github.com/nidrissi/mathbox/blob/05e67a8fac4a7b38923e681ca62b1fdfb87d132e/AGENTS.md)

> **Decision**  
> If PR #43 changes or does not merge, keep the first four trials independent of it. Defer receipt integration and precise proof-input calculations until the corresponding interfaces exist. Keep plain Markdown and all current invocation boundaries.

<a id="p22"></a>

## 22  Repository and implementation

_Sources   /   1 of 5_

**M1** [Mathbox 4.6.0 baseline](https://github.com/nidrissi/mathbox/tree/05e67a8fac4a7b38923e681ca62b1fdfb87d132e)  
main at PR base. Skill inventory and distribution.

**M2** [Proposed revamp, PR #43](https://github.com/nidrissi/mathbox/pull/43)  
Open at inspection. The analysis uses the pinned head below.

**M3** [Upgrade guide](https://github.com/nidrissi/mathbox/blob/863bf0046df9e108a9bcb232073958769c2584bc/docs/upgrade.md)  
Guards, v2 projection and review compatibility.

**M4** [Revamp trials](https://github.com/nidrissi/mathbox/blob/863bf0046df9e108a9bcb232073958769c2584bc/evals/results/revamp/README.md)  
Test limits and context measurements. Reported by the project.

**M5** [Research program](https://github.com/nidrissi/mathbox/blob/863bf0046df9e108a9bcb232073958769c2584bc/skills/research-program/SKILL.md)  
Target, diverse routes and stopping rules.

**M6** [State implementation](https://github.com/nidrissi/mathbox/blob/863bf0046df9e108a9bcb232073958769c2584bc/skills/research-state/scripts/research_state.py)  
See support_graph, next_routes and proof input handling.

**M7** [Revision review](https://github.com/nidrissi/mathbox/blob/863bf0046df9e108a9bcb232073958769c2584bc/skills/proof-audit/references/revision.md)  
Implicit uses, control cases and replies.

**M8** [Manuscript preparation](https://github.com/nidrissi/mathbox/blob/863bf0046df9e108a9bcb232073958769c2584bc/skills/referee/scripts/prepare_manuscript.py)  
See context_identity, extract and compare_previous.

**M9** [Review reader](https://github.com/nidrissi/mathbox/blob/863bf0046df9e108a9bcb232073958769c2584bc/skills/referee/scripts/review_artifacts.py)  
See can_reuse, check_quote and validate_final.

**M10** [Averaging fixture](https://github.com/nidrissi/mathbox/blob/863bf0046df9e108a9bcb232073958769c2584bc/evals/fixtures/averaging-revision.json)  
The original question and the two permutation actions.

**M11** [Structural moves](https://github.com/nidrissi/mathbox/blob/863bf0046df9e108a9bcb232073958769c2584bc/skills/research-attempt/references/structural-moves.md)  
Existing techniques for stalled research.

**M12** [Literature workflow](https://github.com/nidrissi/mathbox/blob/863bf0046df9e108a9bcb232073958769c2584bc/skills/literature-check/SKILL.md)  
Authentication, translation, overlap and bounded claims.

**M13** [Computation workflow](https://github.com/nidrissi/mathbox/blob/863bf0046df9e108a9bcb232073958769c2584bc/skills/computation-audit/SKILL.md)  
Independent checks, scope and manifests.

**M14** [Referee contract](https://github.com/nidrissi/mathbox/blob/863bf0046df9e108a9bcb232073958769c2584bc/skills/referee/SKILL.md)  
Five lanes, isolation and specialist confirmation.

**M15** [Contribution rules](https://github.com/nidrissi/mathbox/blob/05e67a8fac4a7b38923e681ca62b1fdfb87d132e/AGENTS.md)  
Packaging, validation and release obligations.

**M16** [uconf](https://github.com/nidrissi/uconf#chain-complexes-and-homology-homologypy)  
Sage complex construction and cycle representatives.

<a id="p23"></a>

## 23  Research agents and verification

_Sources   /   2 of 5_

**01** [SEEK-MATH](https://arxiv.org/html/2612.16233v1)  
§§3–5. Versioned mathematical objects and two case studies.

**02** [SEEK](https://github.com/EulerVertex-opensource/SEEK)  
Public implementation and design of proof replacement.

**03** [Euler](https://arxiv.org/html/2610.19864v1)  
§§3–4. Unfinished work, admitted results and context selection.

**04** [Ansatz](https://github.com/uclanlp/continual-graph-memory)  
Separate exploration and fact graphs.

**05** [Pharos](https://github.com/frenzymath/Pharos)  
Route board, workers and a verifier.

**06** [Anthropic math-proof, siege](https://github.com/anthropics/claude-plugins-official/blob/main/plugins/math-proof/skills/siege/SKILL.md)  
Focused late rounds and fresh question-only workers.

**07** [MathRSI](https://github.com/lisresearchgroup/math-rsi)  
Domain-specific verification and learning from cases.

**08** [Recurrence Agent](https://github.com/Recurrence-Poincare/Recurrence-Agent)  
Mapping neighbouring problems back to one target.

**09** [math-lab](https://github.com/Joe975/math-lab)  
Separate blind and informed investigations.

**10** [math-research](https://github.com/jmf-enigma/math-research/blob/main/README.md)  
Simplifying the mathematical obligations in a proof.

**11** [First Proof skill ensemble](https://github.com/1stproof/math-solve-skill-FP)  
Per-vertex checking, paper decomposition and audit views.

**12** [ArgusAgent](https://github.com/microsoft/ArgusAgent/blob/main/docs/research-mathematics.md)  
Goal preservation and checking the last implication.

**13** [Pseudo-Formalization](https://arxiv.org/html/2605.20531v3)  
§4. Block checking, known misses and incomplete labels.

**14** [PF benchmarks](https://pseudoformalization.github.io/)  
Annotated arXiv errors and First Proof submissions.

<a id="p24"></a>

## 24  Review tools and theorem search

_Sources   /   3 of 5_

**15** [OSVerify](https://github.com/OSVerify/OSVerify)  
Separate proposal from release of a precise objection.

**16** [One-sided verification](https://arxiv.org/abs/2610.18089)  
A verification objective under scarce expert time.

**17** [Math Referee](https://mathreferee.dimensionreducers.ai/methodology/)  
Input and background roles within one reference.

**18** [math-proof-review](https://github.com/XunZhiyang/math-proof-review)  
Per-step and constant ledgers, final dependency sweep.

**19** [papercheck](https://github.com/cgarryZA/papercheck)  
Source checks, deterministic scanning and audit views.

**20** [paperforge](https://github.com/roed-math/paperforge)  
Reader-controlled detail and links into Lean.

**21** [arXivpecker](https://github.com/MingchenXia/arXivpecker)  
Preserve the paper, compare versions and expand steps.

**22** [KnowTeX](https://github.com/ElifUskuplu/KnowTex)  
Declared links, heuristic edges and JSON export.

**23** [proofgraph](https://ctan.org/pkg/proofgraph)  
Cross-references and user-declared dependencies in TeX.

**24** [ProofFlowBench](https://huggingface.co/datasets/rafaelcabral96/ProofFlowBench)  
Step-level annotated proof graphs for extraction tests.

**25** [TheoremSearch](https://arxiv.org/abs/2602.05216)  
Retrieval by a mathematical statement description.

**26** [TheoremSearch API](https://www.theoremsearch.com/docs)  
Search, paper lookup and graph endpoints.

**27** [Matlas](https://arxiv.org/abs/2604.17484)  
Definition expansion and a journal and textbook corpus.

**28** [TheoremGraph](https://arxiv.org/abs/2606.25363)  
Attributed candidate links within and across corpora.

<a id="p25"></a>

## 25  Discovery and formal statements

_Sources   /   4 of 5_

**29** [Stacks Project tags](https://stacks.math.columbia.edu/tags)  
Identifiers that survive renumbering and relocation.

**30** [Crossmark](https://www.crossref.org/services/crossmark/)  
Publisher-supplied corrections and updates.

**31** [MathAudit](https://mathaudit.org/)  
Recursive tracing of results used in proofs.

**32** [Theorem Evolution Graphs](https://arxiv.org/abs/2611.19108)  
Use changes in theorems to suggest new conjectures.

**33** [MECA](https://arxiv.org/abs/2607.27709)  
Pair a conjecture with an explanatory mechanism.

**34** [Concept discovery](https://arxiv.org/html/2603.04528v3)  
Recovering homology from polyhedral data in a limited setting.

**35** [AutoGraphForge](https://arxiv.org/abs/2609.03478)  
§3.4. Add counterexamples to the next discovery round.

**36** [TxGraffiti](https://arxiv.org/abs/2409.19379)  
Automated conjecturing with informative bounds.

**37** [Equational Theories Project](https://arxiv.org/abs/2512.07087)  
Maps of implications with formal proofs and countermodels.

**38** [An assumption-based TMS](https://www.dekleer.org/Publications/An%20Assumption-Based%20TMS.pdf)  
de Kleer, 1986. Alternative sets of supporting assumptions.

**39** [Escaping the Cognitive Well](https://arxiv.org/abs/2602.16793)  
Test intermediate claims and their negations separately.

**40** [MechAlign](https://arxiv.org/abs/2610.35269)  
Follow definitions and constraints from an elaborated type.

**41** [SemantEq](https://arxiv.org/abs/2610.32919)  
Why unrestricted logical equivalence can be uninformative.

**42** [Formal Conjectures](https://github.com/google-deepmind/formal-conjectures/blob/main/STATEMENTS.md)  
Review of statements, including totalized operations.

<a id="p26"></a>

## 26  Formal tools and evaluation

_Sources   /   5 of 5_

**43** [LeanArchitect](https://arxiv.org/abs/2601.22554)  
Dependencies and blueprints from annotated Lean.

**44** [formalize-math-paper](https://github.com/vltanh/formalize-math-paper)  
Statement-first workflow and comparison of proof routes.

**45** [Palomar](https://palomar-registry.org/about.html)  
Mechanical verification and editorial fidelity review.

**46** [Lean Comparator](https://github.com/leanprover/comparator)  
Reference challenges, replay and permitted axioms.

**47** [Polynomial tactics in Lean 4](https://arxiv.org/abs/2604.13514)  
External algebra with separate certificate checking.

**48** [Diagram chasing](https://drops.dagstuhl.de/entities/document/10.4230/LIPIcs.CSL.2024.38)  
Mahboubi and Piquerez, a first-order theory.

**49** [A-infinity signs](https://pages.uoregon.edu/apolish/ainf-signs.pdf)  
Polishchuk compares explicit sign conventions.

**50** [SkillsBench](https://arxiv.org/abs/2602.12670)  
Cross-domain comparison with and without skills.

**51** [Skill-induced failures](https://arxiv.org/abs/2608.11888)  
Contrasts excessive procedure and other failure modes.

**52** [Auditing AI peer reviewers](https://arxiv.org/abs/2611.17052)  
Seeded errors with unchanged controls in other fields.

**53** [ETH Zürich SRI Lab](https://www.sri.inf.ethz.ch/blog/literature-mistakes)  
Statement stress tests, witness checking and repair scale.

**54** [AI Co-Mathematician](https://arxiv.org/html/2605.06651v1)  
Researcher control and persistent collaboration.

**55** [Sundial math research](https://www.sundial.md/modules/math-research)  
A concrete skill combining theorem and bibliographic search.

**56** [Statement benchmarks](https://aclanthology.org/2025.emnlp-main.907/)  
RLM25 and ProofNetVerif. Paired formal statements.

---
