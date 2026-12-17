# Check the convention and the search

## Koszul signs

Fix the ordered homogeneous occurrences, their integer degrees, shifts,
action side and characteristic. Translate both conventions into the same
source and target order. Identify every crossing and external minus sign.
Compare degrees of objects and maps **before** reducing the sign exponents
modulo two. A change of two can break a grading even when all signs agree.

For two explicit adjacent-swap traces with fixed shifts, the optional
[koszul.py](../scripts/koszul.py) uses the input reader in
[check_witness.py](../scripts/check_witness.py). With local execution
authorized, supply a file like this.

```json
{
  "characteristic": 3,
  "source": ["x", "y"], "target": ["y", "x"],
  "variables": {"x": "p", "y": "q"},
  "reference": {"shifts": {"x": 1, "y": 0}, "swaps": [0], "negative": false},
  "submitted": {"shifts": {"x": 0, "y": 0}, "swaps": [0], "negative": false}
}
```

```bash
python3 -I -B <skill-directory>/scripts/koszul.py trace.json
```

- Use at most 1 MiB of UTF-8 JSON with unique keys. Give up to 64 distinct
  occurrence names. Each occurrence or degree variable name may have
  up to 128 characters. A variable names an unshifted
  integer degree. Reuse a variable for equal degrees or use `null` for
  base degree zero. Each side declares every shift as a signed integer.
  Characteristic is zero or a prime up to $2^{31}-1$.
- Use up to 4,096 zero-based indices per trace. Each swaps the current
  entry with its right neighbor. Set `negative` for an extra minus sign.
  Split traces at operations changing individual degrees. Check degree
  changes, compositions and any additional signs separately.
- A crossing contributes the product of shifted degrees to the exponent.
  Each result lists monomials with coefficient one, using $p^2=p$ on
  parity bits. The empty list of terms denotes zero. An empty term denotes
  the constant one. Above the relative exponent is $(p+1)q+pq=q$ mod two.
  With $p=0,q=1$ the signs differ in characteristic three. In characteristic
  two the coefficients agree, while the integer shifts still differ.
- The suggested parity assignment activates one term of least degree and
  no other term. Verify that the objects admit that assignment. A formal
  difference over arbitrary parities may disappear on the allowed inputs.
  The command reports a comparison even when signs or shifts differ.
  Inspect both orders, the returned crossings, `shift_changes`,
  `total_degree_change` and `same_coefficient_sign`. Recheck that the
  traces match the source.

## Challenge an enumeration

Write a membership test from the definition before reading the filters.
Construct admissible objects a second way on a small range, or give an
inverse to the generator. Compare actual sets and multiplicities in both
directions. List missing elements, duplicates and out-of-scope returns.
Audit each pruning rule and the proof that a quotient preserves the
tested predicate. Agreement on totals can hide compensating omissions.

Under a finite group action, restore $|G|/|G_x|$ labeled objects per
representative. A fixed point contributes one. For example, permutations
on three elements squaring to the identity include the identity and three transpositions.
Enumerating only fixed-point-free actions misses every one. State whether
the problem asks for labeled objects, orbits or a weighted sum.

## Minimize and keep useful witnesses

Try domain-preserving reductions in a stated order. Delete a whole orbit
or pass to a quotient only after checking the new action or relations.
Recompute inputs, every hypothesis and the violation after each move.
Reject inadmissible objects and keep the last valid witness. Report untried
operations and the precise order in which “smaller” was tested.

When persistence is authorized, attach a reusable example to the existing
record. Include the generator, parameters, conventions, checked invariants,
exact failed implication, restrictions and cost. Recheck it before reuse.
Compare live predictions on these examples and choose an affordable test
that distinguishes more of them per unit of work. Compare with increasing
size at the same cap and count actual checks and expert time separately.
Keep some families out of selection for evaluation. This requires no new
project database.
