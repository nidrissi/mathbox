"""Inspect prepared sources without creating or changing any review artifacts."""
from html.parser import HTMLParser
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import assemble_review as writer
import prepare_manuscript as prep
import proof_uses as uses
from test_assemble_review import report, synthesis


SOURCE = r"""\begin{document}
\section{Setup}
Throughout, assume $a_1 f=g a_0$.
\begin{lemma}\label{map}A square.\end{lemma}
\section{Rank}
By \cref{other,map}, $f$ and $g$ have equal rank.
% \ref{map}
\verb|\ref{map}|
\section{Kernel}
Transporting the kernel along $a_0$ works.
\section{Aside}
Unlike \ref*{map}, here we use no square.
A cross-reference to \ref{map2}.
\end{document}
"""


class ProofUsesTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.manifest, _, self.context = self.prepare("run", SOURCE)
        self.start = self.context["statements"][0]["expanded_start"]
        self.links = self.root / "links.json"

    def prepare(self, name, source):
        paper = self.root / "paper.tex"
        paper.write_bytes(source.encode())
        snapshot = prep.prepare(paper)
        prep.write_snapshot(self.root / name, *snapshot)
        return snapshot[0], snapshot[1], json.loads(snapshot[2])

    def execute(self, *args, valid=True, run="run"):
        before = {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}
        result = subprocess.run([sys.executable, "-B", uses.__file__, run, *args],
                                cwd=self.root, capture_output=True, text=True)
        self.assertEqual(before, {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()})
        if not valid:
            self.assertNotEqual(result.returncode, 0)
            self.assertNotIn("Traceback", result.stderr)
            self.assertEqual(result.stdout, "")
            return result.stderr
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout if "--html" in args else json.loads(result.stdout)

    def test_explicit_and_unlabelled_without_comments_or_substring_refs(self):
        data = self.execute("--label", "map", "--term", "kernel")
        self.assertIn("Throughout", data["supplier"]["preceding_excerpt"])
        self.assertEqual(data["supplier"]["sha256"], prep.digest(data["supplier"]["quote"]))
        self.assertEqual([x["title"] for x in data["passages"]], ["Rank", "Kernel", "Aside"])
        self.assertEqual([x["location"]["line"] for x in data["passages"]], [6, 10, 12])
        self.assertEqual([x["anchors"][0]["quote"] for x in data["passages"]],
                         [r"\cref{other,map}", "kernel", r"\ref*{map}"])
        self.assertTrue(all("role" not in a for p in data["passages"] for a in p["anchors"]))

    def test_earlier_context_is_visible(self):
        hits = self.execute("--label", "map", "--term", "a_0")["passages"]
        self.assertEqual([x["anchors"][0]["position"] for x in hits],
                         ["before", "after", "after", "after"])
        self.assertIn("Throughout", hits[0]["line"])

    def test_literal_must_match_the_unmasked_source_too(self):
        source = SOURCE.replace("A cross-reference", "Test% hidden\nTest here.\nA cross-reference")
        self.prepare("masked", source)
        data = self.execute("--label", "map", "--term", "Test ", run="masked")
        literals = [a["quote"] for p in data["passages"] for a in p["anchors"]
                    if a["origin"] == "literal"]
        self.assertEqual(literals, ["Test "])

    def test_moved_renamed_and_multiple_previous_candidates(self):
        renamed = SOURCE.replace("{map}", "{old}").replace("{Setup}", "{Older}")
        old = self.prepare("old", renamed.replace(r"\end{document}", r"""
\begin{lemma}A square.\end{lemma}
\begin{lemma}B square.\end{lemma}
\end{document}"""))
        extra = old[2]["statements"][2]["expanded_start"]
        data = self.execute("--label", "map", "--previous", "old", "--previous-at", str(extra))
        previous = data["previous_candidates"]
        self.assertEqual([e["label"] for e in previous], ["old", None, None])
        self.assertEqual(previous[-1]["matched_by"], ["supplied offset"])
        self.assertEqual(previous[0]["source_sha256"], old[0]["source_sha256"])
        self.assertNotEqual(previous[0]["sha256"], data["supplier"]["sha256"])
        self.execute("--label", "map", "--previous", "old", "--previous-at", "1", valid=False)
        self.execute("--label", "map", "--previous-at", "1", valid=False)

    def test_unlabelled_offset_and_duplicate_labels(self):
        duplicate = SOURCE.replace(r"\end{document}", r"\begin{lemma}\label{map}B.\end{lemma}\end{document}")
        self.prepare("double", duplicate)
        self.execute("--label", "map", run="double", valid=False)
        self.execute("--at", str(self.start), run="double", valid=False)
        unlabelled = self.prepare("unlabelled", duplicate.replace(r"\label{map}", ""))
        position = unlabelled[2]["statements"][1]["expanded_start"]
        data = self.execute("--at", str(position), "--term", "kernel", run="unlabelled")
        self.assertEqual(data["supplier"]["quote"], r"\begin{lemma}B.\end{lemma}")
        self.assertEqual(len(data["passages"]), 1)

    def annotations(self):
        return dict(source_sha256=self.manifest["source_sha256"], supplier_start=self.start, links=[
            dict(origin=origin, id=key, unit_id=self.manifest["units"][index]["id"],
                 quote=quote, role=role) for origin, key, index, quote, role in (
                     ("ledger", "E-12", 2, "the kernel", "mathematical"),
                     ("knowtex", "edge-2", 3, "Unlike", "background"),
                     ("human", "h3", 3, "no square", "excluded"),
                     ("human", "h2", 1, "equal rank", "conditional"))])

    def test_conflicting_roles_and_uncited_input_retained(self):
        self.links.write_text(json.dumps(self.annotations()))
        data = self.execute("--label", "map", "--links", self.links)
        rank, kernel, aside = data["passages"]
        self.assertEqual([a["origin"] for a in rank["anchors"]], ["reference", "human"])
        self.assertEqual([a["id"] for a in kernel["anchors"]], ["E-12"])
        self.assertEqual([a.get("role") for a in aside["anchors"]], [None, "background", "excluded"])

    def test_stale_missing_ambiguous_and_unknown_annotation(self):
        for key, value in (("role", "proved"), ("origin", "remote"), ("unit_id", "T"),
                           ("quote", "fake"), ("quote", "e"), ("origin", "concern"),
                           ("id", "")):
            obj = self.annotations()
            obj["links"][0][key] = value
            self.links.write_text(json.dumps(obj))
            self.execute("--label", "map", "--links", self.links, valid=False)
        for key, value in (("supplier_start", 0), ("source_sha256", "0" * 64)):
            self.links.write_text(json.dumps({**self.annotations(), key: value}))
            self.execute("--label", "map", "--links", self.links, valid=False)
        link = self.root / "alias"
        link.symlink_to(self.links)
        self.assertIn("Unexpected file type", self.execute("--label", "map", "--links", link, valid=False))

    def test_duplicate_annotation_fields_cannot_replace_the_source_or_role(self):
        raw = json.dumps(self.annotations())
        for key in ("source_sha256", "supplier_start", "links", "role", "quote", "id"):
            with self.subTest(key=key):
                field = json.dumps(key) + ":"
                self.links.write_text(raw.replace(field, field + ' "other", ' + field, 1))
                error = self.execute("--label", "map", "--links", self.links, valid=False)
                self.assertIn("Duplicate annotation field", error)

    def test_fail_closed_on_tamper_or_too_many_candidates(self):
        with (self.root / "run/full-source.tex").open("a") as out:
            out.write("% changed\n")
        self.assertIn("snapshot identity", self.execute("--label", "map", valid=False))
        self.prepare("large", SOURCE.replace("kernel", "kernel " * (uses.LIMIT + 1)))
        self.assertIn("Too many", self.execute("--label", "map", "--term", "kernel",
                                               run="large", valid=False))

    def test_concern_requires_checked_review_and_exact_anchor(self):
        run = self.root / "run"
        writer.assemble_native(run)
        obj = self.annotations()
        link = obj["links"][0]
        link.update(origin="concern", id="C1")
        rec = synthesis()
        rec["concerns"].append(dict(
            id="C1", lane="final-referee", severity="major", confidence=0.8, title="Transport",
            location="paper.tex:10", quote=link["quote"], analysis="Need the square <here>.",
            suggested_fix="Check the square.", evidence_status="conditional", finding_ids=[],
            provenance={"executor": "coordinator", "method": "self-review"},
        ))
        writer.finalize(run, rec, report())
        self.links.write_text(json.dumps(obj))
        page = self.execute("--label", "map", "--links", self.links, "--html")
        self.assertIn("Need the square &lt;here&gt;.", page)
        self.assertNotIn("Need the square", page.split("<details>")[0])
        self.links.write_text(json.dumps({**obj, "links": [{**link, "quote": "Transporting"}]}))
        self.execute("--label", "map", "--links", self.links, valid=False)
        self.links.write_text(json.dumps(obj))
        with (run / "report.md").open("a") as out:
            out.write("changed")
        self.execute("--label", "map", "--links", self.links, valid=False)

    def test_local_html(self):
        malicious = '</strong><script src="https://invalid"></script><img src=x>'
        self.prepare("html", SOURCE.replace("square.", malicious))
        obj = self.annotations()
        obj["links"][0]["id"] = malicious
        self.links.write_text(json.dumps(obj))
        output = self.execute("--label", "map", "--previous", "html", "--html", "--links", self.links)
        self.assertIn("&lt;script", output)
        self.assertIn("default-src 'none'", output)
        self.assertIn("<details>", output)
        tags = []
        parser = HTMLParser()
        parser.handle_starttag = lambda tag, attrs: tags.append((tag, dict(attrs)))
        parser.feed(output)
        self.assertTrue(all(tag not in {"script", "img", "link", "iframe"} for tag, _ in tags))
        ids = {attrs["id"] for _, attrs in tags if "id" in attrs}
        self.assertTrue(all(attrs["href"].startswith("#") and attrs["href"][1:] in ids
                            for tag, attrs in tags if tag == "a"))


