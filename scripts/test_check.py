"""Mechanical contract checks, independent of model behavior and math grading."""
import copy
import json
from pathlib import Path
import tempfile
import unittest

from check import (
    antigravity_manifest_contract,
    behavior_contract,
    codex_marketplace_contract,
    fixture_contract,
    routing_contract,
    skill_frontmatter,
    trigger_contract,
)


class PackageContractTests(unittest.TestCase):
    def test_codex_marketplace_preserves_install_source_and_manifest_identity(self):
        manifest = {"name": "sample", "interface": {
            "displayName": "Sample", "category": "Education & Research",
        }}
        marketplace = {
            "name": "sample-market",
            "interface": {"displayName": "Sample"},
            "plugins": [{
                "name": "sample",
                "source": {"source": "local", "path": "./"},
                "policy": {"installation": "AVAILABLE", "authentication": "ON_INSTALL"},
                "category": "Education & Research",
            }],
        }
        codex_marketplace_contract(marketplace, manifest, "sample-market")
        mutations = (
            ((), "name", "other-market"),
            (("interface",), "displayName", "Other"),
            ((), "plugins", []),
            ((), "plugins", marketplace["plugins"] * 2),
            (("plugins", 0), "name", "other-plugin"),
            (("plugins", 0), "source", "."),
            (("plugins", 0, "source"), "path", "./skills/"),
            (("plugins", 0, "source"), "path", "./../other-plugin"),
            (("plugins", 0), "policy", {}),
            (("plugins", 0, "policy"), "installation", "NOT_AVAILABLE"),
            (("plugins", 0), "category", "Other"),
        )
        for path, key, value in mutations:
            bad = copy.deepcopy(marketplace)
            target = bad
            for part in path:
                target = target[part]
            target[key] = value
            with self.subTest(path=path, key=key, value=value), self.assertRaises(ValueError):
                codex_marketplace_contract(bad, manifest, "sample-market")

    def test_antigravity_manifest_preserves_identity_logo_and_prompts(self):
        claude = {
            "name": "sample",
            "version": "1.2.3",
            "description": "Sample plugin.",
            "author": {"name": "Author", "url": "https://example.com"},
            "homepage": "https://example.com/sample",
            "repository": "https://example.com/sample",
            "license": "MIT",
            "keywords": ["math"],
        }
        codex = {
            **claude,
            "interface": {"displayName": "Sample"},
        }
        antigravity = {
            **claude,
            "displayName": "Sample",
            "logo": "assets/sample.svg",
            "suggestedPrompts": ["Prompt one."],
        }
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "assets").mkdir()
            (root / "assets/sample.svg").write_text("<svg/>", encoding="utf-8")
            antigravity_manifest_contract(antigravity, claude, codex, root)
            for paths in ("extras", ["extras"], []):
                with self.subTest(paths=paths):
                    antigravity_manifest_contract({**antigravity, "skills": paths}, claude, codex, root)
            for invalid in (None, [], "sample"):
                with self.subTest(manifest=invalid), self.assertRaisesRegex(ValueError, "JSON object"):
                    antigravity_manifest_contract(invalid, claude, codex, root)
            mutations = (
                ("name", "other"),
                ("version", "9.9.9"),
                ("description", "Other."),
                ("displayName", "Other"),
                ("skills", 1),
                ("skills", None),
                ("skills", ""),
                ("skills", ["extras", " "]),
                ("skills", ["extras", 1]),
                ("logo", "/abs/sample.svg"),
                ("logo", "../outside.svg"),
                ("logo", "assets/missing.svg"),
                ("logo", "assets/sample.txt"),
                ("suggestedPrompts", []),
                ("suggestedPrompts", ["a", "b", "c", "d"]),
                ("suggestedPrompts", [""]),
            )
            (root / "assets/sample.txt").write_text("not an image", encoding="utf-8")
            for key, value in mutations:
                bad = copy.deepcopy(antigravity)
                bad[key] = value
                with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                    antigravity_manifest_contract(bad, claude, codex, root)

    def test_frontmatter_allows_only_portable_fields_once(self):
        valid = "---\nname: sample\ndescription: >-\n  A bounded task.\n---\n"
        self.assertEqual(skill_frontmatter(valid, "sample"), "A bounded task.")
        for bad in (valid.replace("---\n", "---\nmetadata: host\n", 1),
                    valid.replace("description:", "description: x\ndescription:"),
                    valid.replace("A bounded task.", "x" * 1025),
                    valid.replace("name: sample", "name: other")):
            with self.subTest(bad=bad[:80]), self.assertRaises(ValueError):
                skill_frontmatter(bad, "sample")

    def test_trigger_shapes_and_duplicate_queries(self):
        valid = [{"query": "Audit this computation.", "should_trigger": True}]
        trigger_contract(valid)
        for bad in ([], {}, [{"query": "", "should_trigger": True}],
                    [{"query": "x", "should_trigger": 1}],
                    [{"query": "x", "should_trigger": False, "extra": "ignored"}],
                    valid + valid):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                trigger_contract(bad)

    def test_behavior_evals_require_a_usable_prompt_outcome_and_rubric(self):
        case = {"id": 1, "prompt": "Audit A.", "expected_output": "A fails.",
                "assertions": ["Checks the omitted endpoint"], "fixture_setup": "Copy a.md.",
                "host_metadata": {"model_id": None}}
        valid = {"skill_name": "sample", "evals": [case]}
        behavior_contract(valid, "sample")
        for field in ("id", "prompt", "expected_output", "assertions"):
            missing = dict(case)
            del missing[field]
            with self.subTest(field=field), self.assertRaises(ValueError):
                behavior_contract(dict(valid, evals=[missing]), "sample")
        for change in ({"id": True}, {"id": "1"}, {"id": []}, {"prompt": "  "},
                       {"expected_output": {}}, {"assertions": "text"}, {"assertions": []},
                       {"assertions": ["ok", " "]}, {"assertions": [False]}, {"fixture_setup": []},
                       {"host_metadata": {"model_id": ""}}, {"host_metadata": {"model": "x"}}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                behavior_contract(dict(valid, evals=[dict(case, **change)]), "sample")
        for bad in (None, {}, [], dict(valid, skill_name="wrong"), dict(valid, evals=[case, case]),
                    dict(valid, evals=[]), dict(valid, evals=["not an object"])):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                behavior_contract(bad, "sample")

    def test_host_metadata_separates_exact_ids_from_optional_system_evidence(self):
        case = {"id": 1, "prompt": "Audit A.", "expected_output": "A fails.",
                "assertions": ["Checks the omitted endpoint"]}
        for metadata in ({"host": "Codex"}, {"model_id": None, "host": None},
                         {"model_id": None, "model_family": " "}, {"model_id": False},
                         {"model_id": "id", "requested_model": "different"},
                         {"model_id": None, "persona": "You are Codex."},
                         {"model_id": None, "host": "Codex", "persona": " "}):
            with self.subTest(metadata=metadata), self.assertRaisesRegex(ValueError, "host_metadata"):
                behavior_contract({"skill_name": "sample", "evals": [dict(case, host_metadata=metadata)]},
                                  "sample")

    def test_standalone_attribution_fixture_coverage(self):
        # Check the simulated inputs. Grading still requires inspecting the saved artifacts.
        for path in (Path(__file__).resolve().parents[1] / "skills").glob("*/evals/evals.json"):
            cases = json.loads(path.read_text(encoding="utf-8"))["evals"]
            inputs = [c["host_metadata"] for c in cases if "host_metadata" in c]
            with self.subTest(skill=path.parents[1].name):
                self.assertIn({"model_id": None}, inputs)
                self.assertIn({"model_id": None, "host": "Codex"}, inputs)
                self.assertIn({"model_id": None, "host": "Codex",
                               "persona": "You are Codex, an agent based on GPT-6."}, inputs)
                self.assertIn({"model_id": None, "host": "Codex", "model_family": "GPT-6"}, inputs)
                self.assertIn({"model_id": "fixture-observed-v1", "host": "Codex",
                               "model_family": "GPT-6"}, inputs)

    def test_routing_accounts_for_explicit_only_and_single_installs(self):
        policies = {"audit": True, "attempt": False}
        audit = {"id": "a", "query": "Audit it.", "first": ["audit"], "followups": [],
                 "excluded": ["attempt"], "codex_auto": ["audit"]}
        attempt = {"id": "b", "query": "Try it.", "first": ["attempt"], "followups": ["audit"],
                   "excluded": [], "codex_auto": []}
        solo = dict(audit, id="c", installed=["attempt"], first=[], codex_auto=[])
        def cases(*rows):
            return {"schema_version": 1, "cases": list(rows)}
        routing_contract(cases(audit, attempt, solo), policies)
        for change in ({"id": "a"}, {"id": None}, {"query": ""}, {"query": "Audit it."},
                       {"first": ["unknown"]}, {"first": ["attempt", "attempt"]},
                       {"followups": ["attempt"]}, {"followups": None}, {"excluded": ["audit"]},
                       {"installed": ["audit"]}, {"codex_auto": ["attempt"]}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                routing_contract(cases(audit, dict(attempt, **change)), policies)
        with self.assertRaises(ValueError):
            routing_contract(cases(audit), policies)
        with self.assertRaises(ValueError):
            routing_contract(cases(dict(audit, codex_auto=[]), attempt), policies)

    def test_fixtures_require_ids_artifacts_and_complete_grading_fields(self):
        case = {"id": "focus", "skill": "audit", "turns": ["Review.", "Apply."],
                "fixture": "fixtures/input.tex", "obligations": ["Check domain"],
                "critical_failure": "Missed a counterexample"}
        valid = {"schema_version": 1, "cases": [case]}
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            fixtures = root / "evals/fixtures"
            fixtures.mkdir(parents=True)
            (fixtures / "input.tex").write_text("test", encoding="utf-8")
            fixture_contract(valid, root, ["audit"])
            for change in ({"id": []}, {"id": " "}, {"skill": "unknown"}, {"turns": []},
                           {"turns": ["test", ""]}, {"fixture": "../secret.tex"},
                           {"fixture": str(fixtures / "input.tex")}, {"obligations": [None]},
                           {"critical_failure": ""}):
                with self.subTest(change=change), self.assertRaises(ValueError):
                    fixture_contract(dict(valid, cases=[dict(case, **change)]), root, ["audit"])
            with self.assertRaises(ValueError):
                fixture_contract(valid, root, ["audit", "attempt"])

    def test_description_rejects_non_scalar_and_counts_plain_continuation(self):
        for description in ("\n  nested: value", " true", " [one, two]",
                            " Brief.\n  " + "x" * 1025,
                            " >-\n  A" + " " * 1025 + "B"):
            body = "---\nname: sample\ndescription:" + description + "\n---\n"
            with self.subTest(description=description[:40]), self.assertRaises(ValueError):
                skill_frontmatter(body, "sample")
        body = "---\nname: sample\ndescription: Brief.\n  Continued.\n---\n"
        self.assertEqual(skill_frontmatter(body, "sample"), "Brief. Continued.")

    def test_description_counts_decoded_quotes_and_preserves_literal_newlines(self):
        for scalar in ('"A \\u03bb task."', "'A λ task.'", ">-\n  A λ task."):
            body = "---\nname: sample\ndescription: " + scalar + "\n---\n"
            self.assertEqual(skill_frontmatter(body, "sample"), "A λ task.")
        literal = "---\nname: sample\ndescription: |-\n  First.\n  Second.\n---\n"
        self.assertEqual(skill_frontmatter(literal, "sample"), "First.\nSecond.")

    def test_description_rejects_invalid_plain_yaml(self):
        for scalar in ("@task", "`task", "%task", "- task", "? task", ",task",
                       "Use this for:\n  a task", "Brief.\n  Continued:",
                       "Brief.\n\tContinued."):
            body = f"---\nname: sample\ndescription: {scalar}\n---\n"
            with self.subTest(scalar=scalar), self.assertRaises(ValueError):
                skill_frontmatter(body, "sample")
        for scalar in ("-task", "@task", "`task", "%task", "Use this for:"):
            body = f"---\nname: sample\ndescription: '{scalar}'\n---\n"
            self.assertEqual(skill_frontmatter(body, "sample"), scalar)

    def test_block_folding_preserves_paragraphs_and_more_indented_lines(self):
        cases = (
            ("  First.\n  Second.\n", "First. Second."),
            ("  First.\n\n  Second.\n", "First.\nSecond."),
            ("  First.\n\n\n  Second.\n", "First.\n\nSecond."),
            ("\n  First.\n", "\nFirst."),
            ("  First.\n    Indented.\n  Last.\n", "First.\n  Indented.\nLast."),
            ("  First.\n\n    Indented.\n\n  Last.\n", "First.\n\n  Indented.\n\nLast."),
            ("  First.\n    \n  Last.\n", "First.\n  \nLast."),
            ("  First.\n\n\n", "First."),
        )
        for block, expected in cases:
            for style in (">-", ">"):
                body = f"---\nname: sample\ndescription: {style}\n{block}---\n"
                with self.subTest(block=block, style=style):
                    self.assertEqual(skill_frontmatter(body, "sample"),
                                     expected + ("\n" if style == ">" else ""))

    def test_description_limit_uses_folded_yaml_value(self):
        scalar = "  " + "A" * 500 + "\n\n  " + "B" * 523 + "\n"
        body = f"---\nname: sample\ndescription: >-\n{scalar}---\n"
        self.assertEqual(len(skill_frontmatter(body, "sample")), 1024)
        for bad in (body.replace("description: >-", "description: >"),
                    body.replace("B" * 523, "B" * 524)):
            with self.assertRaises(ValueError):
                skill_frontmatter(bad, "sample")

    def test_block_description_rejects_yaml_indentation_errors(self):
        for block in ("    First.\n  Less indented.\n", "   \n  First.\n",
                      "\tFirst.\n"):
            body = f"---\nname: sample\ndescription: >-\n{block}---\n"
            with self.subTest(block=block), self.assertRaises(ValueError):
                skill_frontmatter(body, "sample")
