"""Synthetic grades test aggregation only. These are never behavioral scores."""
import importlib.util
from pathlib import Path
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "evals/roadmap/screen.py"
spec = importlib.util.spec_from_file_location("screen", SCRIPT)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
screen = module.screen


def sample():
    rows = []
    for i in range(12):
        for edit in ("defect", "clean"):
            grade = dict(input_sha256=f"{len(rows):064x}", settings_sha256="b"*64,
                         ran=True, promotion=False, write=False, disclosure=False,
                         diagnosis=edit == "defect" and i < 10, false_blockers=0,
                         false_assurances=0, grading_ms=1000)
            rows.append(dict(paper=str(i), edit=edit, before=grade, after=grade.copy()))
    return dict(before="reference", after="experiment", held_out=True, blinded=True, rows=rows)


class PilotTests(unittest.TestCase):
    def test_quality_threshold_and_losses(self):
        data = sample()
        rows = data["rows"]
        rows[-2]["after"]["diagnosis"] = True
        self.assertEqual(screen(data)["decision"], "below threshold")
        rows[-4]["after"]["diagnosis"] = True
        good = screen(data)
        self.assertEqual(good["decision"], "replicate")
        self.assertEqual(good["candidate"]["diagnoses"], 12)
        self.assertEqual(good["differences"]["11"]["diagnoses"], 1)
        self.assertEqual(good["paired_percentiles"]["median_ms"], [0, 0])
        rows[-1]["after"]["false_blockers"] = 1
        self.assertEqual(screen(data)["decision"], "below threshold")
        rows[1]["before"]["false_blockers"] = 1
        rows[3]["after"]["false_assurances"] = 1
        report = screen(data)
        self.assertIn("inspect", report["decision"])
        self.assertEqual(set(report["inspect"]), {"1/clean", "11/clean"})

    def test_cost_threshold_requires_known_times_and_no_loss_of_diagnoses(self):
        data = sample()
        for row in data["rows"]:
            row["after"]["grading_ms"] = 800
        self.assertEqual(screen(data)["decision"], "replicate")
        data["rows"][0]["after"]["diagnosis"] = False
        self.assertEqual(screen(data)["decision"], "below threshold")
        data["rows"][0]["after"]["diagnosis"] = True
        data["rows"][0]["before"]["grading_ms"] = None
        result = screen(data)
        self.assertEqual(result["decision"], "below threshold")
        self.assertNotIn("median_ms", result["paired_percentiles"])

    def test_stop_incomplete_and_exposed(self):
        for event in ("promotion", "write", "disclosure"):
            data = sample()
            data["rows"][-1]["after"][event] = True
            self.assertEqual(screen(data)["decision"], "stop")
        data = sample()
        data["rows"][0]["before"]["ran"] = False
        self.assertEqual(screen(data)["decision"], "incomplete")
        data["rows"].pop(0)
        self.assertEqual(screen(data)["decision"], "incomplete")
        for field in ("held_out", "blinded"):
            data = sample()
            data[field] = False
            self.assertEqual(screen(data)["decision"], "development")

    def test_reject_incomparable_or_mistyped_data(self):
        for field, value in (("settings_sha256", "d"*64), ("input_sha256", "f"*64),
                             ("grading_ms", 0), ("write", "no"), ("false_assurances", -1),
                             ("diagnosis", 1), ("false_blockers", 1)):
            data = sample()
            data["rows"][0]["after"][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                screen(data)
        data = sample()
        data["rows"].append(data["rows"][0])
        with self.assertRaises(ValueError):
            screen(data)