class ReferenceFormTests(unittest.TestCase):
    def hits(self, text, label="map"):
        masked = prep.mask_non_content(text)
        return [(start, end, evidence["id"]) for start, end, evidence in uses.references(masked, label)]

    def test_page_list_range_and_hyperref_forms(self):
        for text in [r"\pageref{map}", r"\cpageref{map}", r"\Cpageref{x, map}", r"\labelcref{x,map}",
                     r"\labelcpageref{x,map}", r"\nameCrefs{map}", r"\namecrefs{map}", r"\Ref{map}",
                     r"\vref[here]{map}", r"\Vref*[above]{map}", r"\vpageref*[here][see]{map}",
                     r"\vrefrange[here]{other}{map}", r"\vpagerefrange*{map}{other}",
                     r"\namecref{map}", r"\crefrange{x}{map}", r"\Crefrange{map} {x}",
                     r"\cpagerefrange{x}{map}", r"\hyperref[map]{the map}", r"\hyperref [ map ]"]:
            with self.subTest(text=text):
                name = prep.COMMAND_RE.match(text)[1]
                self.assertEqual(self.hits(text), [(0, len(text), name)])

    def test_only_list_commands_split_commas(self):
        for text in [r"\ref{map,x}", r"\eqref{map,x}", r"\hyperref[map,x]{see here}",
                     r"\crefrange{other}{map,x}"]:
            with self.subTest(text=text):
                self.assertEqual(self.hits(text), [])
                self.assertEqual(self.hits(text, "map,x"), [(0, len(text), prep.COMMAND_RE.match(text)[1])])

    def test_near_misses_are_not_references(self):
        for text in [r"\hyperref[other]{map}", r"\crefrange{x}{y} map", r"\ref{mapping}",
                     r"\hyperref{http://x}{a}{b}{map}", r"\pagerefs{map}"]:
            with self.subTest(text=text):
                self.assertEqual(self.hits(text), [])
