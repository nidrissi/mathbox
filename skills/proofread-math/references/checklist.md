# Mathematical LaTeX proofreading checklist

## Prose and typography

- spelling, grammar, agreement, articles, prepositions, referents, and parallel
  structure;
- punctuation, capitalization, hyphenation, duplicated or omitted words;
- grammatical integration and punctuation of displays;
- terminology consistency and clear local transitions;
- awkward phrasing only when a meaning-preserving local correction is clear.

Preserve the author's English variant and individual style.

## LaTeX

- balanced braces and delimiters;
- matching environments and valid nesting;
- correct math mode, alignment markers, line breaks, and delimiter sizing;
- labels, references, equation references, citations, and duplicate keys;
- theorem/equation names and local custom macros;
- package-specific syntax only when the preamble or project resolves it.

Do not convert between equivalent commands, environments, delimiter forms, or
line layouts merely for taste.

## Local mathematical consistency

- symbols, indices, primes, decorations, subscripts, and superscripts;
- operators, relations, signs, coefficients, constants, and parentheses;
- quantified variables, ranges, hypotheses, domains, and codomains;
- dimensions, degrees, arities, filtrations, and page indices;
- consistency between statement, proof, definition, and cited formula;
- whether prose accurately describes the adjacent equation.

Flag rather than repair anything requiring proof reconstruction or a global
choice of convention.

## After an authorized edit

Compare against the actual pre-edit text, including existing unstaged work.
Check the math tokens and grouping in order, and read prose quantifiers,
exceptions and their scope. Compare included definitions, preamble, macro
arguments, local overrides and labels at the point of use. Track each
changed reference to its target. Check for variable capture. If expansion
or a binding cannot be resolved, name it as unchecked.

Extra space between ordinary words usually changes nothing. The same
`$\op(x)$` with a changed preamble definition of `\op` can denote a
different operator. So can an unchanged symbol under a new local binder.
Do not silently revert someone else's change. Leave substantive issues
for review, report the affected passage and avoid unrelated normalization.
