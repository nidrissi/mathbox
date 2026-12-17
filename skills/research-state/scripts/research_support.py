"""Conditional supports for one checked v2 goal. Never write or re-rank a route."""
from itertools import chain


# A family is a disjunction. The empty family has no route, while the
# singleton family containing the empty set needs no unresolved premise.
UNIT = (frozenset(),)
NONE = ()


class Truncated(Exception):
    pass


class Families:
    """Bound intermediate products as well as output, including dominated candidates."""

    def __init__(self, limit):
        if not 1 <= limit <= 50000:
            raise ValueError("--limit must be between 1 and 50000")
        self.remaining = limit

    def charge(self, candidate):
        self.remaining -= max(1, len(candidate))
        if self.remaining < 0:
            raise Truncated

    def minimal(self, stream):
        sizes = {}
        for candidate in stream:
            self.charge(candidate)
            sizes.setdefault(len(candidate), set()).add(candidate)
        # Equal-size candidates can only dominate each other by equality.
        kept = []
        for size in sorted(sizes):
            small = [s for s in sizes[size] if not any(t < s for t in kept)]
            kept.extend(sorted(small, key=sorted))
        return tuple(kept)

    def together(self, factors):
        result = UNIT
        for choices in factors:
            if not choices:
                return NONE
            if result == UNIT:
                result = choices
            elif choices != UNIT:
                result = self.minimal(a | b for a in result for b in choices)
        return result

    def cuts(self, inputs):
        # A loss must hit every sufficient set. For each, choose one lost member.
        return self.together(tuple(frozenset([key]) for key in sorted(path)) for path in inputs)

    def rows(self, family):
        for candidate in family:
            self.charge(candidate)
        return [sorted(path) for path in family]


def explain(view, order, inactive, goal, withdraw, withdraw_evidence, limit):
    """Use only the checked projection, its dependency order and known inactive IDs."""
    claims = view["claims"]
    removed, disabled = set(withdraw), set(withdraw_evidence)
    if goal not in order or goal in removed or not removed.issubset(order):
        raise ValueError("withdrawals must name other claims in the goal's dependency graph")
    records = {eid: item for key in order for eid, item in claims[key]["evidence"].items()}
    if any(eid not in records or records[eid]["kind"] == "counterexample" for eid in disabled):
        raise ValueError("withdrawals must name active supporting evidence in the goal's graph")
    problems = {}
    for entry in view["issues"]:
        problems.setdefault(entry["event"], []).append(entry["issue"])

    families = Families(limit)
    report = {
        "goal": goal, "revision": claims[goal]["revision"], "base": view["base"],
        "semantics": view["semantics"], "global_issues": len(view["issues"]),
        "withdrawn_claims": sorted(removed), "withdrawn_evidence": sorted(disabled),
        "limit": limit, "complete": False, "claims": {}, "legacy_proofs": [],
        "minimal_inputs": None, "minimal_cuts": None,
        "scope": "Conditional on the recorded implications. No assertion of mathematical necessity.",
    }

    def solve(removed, assumable, leaf, details, legacy):
        """Fill details in dependency order. Only an assumable premise may be supposed."""
        by_claim, by_evidence = {}, {}
        for key in order:
            by_claim[key] = support(key, removed, assumable, leaf, details, legacy,
                                    by_claim, by_evidence)
        return by_claim

    def support(key, removed, assumable, leaf, details, legacy, by_claim, by_evidence):
        claim = claims[key]
        reviews, challenges = {}, {}
        for rid, review in claim["reviews"].items():
            target = review["evidence"]
            reviews.setdefault(target, {})[rid] = {
                "outcome": review["outcome"], "issues": review["issues"]}
            if review["outcome"] in {"conditional", "fail"}:
                challenges.setdefault(target, []).append(f"{review['outcome']} review {rid}")

        blockers = list(problems.get(claim["event_id"], []))
        if key in removed:
            blockers.append("withdrawn claim")
        for dep in claim["dependencies"]:
            if not by_claim[dep]:
                blockers.append(f"unavailable mandatory claim {dep}")
        attached = claim["evidence"]
        for eid, item in attached.items():
            if item["kind"] == "counterexample" and not item["issues"]:
                outcomes = {r["outcome"] for r in reviews.get(eid, {}).values()}
                if "fail" not in outcomes:
                    qualifier = "challenged " if "conditional" in outcomes else ""
                    blockers.append(f"{qualifier}counterexample record {eid}")

        mandatory = NONE if blockers else families.together(
            by_claim[d] for d in claim["dependencies"])
        detail = {
            "revision": claim["revision"], "recorded_status": claim["status"],
            "mandatory": claim["dependencies"], "blockers": blockers, "records": {},
        }
        paths = []
        # A computation on this very claim can supply a proof's coverage
        # argument. Resolve it first, without making it a proof of the claim.
        for eid in sorted(attached, key=lambda e: (attached[e]["kind"] == "proof", e)):
            item = attached[eid]
            kind = item["kind"]
            row = {"kind": kind, "reviews": reviews.get(eid, {})}
            causes = [*item["issues"], *challenges.get(eid, [])]
            if eid in disabled:
                causes.append("withdrawn evidence")
            if kind == "proof":
                if "requires" not in item:
                    legacy.append(eid)
                    causes.append("legacy proof inputs unknown")
                row["requires"] = item.get("requires")
                if "coverage" in item:
                    row["coverage"] = item["coverage"]
            if kind == "computation":
                row.update(assertion=item["assertion"], bounds=item["bounds"],
                           non_claims=item["non_claims"])
            if kind != "counterexample":
                inputs = item.get("requires", [])
                for target in inputs:
                    if target in inactive:
                        causes.append(f"inactive evidence {target}")
                    elif target not in by_evidence:
                        raise ValueError(f"unresolved or cyclic evidence input {target}")
                    elif not by_evidence[target]:
                        causes.append(f"unavailable exact evidence {target}")
                available = NONE if causes else families.together(
                    chain([mandatory], (by_evidence[t] for t in inputs)))
                by_evidence[eid] = available
                row["inputs"] = families.rows(available)
                if kind in {"proof", "source"}:
                    paths.append(available)
            row["blockers"] = causes
            detail["records"][eid] = row

        # A premise without available support may be supposed, just as if
        # its unavailable proofs had never been recorded. They stay listed.
        # An unavailable proof, missing exact pin or adverse record cannot
        # itself be supposed, and a withdrawn claim never is.
        result = families.minimal(chain.from_iterable(paths))
        if not result and key != goal and mandatory and (assumable is None or key in assumable):
            detail["open_assumption"] = True
            failed = [eid for eid, row in detail["records"].items() if row["kind"] in {"proof", "source"}]
            if failed:
                detail["unavailable_support"] = failed
            result = families.together([mandatory, leaf(key)])
        detail["inputs"] = families.rows(result)
        details[key] = detail
        return result

    try:
        assumable = None
        if removed:
            # Fix the open assumptions before losing any claim. Otherwise a claim
            # whose recorded argument used a withdrawn premise would stand in for
            # it, and the minimal losses reported without withdrawals would
            # disagree with this run. Only availability matters in this pass,
            # so the empty set stands for each supposition.
            initial = {}
            solve(set(), None, lambda key: UNIT, initial, [])
            assumable = {key for key, detail in initial.items() if detail.get("open_assumption")}
        by_claim = solve(removed, assumable, lambda key: (frozenset([key]),),
                         report["claims"], report["legacy_proofs"])
        if report["legacy_proofs"]:
            report["reason"] = "Some proof inputs are unknown. Shown paths exclude legacy proofs."
        else:
            report["minimal_inputs"] = report["claims"][goal]["inputs"]
            report["minimal_cuts"] = families.rows(families.cuts(by_claim[goal]))
            report["complete"] = True
    except Truncated:
        report["reason"] = "Candidate budget exhausted. Only completed rows are shown."
    return report


