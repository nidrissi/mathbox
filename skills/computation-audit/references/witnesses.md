# Replay a small exact witness

Ask for a separate export of the mathematical input and an independently
recorded SHA-256 of those exact bytes. Confirm the model, conventions,
ordered bases and matrices against the definition or a second construction.
When local replay is authorized, use the standard-library
[checker](../scripts/check_witness.py) with Python 3.10 or later.

```bash
python3 -I -B <skill-directory>/scripts/check_witness.py model.json witness.json --expected-sha256 "$PIN"
```

The witness must bind the input bytes even if no independent pin is
available. Omit the optional flag in that case and disclose the missing
comparison. Never update a digest to clear a mismatch. A matching pair
alone cannot authenticate a changed model. Use direct regular files.
An exit of 0 reports the checked conclusion and both file digests as JSON.
On failure inspect the error. Invalid data, a bad witness and a resource
limit each leave the requested result unverified.

Use UTF-8 JSON with unique keys, at most 1 MiB per file. The examples below
include one final LF per file. Matrix entries are lists of rows. Columns
are images of source basis vectors. Give each axis in order, with up to 64
distinct nonempty names and no surrounding whitespace. An empty axis still
has an explicit list. Use `"QQ"` for rationals or `{"prime": p}` for the
prime field of order $2\le p\le 2^{31}-1$. Use integer entries of at most
256 bits, reduced modulo $p$ in a prime field. Over the rationals, strings
such as `"-1/2"` also work, with positive denominator and at most 76 digits
per part. The checker limits each reduced numerator and denominator to
8,192 bits, including products and partial sums before later cancellation.
Use a separately audited method for larger objects or other fields.

## Homology

Export both differentials $C_{i+1}\to C_i\to C_{i-1}$, even if a map or
space is zero. Keep the integer degrees. Supply $z$ in the middle basis
and $\ell$ in its dual, in the same order. For example, use the following
model and witness in two files.

```json
{
  "kind": "homology", "field": {"prime": 3}, "degree": 1,
  "outgoing": {
    "source_degree": 1, "target_degree": 0,
    "rows": ["x"], "columns": ["u","v","w"], "entries": [[1,1,0]]
  },
  "incoming": {
    "source_degree": 2, "target_degree": 1,
    "rows": ["u","v","w"], "columns": ["y"], "entries": [[1],[2],[0]]
  }
}
```

```json
{
  "input_sha256": "5669c76aa21dc14b6269d4286046f30da0a02481177502775d1bbea3418ba1e6",
  "degree": 1, "basis": ["u","v","w"], "cycle": [0,0,1], "cocycle": [1,1,1]
}
```

Check $d_i d_{i+1}=0$, $d_i z=0$, $\ell d_{i+1}=0$ and $\ell(z)=1$.
Here $1+2=0$ in the declared field. Every boundary pairs to zero, so the
cycle is nonzero in homology. This gives $\dim H_i\ge 1$ for the supplied
complex. Check upper bounds separately. With an absent incoming map even
a genuine boundary could pass an incorrectly padded check.

## Rank

For a claimed rank $r$, select $r$ rows and $r$ columns by their labels.
Give factors $A=L R$ with a common ordered intermediate basis of size $r$.
For example, the following minor has entry $6$.

```json
{
  "kind": "rank", "field": "QQ",
  "matrix": {"rows": ["u","v"], "columns": ["x","y"], "entries": [[1,2],[3,6]]}
}
```

```json
{
  "input_sha256": "81d4a7260cf9d5ea030624eaced20489b3eabcb17593c3ecdbde8f868162a4a6",
  "rank": 1, "minor": {"rows": ["v"], "columns": ["y"]},
  "left": {"rows": ["u","v"], "columns": ["t"], "entries": [["1/2"],["3/2"]]},
  "right": {"rows": ["t"], "columns": ["x","y"], "entries": [[2,4]]}
}
```

Nonsingularity gives a lower bound. The checked product gives the upper
bound. For $r=0$ the empty minor is invertible. Give one empty row of $L$
per target vector, no rows of $R$ and all source column names. The product
must still equal the supplied matrix. Recheck everything after a field
change. The matrix $[2]$ has rank one over $\mathbb Q$ and zero over
$\mathbb F_2$.

Keep the witness separate from the [execution manifest](runner.md). For
a new authorized run, pin the exporter and model inputs and declare the
exported files as results. A separate replay can pin the checker and both
files. Neither replay nor a successful run extends a finite result to a
family.
