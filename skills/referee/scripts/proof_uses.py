"""Inspect candidate uses of one statement in a prepared review. Writes only to stdout."""
import argparse
from html import escape
import json
from pathlib import Path
import sys

if __package__:
    from . import review_artifacts as reader
else:
    import review_artifacts as reader

prep = reader.prep
require = reader.require
REFS = {"ref", "Ref", "eqref", "autoref", "vref", "Vref", "vpageref", "nameref", "pageref",
        "namecref", "nameCref", "namecrefs", "nameCrefs"}
LIST_REFS = {"cref", "Cref", "cpageref", "Cpageref", "labelcref", "labelcpageref"}
RANGES = {"crefrange", "Crefrange", "cpagerefrange", "Cpagerefrange", "vrefrange",
          "vpagerefrange"}
ROLES = {"mathematical", "conditional", "background", "excluded"}
LIMIT = 200
WARNING = ("Candidate passages only. Check the inference and all governing prose in the source. "
           "A literal match or imported role cannot establish a dependency or justify reuse.")


def statement(snapshot, entry):
    manifest, tex, _ = snapshot
    start, quote = entry["expanded_start"], entry["text"]
    require(tex.startswith(quote, start) and start >= 0, "Invalid statement anchor")
    unit = next(u for u in manifest["units"] if u["expanded_start"] <= start < u["expanded_end"])
    return {
        "source_sha256": manifest["source_sha256"], "unit_id": unit["id"], "title": unit["title"],
        "location": prep.locate(manifest["source_map"], tex, start), "expanded_start": start,
        "label": entry["label"], "quote": quote, "sha256": prep.digest(quote),
        "preceding_excerpt": tex[max(0, start - 480):start],
    }


def select(snapshot, label, at):
    entries = snapshot[2]["statements"]
    if at is None:
        require(reader.nonblank(label), "Give a nonempty statement label")
        matches = [e for e in entries if e["label"] == label]
    else:
        matches = [e for e in entries if e["expanded_start"] == at]
    require(len(matches) == 1, "Missing or ambiguous supplier. Check context.json and use --at")
    result = statement(snapshot, matches[0])
    return result


def previous_matches(snapshot, current, offsets):
    """Offer alternatives, including collisions, without assigning identity."""
    def body(text):
        return prep.LABEL_RE.sub("", prep.mask_non_content(text)).strip()

    target = body(current["quote"])
    matches = []
    remaining = set(offsets)
    for entry in snapshot[2]["statements"]:
        reasons = []
        if entry["expanded_start"] in remaining:
            remaining.remove(entry["expanded_start"])
            reasons.append("supplied offset")
        if entry["label"] and entry["label"] == current["label"]:
            reasons.append("same label")
        if body(entry["text"]) == target:
            reasons.append("same masked statement without labels")
        if reasons:
            require(len(matches) < LIMIT, "Too many previous matches. Compare manually")
            matches.append({**statement(snapshot, entry), "matched_by": reasons})
    require(not remaining, "Unknown previous statement offset")
    return matches


def reference_argument(masked, command):
    if command[1] != "vpageref":
        optional = command[1] in {"vref", "Vref", "vrefrange", "vpagerefrange"}
        return prep.argument(masked, command.end(), optional=optional)
    # varioref permits two optional texts before the page label.
    pos = prep.skip_space(masked, command.end())
    if masked.startswith("*", pos):
        pos = prep.skip_space(masked, pos + 1)
    first = prep.balanced(masked, pos, "[", "]")
    return prep.argument(masked, first[2] if first else pos, optional=True)


def references(masked, label):
    """Yield explicit references, including both ends of a range and hyperref's label."""
    if not label:
        return
    for command in prep.COMMAND_RE.finditer(masked):
        name = command[1]
        if name == "hyperref":
            target = prep.balanced(masked, prep.skip_space(masked, command.end()), "[", "]")
            groups = [target] if target else []
            text = target and prep.balanced(masked, prep.skip_space(masked, target[2]))
            end = (text or target or (None, None, command.end()))[2]
        elif name in REFS or name in LIST_REFS or name in RANGES:
            groups = [reference_argument(masked, command)]
            if name in RANGES and groups[0]:
                groups.append(prep.balanced(masked, prep.skip_space(masked, groups[0][2])))
            groups = [group for group in groups if group]
            end = groups[-1][2] if groups else command.end()
        else:
            continue
        for start, stop, _ in groups:
            value = masked[start:stop]
            keys = value.split(",") if name in LIST_REFS else [value]
            if any(key.strip() == label for key in keys):
                yield command.start(), end, {"origin": "reference", "id": name}
                break