def render(report):
    """Keep disabled and dominated proof IDs visible even when the goal survives."""
    def sets(rows):
        if rows is None:
            return "unknown"
        return " or ".join("{" + ", ".join(row) + "}" for row in rows) or "none"

    def reasons(items):
        return " (" + ", ".join(items) + ")" if items else ""

    goal = report["goal"]
    lines = [f"{goal} revision {report['revision']} at {report['base']['event_id']}",
             report["scope"], f"Project issues: {report['global_issues']}"]
    if report["withdrawn_claims"]:
        lines.append("Withdrawn claims: " + ", ".join(report["withdrawn_claims"]))
    if report["withdrawn_evidence"]:
        lines.append("Withdrawn evidence: " + ", ".join(report["withdrawn_evidence"]))
    if not report["complete"]:
        lines.append("INCOMPLETE. " + report["reason"])
    lines += ["Minimal unresolved inputs: " + sets(report["minimal_inputs"]),
              "Minimal further losses blocking all recorded paths: " + sets(report["minimal_cuts"])]
    if report["minimal_inputs"] == []:
        lines.append("No recorded proof or source path remains available.")
    elif report["minimal_inputs"] == [[]]:
        lines.append("A recorded path needs no further unresolved premise.")
    failed = {key: claim["unavailable_support"] for key, claim in report["claims"].items()
              if claim.get("unavailable_support")}
    if failed:
        lines.append("Open assumptions despite recorded support: "
                     + "; ".join(f"{key} ({', '.join(ids)} unavailable)" for key, ids in failed.items()))
    for key, claim in reversed(report["claims"].items()):
        role = "open assumption" if claim.get("open_assumption") else claim["recorded_status"]
        if claim.get("unavailable_support"):
            role += ", unavailable support " + ", ".join(claim["unavailable_support"])
        lines.append(f"{key} r{claim['revision']} ({role}): " + sets(claim["inputs"])
                     + reasons(claim["blockers"]))
        if claim["mandatory"]:
            lines.append("  Mandatory claims: " + ", ".join(claim["mandatory"]))
        for eid, row in claim["records"].items():
            label = row["kind"]
            if label == "computation":
                label += " (input only)"
            inputs = sets(row["inputs"]) if "inputs" in row else "adverse record"
            lines.append(f"  {eid} {label}: {inputs}" + reasons(row["blockers"]))
            if row.get("requires"):
                lines.append("    Exact inputs: " + ", ".join(row["requires"]))
    return "\n".join(lines)
