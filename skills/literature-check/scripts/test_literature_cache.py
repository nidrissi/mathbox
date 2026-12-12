#!/usr/bin/env python3
"""Focused standard-library tests for literature_cache.py."""

from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SCRIPT = Path(__file__).with_name("literature_cache.py")
SPEC = importlib.util.spec_from_file_location("literature_cache", SCRIPT)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError(f"cannot import {SCRIPT}")
CACHE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(CACHE)


class LiteratureCacheTests(unittest.TestCase):
    def test_unversioned_arxiv_is_candidate_even_for_identical_identifier(self):
        self.add_pdf("unversioned", "fixture", "arxiv:2401.09999")
        result = self.run_cache("find", "--root", str(self.repo), "--id", "arxiv:2401.09999")
        self.assertEqual(result["matches"][0]["match"], "arxiv-version-candidate")

    def test_add_requires_identifier_date_and_consistent_arxiv_version(self):
        base = ["add", "--root", str(self.repo), "--pdf", str(self.pdf),
                "--retention-basis", "fixture", "--no-extract"]
        for extra in ([], ["--id", "doi:10.1000/x", "--date-checked", "yesterday"],
                      ["--id", "arxiv:2401.00001v2", "--version", "v5"],
                      ["--id", "arxiv:2401.00001v2", "--id", "arxiv:2401.00001v3"]):
            with self.subTest(extra=extra):
                self.assertEqual(self.invoke(*base, *extra).returncode, 2)
                self.assertFalse(self.records_dir().exists())
        self.run_cache(*base, "--id", "arxiv:2401.00001v2", "--version", "v2", "--date-checked", "2026-01-02")
        before = next(self.records_dir().glob("*.json")).read_bytes()
        self.assertEqual(self.invoke(*base, "--id", "arxiv:2401.00001v3").returncode, 2)
        self.assertEqual(next(self.records_dir().glob("*.json")).read_bytes(), before)

    def test_query_matches_line_wrapped_extraction_and_ingest_date_refreshes(self):
        self.text.write_text("A spectral\n   sequence is computed.\n", encoding="utf-8")
        self.add_fixture()
        result = self.run_cache("find", "--root", str(self.repo), "--query", "spectral sequence")
        self.assertEqual(result["matches"][0]["match"], "text")
        base = ["add", "--root", str(self.repo), "--pdf", str(self.pdf), "--id", "doi:10.1000/abc",
                "--retention-basis", "fixture", "--no-extract", "--date-checked"]
        self.run_cache(*base, "2026-01-02")
        second = self.run_cache(*base, "2026-01-03")
        self.assertEqual(second["record"]["date_checked"], "2026-01-03")

    def test_arxiv_version_accepts_numeric_labels_and_revision_dates(self):
        base = ["add", "--root", str(self.repo), "--pdf", str(self.pdf),
                "--id", "arxiv:2401.00001v2", "--retention-basis", "fixture", "--no-extract"]
        for value in ("2", "V2", "2024-01-15", "revision A"):
            with self.subTest(value=value):
                result = self.run_cache(*base, "--version", value, "--replace-metadata")
                self.assertEqual(result["record"]["version"], value)
        before = next(self.records_dir().glob("*.json")).read_bytes()
        for value in ("3", "v3"):
            with self.subTest(value=value):
                self.run_cache(*base, "--version", value, "--replace-metadata", expected=2)
                self.assertEqual(next(self.records_dir().glob("*.json")).read_bytes(), before)

    def test_replace_metadata_corrects_arxiv_id_and_preserves_other_identifiers(self):
        self.add_fixture(no_extract=True)
        base = ["add", "--root", str(self.repo), "--pdf", str(self.pdf),
                "--retention-basis", "fixture", "--no-extract"]
        self.run_cache(*base, "--id", "arxiv:2401.00001")
        correction = [*base, "--id", "arxiv:2401.00001v3", "--version", "v3"]
        before = next(self.records_dir().glob("*.json")).read_bytes()
        self.run_cache(*correction, expected=2)
        self.assertEqual(next(self.records_dir().glob("*.json")).read_bytes(), before)
        result = self.run_cache(*correction, "--replace-metadata")
        self.assertEqual(result["record"]["identifiers"],
                         ["arxiv:2401.00001", "arxiv:2401.00001v3", "doi:10.1000/abc"])
        self.assertEqual(result["record"]["version"], "v3")
        for version, expected in (("v2", "arxiv-version-candidate"), ("v3", "exact-identifier")):
            found = self.run_cache("find", "--root", str(self.repo), "--id", "arxiv:2401.00001" + version)
            self.assertEqual(found["matches"][0]["match"], expected)
        self.assertTrue(self.run_cache("verify", "--root", str(self.repo))["valid"])

    def test_replace_metadata_corrects_id_without_repeating_numeric_version(self):
        self.add_fixture(no_extract=True)
        result = self.run_cache("add", "--root", str(self.repo), "--pdf", str(self.pdf),
                                "--id", "arxiv:2401.00001v3", "--retention-basis", "fixture",
                                "--no-extract", "--replace-metadata")
        self.assertEqual(result["record"]["version"], "v3")
        self.assertNotIn("arxiv:2401.00001v2", result["record"]["identifiers"])

    def test_replace_metadata_does_not_override_contradictory_input_or_other_arxiv_ids(self):
        self.add_fixture(no_extract=True)
        before = next(self.records_dir().glob("*.json")).read_bytes()
        base = ["add", "--root", str(self.repo), "--pdf", str(self.pdf),
                "--retention-basis", "fixture", "--no-extract", "--replace-metadata"]
        for identifiers in (("arxiv:2401.00001v2", "arxiv:2401.00001v3"),
                            ("arxiv:2401.99999v3",)):
            arguments = [arg for identifier in identifiers for arg in ("--id", identifier)]
            self.run_cache(*base, *arguments, expected=2)
            self.assertEqual(next(self.records_dir().glob("*.json")).read_bytes(), before)

    def test_arxiv_version_helper_ignores_other_schemes(self):
        for identifier, expected in (("arxiv:2401.00001v2", "v2"), ("arxiv:math/0301001V3", "v3"),
                                     ("arxiv:2401.00001", None), ("doi:10.1000/v2", None)):
            self.assertEqual(CACHE.arxiv_version(identifier), expected)

    def test_snippet_does_not_renormalize_whole_text(self):
        class NormalizedText(str):
            def split(self, *args, **kwargs):
                raise AssertionError("already normalized text must not be split again")

        text = NormalizedText("lead " * 100000 + "spectral sequence" + " trail" * 100000)
        snippet = CACHE.bounded_snippet(text, NormalizedText("spectral sequence"))
        self.assertIn("spectral sequence", snippet)
        self.assertLessEqual(len(snippet), 260)

    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory(prefix="mathbox-literature-cache-")
        self.base = Path(self.temporary.name).resolve()
        # A caller's Git hook may export its own index or worktree.
        env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
        env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1", GIT_CEILING_DIRECTORIES=str(self.base))
        isolated = mock.patch.dict(os.environ, env, clear=True)
        isolated.start()
        self.addCleanup(isolated.stop)
        self.repo = self.base / "repo"
        self.repo.mkdir()
        subprocess.run(["git", "-C", str(self.repo), "init", "-q"], check=True)
        self.pdf = self.base / "fixture.pdf"
        self.pdf.write_bytes(b"%PDF-1.4\npublic-domain test fixture\n%%EOF\n")
        self.text = self.base / "fixture.txt"
        self.text.write_text("Grothendieck spectral sequence fixture text\n", encoding="utf-8")

    def tearDown(self) -> None:
        self.temporary.cleanup()

    def invoke(self, *arguments: str) -> subprocess.CompletedProcess:
        return subprocess.run(
            [sys.executable, str(SCRIPT), *arguments, "--format", "json"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            check=False,
        )

    def run_cache(self, *arguments: str, expected: int = 0) -> dict:
        process = self.invoke(*arguments)
        self.assertEqual(process.returncode, expected, process.stderr or process.stdout)
        return json.loads(process.stdout)

    def records_dir(self) -> Path:
        return self.repo / ".research-cache/literature/records"

    def ingest_args(self) -> list[str]:
        return ["add", "--root", str(self.repo), "--pdf", str(self.pdf),
                "--id", "local:sample", "--retention-basis", "fixture"]

    def git(self, *args: str) -> bytes:
        return subprocess.check_output(["git", "-C", str(self.repo), *args])

    def add_fixture(self, *, no_extract: bool = False) -> dict:
        arguments = [
            "add", "--root", str(self.repo), "--pdf", str(self.pdf),
            "--id", "doi:https://doi.org/10.1000/ABC",
            "--id", "arxiv:2401.00001v2", "--title", "Fixture Paper",
            "--author", "A. Author", "--version", "v2",
            "--retention-basis", "public-domain test fixture",
        ]
        if no_extract:
            arguments.append("--no-extract")
        else:
            arguments.extend(("--text", str(self.text), "--text-tool", "fixture-extractor"))
        return self.run_cache(*arguments)

    def add_pdf(self, name: str, body: str, *identifier: str) -> dict:
        pdf = self.base / f"{name}.pdf"
        pdf.write_bytes(f"%PDF-1.4\n{body}\n%%EOF\n".encode())
        arguments = ["add", "--root", str(self.repo), "--pdf", str(pdf), "--title", name,
                     "--retention-basis", "test fixture", "--no-extract"]
        for item in identifier:
            arguments.extend(("--id", item))
        return self.run_cache(*arguments)

    def test_ingest_deduplicate_find_and_ignore(self) -> None:
        initialized = self.run_cache("init", "--root", str(self.repo))
        self.assertTrue(initialized["git_ignored"])

        added = self.add_fixture()
        updated = self.add_fixture()
        self.assertEqual(added["action"], "added")
        self.assertEqual(added["record"]["extraction"]["tool"], "fixture-extractor")
        self.assertEqual(updated["action"], "updated")
        self.assertEqual(len(list(self.records_dir().glob("*.json"))), 1)

        doi = self.run_cache(
            "find", "--root", str(self.repo), "--id", "doi:10.1000/abc"
        )
        self.assertEqual(doi["count"], 1)
        self.assertEqual(doi["matches"][0]["match"], "exact-identifier")

        wrong_version = self.run_cache(
            "find", "--root", str(self.repo), "--id", "arxiv:2401.00001v3"
        )
        self.assertEqual(wrong_version["count"], 1)
        self.assertEqual(wrong_version["matches"][0]["match"], "arxiv-version-candidate")

        full_text = self.run_cache(
            "find", "--root", str(self.repo), "--query", "spectral sequence"
        )
        self.assertEqual(full_text["matches"][0]["match"], "text")
        self.assertIn("spectral sequence", full_text["matches"][0]["snippet"])

        status = subprocess.run(
            ["git", "-C", str(self.repo), "status", "--short"],
            stdout=subprocess.PIPE, text=True, check=True,
        )
        self.assertEqual(status.stdout, "")

    def test_pdf_only_is_valid_without_extractor(self) -> None:
        result = self.add_fixture(no_extract=True)
        self.assertEqual(result["record"]["extraction"]["status"], "not-requested")
        self.assertNotIn("text", result["record"])
        verified = self.run_cache("verify", "--root", str(self.repo))
        self.assertTrue(verified["valid"])

        with mock.patch.object(CACHE.shutil, "which", return_value=None):
            result = CACHE.ingest(CACHE.parser().parse_args(self.ingest_args()))
        self.assertNotIn("text", result["record"])
        self.assertEqual(result["record"]["extraction"]["status"], "unavailable")

    def test_extraction_uses_checked_stage_and_discards_partial_output(self):
        args = CACHE.parser().parse_args(self.ingest_args())
        original = subprocess.run
        outcome = 1

        def fake_extract(command, **kwargs):
            if command[0] != "mock-extractor":
                return original(command, **kwargs)
            if command[1] == "-v":
                return subprocess.CompletedProcess(command, 0, "test extractor")
            self.assertEqual(command[-1], "-")
            stream = kwargs["stdout"]
            self.assertEqual(Path(stream.name).parent, self.records_dir().parent / "text")
            self.git("check-ignore", "-q", "--", stream.name)
            stream.write(b"synthetic extraction")
            stream.flush()
            return subprocess.CompletedProcess(command, outcome, stderr="incomplete")

        with mock.patch.object(CACHE.shutil, "which", return_value="mock-extractor"), \
                mock.patch.object(CACHE.subprocess, "run", side_effect=fake_extract):
            failed = CACHE.ingest(args)
            self.assertEqual(failed["record"]["extraction"]["status"], "failed")
            self.assertEqual(list((self.records_dir().parent / "text").iterdir()), [])
            outcome = 0
            succeeded = CACHE.ingest(args)
        self.assertEqual(succeeded["record"]["extraction"]["status"], "available")
        self.assertTrue(self.run_cache("verify", "--root", str(self.repo))["valid"])

    def test_verify_detects_corrupt_text(self) -> None:
        result = self.add_fixture()
        digest = result["record"]["sha256"]
        cached_text = self.repo / ".research-cache/literature/text" / f"{digest}.txt"
        cached_text.write_text("changed\n", encoding="utf-8")
        verified = self.run_cache("verify", "--root", str(self.repo), expected=1)
        self.assertFalse(verified["valid"])
        self.assertIn(
            "text hash mismatch or unreadable", {item["issue"] for item in verified["issues"]}
        )

    def test_ingest_refuses_when_ignore_cannot_be_verified(self) -> None:
        with mock.patch.object(CACHE, "git_ignore_source", return_value=None):
            with self.assertRaisesRegex(CACHE.CacheError, "refusing to store sources"):
                CACHE.initialize(self.repo)

    def test_identifier_normalization(self) -> None:
        self.assertEqual(
            CACHE.normalize_identifier("doi:https://doi.org/10.1000/ABC"),
            "doi:10.1000/abc",
        )
        self.assertEqual(
            CACHE.normalize_identifier("arxiv:https://arxiv.org/pdf/2401.00001v2.pdf"),
            "arxiv:2401.00001v2",
        )

    def test_repository_rule_is_distinguished_from_the_cache_rule(self) -> None:
        own = self.run_cache("init", "--root", str(self.repo))
        self.assertTrue(own["git_ignored"])
        self.assertFalse(own["git_ignore_repository_rule"])
        self.assertEqual(own["git_ignore_source"], ".research-cache/.gitignore")
        self.assertTrue(any("add /.research-cache/" in item for item in own["warnings"]))

        (self.repo / ".gitignore").write_text("/.research-cache/\n", encoding="utf-8")
        untracked = self.run_cache("init", "--root", str(self.repo))
        self.assertTrue(untracked["git_ignored"])
        self.assertFalse(untracked["git_ignore_repository_rule"])
        self.assertIn("warnings", untracked)
        self.git("add", "--", ".gitignore")
        tracked = self.run_cache("init", "--root", str(self.repo))
        self.assertTrue(tracked["git_ignore_repository_rule"])
        self.assertNotIn("warnings", tracked)

    def test_negated_pdf_record_and_temp_patterns_block_all_publication(self):
        cache = self.repo / ".research-cache"
        cache.mkdir()
        args = [*self.ingest_args(), "--text", str(self.text)]
        for pattern in ("*.pdf", "*.json", "*.txt", "*.pdf.*", "*.json.*", "*.txt.*"):
            with self.subTest(pattern=pattern):
                (cache / ".gitignore").write_text("*\n!literature/\n!literature/*/\n!" + pattern + "\n")
                result = self.run_cache(*args, expected=2)
                self.assertIn("because Git does not ignore it", result["error"])
                self.assertIn("negations", result["error"])
                self.assertEqual(self.git("ls-files", "--others", "--exclude-standard",
                                          "--", ".research-cache/literature"), b"")
                self.assertEqual([p for p in (cache / "literature").rglob("*") if p.is_file()], [])
        (cache / ".gitignore").write_text("*.pdf\n!*.pdf\n*.json\n")
        self.run_cache(*self.ingest_args(), "--no-extract", expected=2)
        self.assertFalse(any(cache.rglob("*.pdf")))

    def test_specific_exception_does_not_depend_on_a_synthetic_filename(self):
        digest = CACHE.sha256_file(self.pdf)
        directory = self.repo / ".research-cache/literature/pdf"
        directory.mkdir(parents=True)
        (self.repo / ".research-cache/.gitignore").write_text("*\n!literature/\n!literature/pdf/\n")
        nested_rule = directory / ".gitignore"
        nested_rule.write_text(f"*\n!{digest}.pdf\n")
        self.run_cache(*self.ingest_args(), "--no-extract", expected=2)
        self.assertFalse((directory / f"{digest}.pdf").exists())
        nested_rule.write_text(f"*\n!{digest}.pdf\n{digest}.pdf\n")
        added = self.run_cache(*self.ingest_args(), "--no-extract")
        self.assertFalse(added["git_ignored"])  # no directory-wide rule
        self.assertIn("warnings", added)
        self.git("check-ignore", "-q", "--", str(directory / f"{digest}.pdf"))
        self.assertTrue(self.run_cache("verify", "--root", str(self.repo))["valid"])

    def test_force_added_metadata_and_extraction_are_never_overwritten(self):
        self.add_fixture()
        record = next(self.records_dir().glob("*.json"))
        text = next((self.records_dir().parent / "text").glob("*.txt"))
        before = record.read_bytes(), text.read_bytes()
        self.text.write_text("changed extraction")
        for path in (text, record):
            with self.subTest(path=path):
                self.git("add", "-f", "--", str(path))
                result = self.run_cache(*self.ingest_args(), "--text", str(self.text),
                                        "--title", "amended", "--replace-metadata", expected=2)
                self.assertIn(path.name, result["error"])
                self.assertIn("already tracked", result["error"])
                self.assertEqual((record.read_bytes(), text.read_bytes()), before)
        status = self.run_cache("verify", "--root", str(self.repo))
        self.assertEqual(status["git_tracked_entries"], 2)
        self.assertTrue(any("already tracks" in warning for warning in status["warnings"]))

    def test_a_deleted_indexed_ignore_file_is_not_recreated(self):
        ignore = self.repo / ".research-cache/.gitignore"
        ignore.parent.mkdir()
        ignore.write_text("literature/\n")
        self.git("add", "--", str(ignore))
        ignore.unlink()
        self.run_cache(*self.ingest_args(), "--no-extract", expected=2)
        self.assertFalse(ignore.exists())
        self.assertFalse(self.records_dir().exists())

    def test_git_failure_inside_repository_cannot_turn_into_non_git_success(self):
        with mock.patch.dict(os.environ, {"PATH": ""}):
            failure = self.run_cache(*self.ingest_args(), "--no-extract", expected=2)
        self.assertIn("cannot verify Git ignore coverage", failure["error"])
        self.assertFalse((self.repo / ".research-cache").exists())
        self.add_fixture()
        with mock.patch.dict(os.environ, {"PATH": ""}):
            verification = self.run_cache("verify", "--root", str(self.repo))
        self.assertTrue(verification["valid"])
        self.assertIsNone(verification["git_ignored"])
        self.assertIn("cannot verify Git ignore coverage", verification["warnings"][0])

    @unittest.skipUnless(os.name == "posix", "requires symlinks")
    def test_symlink_or_nested_checkout_cannot_redirect_cache_writes(self):
        cache = self.repo / ".research-cache"
        other = self.base / "outside"
        other.mkdir()
        cache.symlink_to(other, target_is_directory=True)
        self.run_cache(*self.ingest_args(), "--no-extract", expected=2)
        self.assertEqual(list(other.iterdir()), [])
        cache.unlink()
        cache.mkdir()
        (cache / ".gitignore").symlink_to(other / "rules")
        self.run_cache(*self.ingest_args(), "--no-extract", expected=2)
        self.assertEqual(list(other.iterdir()), [])
        (cache / ".gitignore").unlink()
        self.git("init", "-q", ".research-cache/literature")
        self.run_cache(*self.ingest_args(), "--no-extract", expected=2)
        self.assertFalse(any(cache.rglob("*.pdf")))

    def test_read_only_commands_do_not_create_the_cache(self) -> None:
        found = self.run_cache("find", "--root", str(self.repo), "--query", "anything")
        self.assertFalse(found["cache_present"])
        self.assertEqual(found["count"], 0)
        verified = self.run_cache("verify", "--root", str(self.repo))
        self.assertFalse(verified["cache_present"])
        self.assertFalse((self.repo / ".research-cache").exists())

    def test_malformed_artifact_entry_is_not_reported_as_an_orphan(self) -> None:
        digest = self.add_fixture(no_extract=True)["record"]["sha256"]
        record_path = self.records_dir() / f"{digest}.json"
        record = json.loads(record_path.read_text(encoding="utf-8"))
        record["pdf"] = "not-a-dict"
        record_path.write_text(json.dumps(record), encoding="utf-8")

        verified = self.run_cache("verify", "--root", str(self.repo), expected=1)
        issues = [item["issue"] for item in verified["issues"]]
        self.assertIn("invalid pdf entry in cache record", issues)
        self.assertNotIn("orphaned artifact", issues)

        # The same record must not crash a lookup either.
        found = self.run_cache("find", "--root", str(self.repo), "--query", "Fixture")
        self.assertEqual(found["count"], 1)
        self.assertIsNone(found["matches"][0]["pdf_path"])
        self.assertIn("invalid pdf entry in cache record", found["matches"][0]["issues"])

    def test_stray_artifact_is_still_reported_as_an_orphan(self) -> None:
        self.add_fixture(no_extract=True)
        (self.repo / ".research-cache/literature/text/deadbeef.txt").write_text("x", encoding="utf-8")
        verified = self.run_cache("verify", "--root", str(self.repo), expected=1)
        self.assertEqual(
            [item for item in verified["issues"] if item["issue"] == "orphaned artifact"],
            [{"path": "text/deadbeef.txt", "issue": "orphaned artifact"}],
        )

    def test_unreadable_record_does_not_abort_a_search(self) -> None:
        self.add_fixture(no_extract=True)
        self.add_pdf("second", "another fixture", "doi:10.1000/second")
        broken = self.records_dir() / f"{'a' * 64}.json"
        broken.write_text("not json", encoding="utf-8")

        found = self.run_cache("find", "--root", str(self.repo), "--query", "Fixture")
        self.assertEqual(found["count"], 1)
        self.assertEqual([item["record"] for item in found["unreadable_records"]], [broken.name])

    def test_find_by_identifier_honours_limit(self) -> None:
        for index in (1, 2, 3):
            self.add_pdf(f"version-{index}", f"body {index}", f"arxiv:2401.09999v{index}")
        unbounded = self.run_cache("find", "--root", str(self.repo), "--id", "arxiv:2401.09999v9")
        self.assertEqual(unbounded["count"], 3)
        bounded = self.run_cache(
            "find", "--root", str(self.repo), "--id", "arxiv:2401.09999v9", "--limit", "1"
        )
        self.assertEqual(bounded["count"], 1)

    def test_text_tool_requires_text_on_every_path(self) -> None:
        self.add_fixture()
        process = self.invoke(
            "add", "--root", str(self.repo), "--pdf", str(self.pdf), "--id", "doi:10.1000/abc",
            "--retention-basis", "test fixture", "--text-tool", "other-extractor",
        )
        self.assertEqual(process.returncode, CACHE.EXIT_ERROR)
        self.assertIn("--text-tool requires --text", json.loads(process.stdout)["error"])

    def test_metadata_conflict_needs_an_explicit_override(self) -> None:
        self.add_fixture(no_extract=True)
        conflicting = [
            "add", "--root", str(self.repo), "--pdf", str(self.pdf),
            "--id", "doi:10.1000/abc", "--title", "Fixture Paper (revised)",
            "--retention-basis", "test fixture", "--no-extract",
        ]
        refused = self.run_cache(*conflicting, expected=CACHE.EXIT_ERROR)
        self.assertIn("--replace-metadata", refused["error"])
        replaced = self.run_cache(*conflicting, "--replace-metadata")
        self.assertEqual(replaced["record"]["title"], "Fixture Paper (revised)")

    def test_refuses_to_write_an_artifact_git_already_tracks(self) -> None:
        digest = self.add_fixture(no_extract=True)["record"]["sha256"]
        artifact = f".research-cache/literature/pdf/{digest}.pdf"
        subprocess.run(["git", "-C", str(self.repo), "add", "-f", artifact], check=True)
        subprocess.run(
            ["git", "-C", str(self.repo), "-c", "user.email=t@example.invalid",
             "-c", "user.name=Test", "commit", "-qm", "track artifact"],
            check=True,
        )
        refused = self.run_cache(
            "add", "--root", str(self.repo), "--pdf", str(self.pdf), "--id", "doi:10.1000/abc",
            "--retention-basis", "test fixture", "--no-extract",
            expected=CACHE.EXIT_ERROR,
        )
        self.assertIn("because Git does not ignore it", refused["error"])

    def test_snippet_stays_bounded_and_shows_a_long_match(self) -> None:
        query = "the composite of two left exact functors between abelian categories " * 3
        text = f"{'lead ' * 40}{query}{' trail' * 40}"
        snippet = CACHE.bounded_snippet(" ".join(text.split()), " ".join(query.split()))
        self.assertIsNotNone(snippet)
        self.assertLessEqual(len(snippet), 260)
        self.assertIn("the composite of two left exact", snippet)
        self.assertIn("abelian categories", snippet)

    def test_date_checked_uses_utc(self) -> None:
        record = self.add_fixture(no_extract=True)["record"]
        self.assertEqual(record["date_checked"], CACHE.utc_today())
        self.assertTrue(record["updated_at"].startswith(record["date_checked"]))

    def test_unexpected_failure_uses_a_distinct_exit_status(self) -> None:
        with mock.patch.object(CACHE, "open_cache", side_effect=ValueError("boom")):
            status = CACHE.main(["find", "--root", str(self.repo), "--query", "x"])
        self.assertEqual(status, CACHE.EXIT_INTERNAL)
        self.assertNotEqual(status, CACHE.EXIT_INVALID)


if __name__ == "__main__":
    unittest.main()
