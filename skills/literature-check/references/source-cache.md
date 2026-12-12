# Project-local source cache

Use the bundled `scripts/literature_cache.py` helper when a project authorizes
local retention of source material. Locate the active `literature-check` skill
directory; do not guess an installation path.

The helper stores ignored local state under
`.research-cache/literature/` at the project root:

```text
.research-cache/.gitignore          internal ignore rule covering the whole tree
.research-cache/literature/pdf/<PDF SHA-256>.pdf
.research-cache/literature/text/<PDF SHA-256>.txt
.research-cache/literature/records/<PDF SHA-256>.json
```

The JSON records are the index. They contain schema version, identifiers,
bibliographic metadata, local relative paths, content hashes, date checked,
retention basis and extraction provenance.

These deterministic cache records and cached source text get no model field.
For cache-only work, report the cache outcome and provenance in the reply.
An accompanying [source record](source-record.md), when requested, carries its
own attribution.

`find`, `show`, and `verify` never create or modify the cache. Only `init` and
`add` write to it, so a lookup in a project that has not opted into local
retention leaves nothing behind.

Exit status: `0` success; `1` the cache is invalid (`verify` only); `2` a usage
or cache error; `3` an unexpected internal failure.

## Workflow

Before fetching, query an exact stable identifier:

```bash
python3 <literature-check-directory>/scripts/literature_cache.py find \
  --root <project-root> --id doi:10.1000/example --format json
```

A result with `"cache_present": false` means the project has no cache yet, not
that the source is absent. Use `arxiv:<id>v<n>` when a version is known. A
result labeled `arxiv-version-candidate`, including an identical unversioned
arXiv identifier, is not an exact version hit and must be
authenticated before use. For discovery within retained material, use
`find --query <text>`; this searches metadata and cached plaintext and returns
bounded snippets after whitespace normalization. Line-end hyphenation is not
resolved. A miss is not evidence the source lacks the statement. `--limit`
bounds both identifier and text searches.

On a cache miss, acquire the source through the host's normal authorized
network workflow. The helper intentionally does not fetch URLs or handle
credentials. Ingest the local PDF afterward, stating the policy or explicit
authorization that permits retention:

```bash
python3 <literature-check-directory>/scripts/literature_cache.py add \
  --root <project-root> --pdf <downloaded.pdf> \
  --id arxiv:2401.00001v2 --title <title> --version v2 \
  --source-url <stable-url> --retention-basis <authorization>
```

`add` requires at least one identifier. `--version` accepts a version label or
revision date; numeric arXiv labels such as `2` and `v2` must agree with versioned
arXiv IDs. `--date-checked` accepts only ISO `YYYY-MM-DD` dates.
`date_checked` is the ingest date, refreshed on every re-ingest; it does not
record mathematical verification.

`add` invokes `pdftotext -layout` when available. Extraction failure does not
invalidate the PDF entry. Pass `--text <file>` to retain text produced by
another tool, with `--text-tool <name>` to record its provenance, or
`--no-extract` to store only the PDF. Re-ingesting identical content merges
compatible identifiers and locators. A differing title or version is reported
as a conflict rather than merged silently; resolve it deliberately, and pass
`--replace-metadata` only when the new value is the correct one.
With a corrected versioned arXiv ID, `--replace-metadata` removes superseded
versioned IDs for that same preprint while retaining other identifiers. It also
corrects a stored numeric version label when `--version` is omitted. This is a
metadata correction for identical content; distinct PDF content retains its
own record. Conflicting IDs or numeric versions supplied in one command are
still rejected.

Use `show <sha256-or-prefix>` to inspect one record and `verify` to recompute
artifact hashes and detect missing or orphaned files. A record the helper
cannot read is reported under `unreadable_records` and skipped; it never fails
an otherwise usable lookup. A path returned by lookup or show comes from
metadata. Verify the requested files before reporting confirmed retention or
usable extracted text. Report recorded hashes and extraction status as
metadata when the corresponding files are unavailable.

## Git and rights invariants

- Keep a tracked `/.research-cache/` rule in the project root `.gitignore`.
  This is the durable invariant; the helper's own internal rule is a fallback,
  not a substitute.
- `git_ignored` reports directory-wide coverage of `.research-cache/literature`
  on this machine. `git_ignore_source` identifies the applicable rule file.
  `git_ignore_repository_rule` requires a project ignore file in the index
  and matching indexed contents for all applicable tracked ignore files.
  Local excludes, a global rule and an untracked fallback can protect this
  copy while leaving the next clone unprotected. Report warnings and change
  project rules only when authorized.
- `git_tracked_entries` counts index entries under the cache, even when a
  directory rule applies. A positive count needs review before sharing.
  Outside Git these coverage fields are `null` and `git_repository` is false.
  A Git marker with an unavailable Git check blocks retention. Read-only
  checks remain available with a warning and unverified coverage. The
  `valid` field on `verify` reports artifact integrity independently of the
  Git warnings.
- In Git, `init` verifies directory coverage. `add` checks the actual PDF,
  metadata, retained text and private staging paths against Git's rules and
  index before writing content. This also handles narrower file rules. A
  negation can expose a file even if `git check-ignore -v` prints a match.
  Report refusals without copying by hand, removing index entries or editing
  rules to get around them. Keep cache directories inside the project and
  free of symlinks and nested repositories.
- From the cache, record only its SHA-256 and extraction status in the tracked
  literature record. The conventional local path may be mentioned, but availability is
  never assumed on another clone.
- Do not cache licensed, private, embargoed, or unpublished material unless the
  project's policy or the user explicitly authorizes local retention. Never
  upload cached material to an external service without separate authorization.
- Report a metadata match, observed local files, verified bytes and authenticated
  bibliographic identity as separate checks. Mathematical extraction and
  novelty assessment require their own source checks.