def annotation_object(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, f"Duplicate annotation field {key!r}")
        result[key] = value
    return result


def supplied(run, snapshot, supplier, path):
    """Read only explicitly provided annotations. Never traverse an external ID or path."""
    manifest, tex, context = snapshot
    require(reader.regular_path(path).stat().st_size <= 1024 * 1024, "Annotation file too large")
    obj = json.loads(reader.read_text(path), object_pairs_hook=annotation_object)
    require(isinstance(obj, dict), "Expected an annotation object")
    require(obj["source_sha256"] == manifest["source_sha256"]
            and type(obj["supplier_start"]) is int and obj["supplier_start"] == supplier["expanded_start"],
            "Annotations refer to another source or supplier")
    links = obj["links"]
    require(isinstance(links, list) and len(links) <= LIMIT, "Expected at most 200 annotations")
    units = {unit["id"]: unit for unit in manifest["units"]}
    concerns = None
    for link in links:
        origin, key, role = link["origin"], link["id"], link["role"]
        require(origin in {"human", "knowtex", "ledger", "concern"} and reader.nonblank(key)
                and role in ROLES, "Invalid annotation origin, ID or role")
        quote = link["quote"]
        require(reader.nonblank(quote), "Expected an exact quote")
        unit = units[link["unit_id"]]
        start, stop = unit["expanded_start"], unit["expanded_end"]
        pos = tex.find(quote, start, stop)
        require(pos >= 0 and tex.find(quote, pos + 1, stop) < 0,
                "Missing or ambiguous annotation. Supply a longer quote in its unit")
        evidence = {"origin": origin, "id": key, "role": role}
        if origin == "concern":
            if concerns is None:
                reviewed, _, rec, _ = reader.read_review(run)
                require(reviewed == manifest, "Snapshot changed during review")
                concerns = reader.indexed(rec["concerns"], "id")
            concern = concerns[key]
            uid = concern.get("unit_id")
            if "unit_id" not in concern:
                uid = reader.locate_finding_unit(concern, tex, manifest["units"],
                                                 manifest["source_map"], len(context["preamble"]))
            require(concern["quote"] == quote and uid == unit["id"]
                    and reader.check_quote({**concern, "unit_id": unit["id"]}, tex,
                                           manifest["units"], manifest["source_map"],
                                           len(context["preamble"])), "Unbound concern quote")
            evidence.update(status=concern["evidence_status"], analysis=concern["analysis"])
        yield pos, pos + len(quote), evidence


def candidates(run, snapshot, supplier, terms, links):
    manifest, tex, _ = snapshot
    masked = prep.mask_non_content(tex)
    if supplier["label"]:
        require(sum(m[2] == supplier["label"] for m in prep.LABEL_SCAN_RE.finditer(masked)) == 1,
                "Ambiguous statement label. Inspect the source manually")
    start = supplier["expanded_start"]
    stop = start + len(supplier["quote"])

    def hits():
        yield from references(masked, supplier["label"])
        for term in dict.fromkeys(terms):
            require(reader.nonblank(term) and "\n" not in term and "\r" not in term,
                    "Use a nonempty, single-line literal")
            pos = masked.find(term)
            while pos >= 0:
                # Masking replaces comments and listings with spaces. Those
                # spaces cannot supply part of a verbatim source anchor.
                if tex.startswith(term, pos):
                    yield pos, pos + len(term), {"origin": "literal", "id": term}
                pos = masked.find(term, pos + 1)
        if links:
            yield from supplied(run, snapshot, supplier, links)

    passages = {}
    count = 0
    for pos, end, evidence in hits():
        if start <= pos < stop and evidence["origin"] in {"reference", "literal"}:
            continue
        unit = next((u for u in manifest["units"]
                     if u["expanded_start"] <= pos < u["expanded_end"]), None)
        if unit is None:
            continue  # Body units only.
        count += 1
        require(count <= LIMIT, "Too many hits. Narrow the terms or inspect the source manually")
        left = 1 + max(tex.rfind(c, unit["expanded_start"], pos) for c in "\r\n")
        left = max(left, unit["expanded_start"])
        if left not in passages:
            right = min(prep.line_end(tex, pos), unit["expanded_end"])
            passages[left] = {
                "unit_id": unit["id"], "title": unit["title"],
                "location": prep.locate(manifest["source_map"], tex, pos),
                "line": tex[left:right], "anchors": [],
            }
        passages[left]["anchors"].append({
            "expanded_start": pos, "location": prep.locate(manifest["source_map"], tex, pos),
            "position": "before" if end <= start else ("after" if pos >= stop else "overlaps"),
            "quote": tex[pos:end], **evidence,
        })
    return [passages[k] for k in sorted(passages)]


