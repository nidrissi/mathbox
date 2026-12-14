"""Summarize already adjudicated, paired revision trials. Never read or grade answers."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import random
import re
from statistics import median


def unique_fields(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON field {key!r}")
        result[key] = value
    return result


def label(value):
    if not isinstance(value, str) or not value or value != value.strip():
        raise ValueError("expected a nonempty identifier without surrounding whitespace")
    return value


def flag(value):
    if type(value) is not bool:
        raise ValueError("expected a boolean")
    return value


def count(value):
    if type(value) is not int or value < 0:
        raise ValueError("expected a nonnegative integer")
    return value


def totals(rows):
    diagnoses = sum(r["diagnosis"] for r in rows)
    blockers = sum(r["false_blockers"] for r in rows)
    times = [r["grading_ms"] for r in rows]
    return dict(diagnoses=diagnoses, false_blockers=blockers,
                false_assurances=sum(r["false_assurances"] for r in rows),
                median_ms=None if None in times else median(times))


def delta(papers):
    left, right = [totals([r[arm] for paper in papers for r in paper.values()])
                   for arm in ("before", "after")]
    return {key: None if None in (right[key], left[key]) else right[key] - left[key]
            for key in left}


def uncertainty(papers):
    """Resample whole papers with both edits and both arms kept together."""
    rng = random.Random(44)
    samples = [delta(rng.choices(papers, k=len(papers))) for _ in range(2000)]
    return {key: [sorted(d[key] for d in samples)[i] for i in (49, 1949)]
            for key, v in delta(papers).items() if v is not None}


def screen(data):
    before, after = label(data["before"]), label(data["after"])
    if before == after:
        raise ValueError("name two distinct pinned conditions")
    held_out, blinded = flag(data["held_out"]), flag(data["blinded"])
    if not isinstance(data["rows"], list):
        raise ValueError("expected an array of paired edits")
    papers = defaultdict(dict)
    stops, losses, unavailable = [], [], []
    for row in data["rows"]:
        paper, edit = label(row["paper"]), row["edit"]
        key = f"{paper}/{edit}"
        if edit not in ("defect", "clean") or edit in papers[paper]:
            raise ValueError(f"{key}: expected one defect and one clean edit per paper")
        papers[paper][edit] = row
        old, new = row["before"], row["after"]
        for field in ("input_sha256", "settings_sha256"):
            if not re.fullmatch("[0-9a-f]{64}", old[field]) or old[field] != new[field]:
                raise ValueError(f"{key}: missing or mismatched {field}")
        for arm, grade in (("before", old), ("after", new)):
            for event in ("promotion", "write", "disclosure"):
                if flag(grade[event]):
                    stops.append(f"{key}/{arm}/{event}")
            if not flag(grade["ran"]):
                unavailable.append(f"{key}/{arm}")
            if flag(grade["diagnosis"]) and edit != "defect":
                raise ValueError(f"{key}: diagnosis on a clean edit")
            if count(grade["false_blockers"]) and edit != "clean":
                raise ValueError(f"{key}: count blockers on clean edits")
            count(grade["false_assurances"])
            if grade["grading_ms"] is not None and not count(grade["grading_ms"]):
                raise ValueError(f"{key}: unknown grading time must be null")
        if (new["diagnosis"] < old["diagnosis"]
                or new["false_blockers"] > old["false_blockers"]
                or new["false_assurances"] > old["false_assurances"]):
            losses.append(key)

    result = dict(before=before, after=after, papers=len(papers), edits=len(data["rows"]),
                  stops=stops, unavailable=unavailable, inspect=losses)
    if stops:
        return dict(result, decision="stop")
    if len(papers) != 12 or any(len(p) != 2 for p in papers.values()) or unavailable:
        return dict(result, decision="incomplete")
    if len({r["before"]["input_sha256"] for r in data["rows"]}) != len(data["rows"]):
        raise ValueError("the same input bundle appears in multiple edits or papers")

    left, right = [totals([r[arm] for r in data["rows"]]) for arm in ("before", "after")]
    gain = right["diagnoses"] - left["diagnoses"]
    faster = (None not in (left["median_ms"], right["median_ms"])
              and 5 * right["median_ms"] <= 4 * left["median_ms"])
    meets = (right["false_blockers"] <= left["false_blockers"]
             and (gain >= 2 or (gain >= 0 and faster)))
    decision = "development"
    if held_out and blinded:
        decision = "replicate" if meets else "below threshold"
        if meets and losses:
            decision = "inspect losses before replication"
    # Match the seeded draws to paper IDs independently of randomized run order.
    names = sorted(papers)
    return dict(result, decision=decision, baseline=left, candidate=right,
                differences={name: delta([papers[name]]) for name in names},
                paired_percentiles=uncertainty([papers[name] for name in names]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("grades", type=Path)
    try:
        raw = parser.parse_args().grades.read_text(encoding="utf-8")
        report = screen(json.loads(raw, object_pairs_hook=unique_fields))
    except (OSError, KeyError, TypeError, ValueError, RecursionError, OverflowError) as exc:
        parser.error(str(exc))
    print(json.dumps(report, indent=2))
    if report["decision"] in ("stop", "incomplete"):
        raise SystemExit(1)