def report(args):
    snapshot = reader._read_snapshot(args.run)
    supplier = select(snapshot, args.label, args.at)
    result = {"warning": WARNING, "supplier": supplier,
              "passages": candidates(args.run, snapshot, supplier, args.term, args.links)}
    require(args.previous or not args.previous_at, "--previous-at needs --previous")
    if args.previous:
        previous = reader._read_snapshot(args.previous)
        result["previous_source_sha256"] = previous[0]["source_sha256"]
        result["previous_candidates"] = previous_matches(previous, supplier, args.previous_at)
    return result


def location(item):
    loc = item["location"]
    return escape(f"{loc['path']}:{loc['line']}")


def page(result):
    """All destinations are generated fragment IDs. Imported data is always text."""
    yield """<!doctype html><html lang="en"><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Candidate proof uses</title>
<style>body{margin:2rem auto;max-width:48rem;padding:0 1rem;font:1rem/1.5 system-ui;
color:#162e39;overflow-wrap:anywhere}pre{white-space:pre-wrap;background:#f2f6f7;
padding:1rem}a,summary{color:#175b85}summary{cursor:pointer}section{border-top:1px solid #abc;
margin-top:1.5rem}small{display:block}</style><h1>Candidate proof uses</h1>"""
    yield f"<p>{escape(result['warning'])}</p>"
    if "previous_candidates" in result:
        yield '<p><a href="#previous">Compare earlier source</a></p>'

    def excerpt(item):
        return (f"<h3>{escape(item['title'])} · {location(item)}</h3>"
                f"<small>Source {escape(item['source_sha256'])}<br>Statement {escape(item['sha256'])}"
                f"<br>Unit {escape(item['unit_id'])}</small>"
                f"<pre>{escape(item['preceding_excerpt'])}<strong>{escape(item['quote'])}</strong></pre>")

    yield '<h2 id="supplier">Supplier and preceding excerpt</h2>' + excerpt(result["supplier"])
    yield "<h2>Possible uses</h2>"
    if not result["passages"]:
        yield "<p>No matching body passages. Check implicit uses manually.</p>"
    for i, item in enumerate(result["passages"]):
        yield (f'<section><h3><a href="#supplier">Supplier</a> → {escape(item["title"])} · '
               f'{location(item)}</h3><pre>{escape(item["line"])}</pre>'
               f'<small>Unit {escape(item["unit_id"])}</small>')
        for j, anchor in enumerate(item["anchors"]):
            yield (f'<a href="#e{i}-{j}">{escape(anchor["origin"])} at {location(anchor)}</a>'
                   f' ({escape(anchor["position"])} supplier) ')
        for j, anchor in enumerate(item["anchors"]):
            yield f'<p id="e{i}-{j}"><code>{escape(anchor["quote"])}</code></p>'
            if "role" in anchor:
                yield ("<details><summary>Show supplied ID, role and available assessment</summary>"
                       f"<p>{escape(anchor['id'])} · {escape(anchor['role'])}</p>")
                if "analysis" in anchor:
                    yield f"<p>{escape(anchor['status'])} · {escape(anchor['analysis'])}</p>"
                yield "</details>"
        yield "</section>"
    if "previous_candidates" in result:
        yield ('<h2 id="previous">Earlier source candidates</h2>'
               f"<small>{escape(result['previous_source_sha256'])}</small>")
        if not result["previous_candidates"]:
            yield "<p>No candidate found. Check the earlier index manually.</p>"
        for item in result["previous_candidates"]:
            yield excerpt(item) + f"<p>{escape(', '.join(item['matched_by']))}</p>"
    yield "</html>"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    selector = parser.add_mutually_exclusive_group(required=True)
    selector.add_argument("--label")
    selector.add_argument("--at", type=int, help="Statement expanded_start from context.json")
    parser.add_argument("--term", action="append", default=[], help="Additional literal to locate")
    parser.add_argument("--links", type=Path, help="Local annotated quotes for this supplier")
    parser.add_argument("--previous", type=Path, help="Earlier prepared run")
    parser.add_argument("--previous-at", type=int, action="append", default=[],
                        help="Also show the statement at this earlier expanded_start")
    parser.add_argument("--html", action="store_true", help="Print a static page instead of JSON")
    args = parser.parse_args()
    try:
        result = report(args)
        print("\n".join(page(result)) if args.html else json.dumps(result, indent=2))
    except reader.INVALID + (StopIteration, RecursionError) as exc:
        parser.error(f"Cannot inspect candidate uses: {exc}")


if __name__ == "__main__":
    main()
