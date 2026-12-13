"""Read-only, evidence-scoped views of an already checked research projection."""

from collections import Counter


def relocation_counts(relocations):
    active = [r for r in relocations if r["active_pin"]]
    verified = [r for r in active if r["verification"] == "verified"]
    return {"active_references": len(active), "verified_references": len(verified),
            "failed_references": len(active) - len(verified),
            "inactive_references": len(relocations) - len(active),
            "verified_destinations": len({r["effective_path"] for r in verified})}


def run_attention(projection):
    """Runs a resuming agent must act on, with notes: live, stale, or unreconciled."""
    reconciled = {result for item in projection.get("reconciliations", [])
                  for result in item["results"]}
    attention = {}
    for key, run in projection.get("runs", {}).items():
        terminal = run["terminal"]
        notes = [f"result {terminal['event_id']} unreconciled"] \
            if terminal and terminal["event_id"] not in reconciled else []
        if not terminal or notes or run["status"] == "stale-result":
            attention[key] = notes
    return dict(sorted(attention.items(), key=lambda item: (
        projection["runs"][item[0]]["status"] != "stale-result", not item[1], item[0])))


def check_summary(projection, full=False):
    claims = projection["claims"]
    issues = projection["issues"]
    shown = issues if full else issues[:8]
    result = {"events": projection["events"], "claims": len(claims),
              "statuses": dict(sorted(Counter(c["status"] for c in claims.values()).items())),
              "review_statuses": dict(sorted(Counter(c["review"] for c in claims.values()).items())),
              "issue_count": len(issues), "issues": shown, "issues_omitted": len(issues) - len(shown),
              "detail_command": None if full else "--json check"}
    if projection.get("relocations"):
        result["relocation_counts"] = relocation_counts(projection["relocations"])
    return result


def clip(text, limit=180):
    return text if len(text) <= limit else text[:limit - 1] + "…"


def sample(key, items, limit):
    """Report every omission. None selects complete detail."""
    shown = items[:limit]
    return {key: shown, key + "_omitted": len(items) - len(shown)}


def locations(projection):
    return {(r["event"], r["slot"]): r["effective_path"] for r in projection.get("relocations", [])
            if r["active_pin"]}


def statement_location(claim, archives):
    statement = claim["statement_artifact"]
    path = archives.get((claim["event_id"], "statement_artifact"), statement["path"])
    return {"path": path, "locator": statement["locator"]}


def evidence_detail(eid, e, reviews, archives, *, full=False):
    """Preserve the edge to a review, even when its report has gone stale."""
    def describe(text):
        return text if full else clip(text)

    def pin(event, slot, artifact):
        path = artifact["path"]
        result = {"path": path}
        if (event, slot) in archives:
            result["effective_path"] = archives[event, slot]
        return result

    # Legacy journals can have irrelevant extras. Only interpret fields for this kind.
    fields = {"proof": ("coverage",), "source": ("identifier", "version", "locator", "translation"),
              "counterexample": ("hypothesis_check",), "computation": ("assertion", "bounds")}
    detail = {"event_id": eid, "kind": e["kind"], "claim": e["claim"],
              "revision": e["snapshot"][e["claim"]], "summary": describe(e["summary"]),
              "actor": e["actor"],
              **sample("issues", [describe(i) for i in e["issues"]], None if full else 2)}
    for field in fields[e["kind"]]:
        if field in e:
            detail[field] = describe(e[field])
    artifacts = [pin(eid, f"artifacts/{i}", a) for i, a in enumerate(e["artifacts"])]
    if e["kind"] == "computation":
        detail.update(sample("non_claims", [describe(n) for n in e["non_claims"]], None if full else 3))
        if "manifest" in e:
            artifacts.insert(0, pin(eid, "manifest", e["manifest"]))
            for field in ("manifest_inputs", "manifest_outputs"):
                artifacts.extend(pin(eid, f"{field}/{i}", a) for i, a in enumerate(e[field]))
    elif e["kind"] == "proof":
        for key in ("requires", "blocked_by_evidence"):
            if key in e:
                detail.update(sample(key, e[key], None if full else 6))
    detail.update(sample("artifacts", artifacts, None if full else 3))
    attached = [{"event_id": rid, "outcome": r["outcome"], "independent": r["independent"],
                 "actor": r["actor"], "summary": describe(r["summary"]),
                 "artifact": pin(rid, "artifact", r["artifact"]),
                 "issues": [describe(i) for i in r["issues"]]}
                for rid, r in reviews.items() if r["evidence"] == eid]
    attached.sort(key=lambda r: (r["outcome"] == "pass", not r["issues"],
                                 not r["independent"], r["event_id"]))
    detail["independent_pass"] = (
        not e["issues"] and not e.get("blocked_by_evidence")
        and all(r["outcome"] == "pass" for r in attached)
        and any(r["independent"] and not r["issues"] for r in attached))
    detail.update(sample("reviews", attached, None if full else 4))
    return detail


def claim_order(claims, goal):
    def priority(key):
        c = claims[key]
        return (key != goal, c["status"] != "disputed",
                not any(r["issues"] or r["outcome"] != "pass" for r in c["reviews"].values()),
                not c["blocked_by"], c["status"] not in {"stale", "counterexample-recorded", "conditional"},
                c["status"] in {"proof-recorded", "source-recorded"}, key)

    return sorted(claims, key=priority)


def claim_detail(key, claim, archives, focus):
    result = {"id": key, "status": claim["status"],
              **sample("blocked_by", claim["blocked_by"], 6)}
    if focus:
        for field in ("revision", "event_id", "statement", "hypotheses", "regime", "level"):
            result[field] = claim[field]
        if "statement_artifact" in claim:
            result["statement_artifact"] = statement_location(claim, archives)
        result["dependencies"] = claim["dependencies"]
    evidence = claim.get("evidence", {})
    challenges = {r["evidence"] for r in claim["reviews"].values()
                  if r["outcome"] != "pass" or r["issues"]}

    def priority(eid):
        e = evidence[eid]
        return (eid not in challenges, e["kind"] != "counterexample", not e["issues"],
                not e.get("blocked_by_evidence"), e["kind"] == "computation", -int(eid[1:]))

    ordered = sorted(evidence, key=priority)
    limit = 6 if focus else 1
    # Keep one representative per kind and leave the remaining slots for
    # challenges. Avoid showing only failed proofs when a direct one survives.
    if focus and len(ordered) > limit:
        first = {}
        challenged = {r["evidence"] for r in claim["reviews"].values() if r["outcome"] != "pass"}
        for eid in ordered:
            e = evidence[eid]
            blocked = eid in challenged or bool(e["issues"] or e.get("blocked_by_evidence"))
            first.setdefault((e["kind"], blocked), eid)
        representatives = {kind: eid for (kind, blocked), eid in first.items() if blocked}
        representatives.update({kind: eid for (kind, blocked), eid in first.items() if not blocked})
        chosen = set(representatives.values())
        chosen.update([eid for eid in ordered if eid not in chosen][:limit - len(chosen)])
        ordered = [eid for eid in ordered if eid in chosen]
    result["evidence"] = [evidence_detail(eid, evidence[eid], claim["reviews"], archives)
                          for eid in ordered[:limit]]
    result["evidence_omitted"] = len(evidence) - len(result["evidence"])
    result["challenges_omitted"] = len(challenges - set(ordered[:limit]))
    return result


def progress(projection, goal):
    """Last disposition per target. Keep conflicts independent of the last disposition."""
    latest, conflicts = {}, []
    for row in reversed(projection.get("reconciliations", [])):
        disposition = {key: row[key] for key in ("event_id", "route", "decision")}
        for target in row["resolves"]:
            latest.setdefault(target, dict(disposition, target=target, reason=clip(row["reason"]),
                                           next_question=clip(row["next_question"]),
                                           **sample("results", row["results"], 4)))
        if row["conflicts"]:
            conflicts.append(dict(disposition, **sample("conflicts", [clip(c) for c in row["conflicts"]], 3)))
    ordered = sorted(latest.values(), key=lambda item: item["target"] != goal)
    return {**sample("progress", ordered, 6), **sample("conflicts", conflicts, 6)}


def compact_view(projection, routes=None, closed=None, *, goal=None, global_issues=None, links=None):
    """Use one selection for the text brief and JSON clients. Keep the requested contract exact."""
    claims = projection["claims"]
    keys = claim_order(claims, goal)
    archives = locations(projection)
    issues = projection["issues"]
    ranks = {claims[key].get("event_id"): i for i, key in enumerate(keys)}
    for index, key in enumerate(keys):
        for eid in (*claims[key].get("evidence", {}), *claims[key]["reviews"]):
            ranks[eid] = index
    ordered_issues = sorted(issues, key=lambda i: ranks.get(i["event"], len(keys)))
    shown = [dict(i, issue=clip(i["issue"])) for i in ordered_issues[:8]]
    result = {"events": projection["events"], "goal": goal, "claim_count": len(keys),
              "statuses": dict(sorted(Counter(c["status"] for c in claims.values()).items())),
              "check": {"scope_issues": len(issues),
                        "global_issues": len(issues) if global_issues is None else global_issues},
              "issues": shown, "issues_omitted": len(issues) - len(shown),
              "route_context_count": len(projection["route_context"]),
              "claims": [claim_detail(key, claims[key], archives, key == goal) for key in keys[:10]],
              "claims_omitted": max(0, len(keys) - 10), **progress(projection, goal)}
    for field in ("semantics", "base"):
        if field in projection:
            result[field] = projection[field]
    if projection.get("relocations"):
        result["relocation_counts"] = relocation_counts(projection["relocations"])
    programs, runs = projection.get("programs", {}), projection.get("runs", {})
    attention = run_attention(projection)
    result["programs"] = dict(sorted(Counter(p["status"] for p in programs.values()).items()))
    result["runs"] = dict(sorted(Counter(r["status"] for r in runs.values()).items()))
    result["reconciliations"] = len(projection.get("reconciliations", []))
    result.update(sample("open_programs", [{"id": key, "status": p["status"], "goal": p["goal"]}
                                           for key, p in sorted(programs.items()) if not p["terminal"]], 8))
    pending = []
    for key, notes in list(attention.items())[:8]:
        run = runs[key]
        item = {field: run[field] for field in ("id", "status", "route", "program")}
        item["notes"] = notes
        terminal = run["terminal"]
        if terminal:
            item.update(result=terminal["event_id"], reason=clip(terminal["reason"]),
                        next_question=clip(terminal["next_question"]))
        pending.append(item)
    result.update(attention=pending, attention_omitted=len(attention) - len(pending))
    if routes is not None:
        open_rows = []
        by_route = {}
        for key in attention:
            run = runs[key]
            by_route.setdefault(run["route"], []).append({"id": key, "status": run["status"]})
        for r in routes[:8]:
            row = {key: r[key] for key in ("id", "ready", "claim")}
            row.update(question=clip(r["question"]), discriminator=clip(r["discriminator"]))
            for field in ("resolves", "blocked_by", "outdated_targets"):
                row.update(sample(field, r.get(field, []), 6))
            row.update(sample("runs", by_route.get(r["id"], []), 3))
            if r.get("continuation"):
                row["continuation"] = {k: clip(v) for k, v in r["continuation"].items()}
            open_rows.append(row)
        result.update(routes=open_rows, routes_omitted=len(routes) - len(open_rows))
    if closed is not None:
        result.update(sample("closed_routes", [{"id": r["id"], "event_id": r["result"]["event_id"],
                                               "outcome": r["result"]["outcome"],
                                               "reason": clip(r["result"]["reason"]),
                                               "next_question": clip(r["result"]["next_question"])}
                                              for r in reversed(closed)], 8))
    if links is not None:
        wanted = [eid for row in result["progress"] for eid in row["results"]]
        wanted.extend(row["result"] for row in pending if "result" in row)
        wanted.extend(reversed(links))
        ordered = list(dict.fromkeys(eid for eid in wanted if eid in links))
        result["run_evidence"] = {}
        for eid in ordered[:8]:
            link = links[eid]
            row = sample("evidence", link["evidence"], 3)
            row["evidence"] = [dict(e, summary=clip(e["summary"])) for e in row["evidence"]]
            result["run_evidence"][eid] = dict(row, relation=link["relation"])
        result["run_evidence_omitted"] = max(0, len(links) - 8)
    return result


def pin_path(pin):
    if "effective_path" in pin:
        return f"{pin['effective_path']} (archived from {pin['path']})"
    return pin["path"]


def joined(row, field):
    values = row[field]
    count = row.get(field + "_omitted", 0)
    return ", ".join(values) + (f", … {count} more" if count else "")


def evidence_lines(detail):
    eid = detail["event_id"]
    kind = detail["kind"]
    artifacts = ", ".join(map(pin_path, detail["artifacts"]))
    if detail["artifacts_omitted"]:
        artifacts += f" (+{detail['artifacts_omitted']} more)"
    flags = []
    if detail["issues"]:
        flags.append("stale")
    if detail.get("blocked_by_evidence"):
        flags.append("blocked by " + joined(detail, "blocked_by_evidence"))
    if not detail["independent_pass"]:
        flags.append("no current independent pass")
    label = " · ".join([f"**{kind.capitalize()} {eid}** for {detail['claim']} r{detail['revision']}",
                        artifacts, *flags])
    lines = [f"- {label}. {detail['summary']}"]
    if kind == "computation":
        lines.append(f"  - **Assertion** {detail['assertion']} · **Bounds** {detail['bounds']}")
        lines.append(f"  - **Outside scope** {joined(detail, 'non_claims')}")
    if kind == "source":
        lines.append(f"  {detail['identifier']} ({detail['version']}), {detail['locator']}. "
                     f"{detail['translation']}")
    if kind == "counterexample":
        lines.append("  - **Hypothesis check** " + detail["hypothesis_check"])
    if detail.get("requires"):
        lines.append("  - Uses " + joined(detail, "requires"))
    if detail.get("coverage"):
        lines.append("  - **Coverage argument** " + detail["coverage"])
    for r in detail["reviews"]:
        independence = "independent" if r["independent"] else "non-independent"
        stale = ", stale report" if r["issues"] else ""
        lines.append(f"  - Review {r['event_id']} ({r['outcome']}, {independence}{stale}) of {eid} "
                     f"by {r['actor']} in {pin_path(r['artifact'])}. {r['summary']}")
    if detail["reviews_omitted"]:
        lines.append(f"  - … {detail['reviews_omitted']} more reviews of {eid}.")
    return lines


def contribution_lines(links):
    lines = []
    for result_id, link in links.items():
        relation = ("recorded output" if link["relation"] == "recorded"
                    else "path and hash match, navigation only")
        for evidence in link["evidence"]:
            lines.append(f"- {result_id} ({relation}) → {evidence['event_id']} "
                         f"({evidence['kind']}, {evidence['activity']}) for "
                         f"{evidence['claim']} revision {evidence['revision']}. "
                         f"Current claim r{evidence['current_revision']} · {evidence['claim_status']}. "
                         f"{evidence['summary']}")
        if link.get("evidence_omitted"):
            lines.append(f"- … {link['evidence_omitted']} more linked records for {result_id}.")
    return lines


def brief_markdown(projection, routes=None, closed=None, **options):
    view = compact_view(projection, routes, closed, **options)
    lines = []

    def omitted(key, label):
        count = view[key + "_omitted"]
        if count:
            lines.append(f"- … {count} more {label}. Use --full or --json for details.")

    def section(heading):
        lines.extend(["", "## " + heading, ""])

    def counts(totals):
        return ", ".join(f"{key} {count}" for key, count in totals.items())

    def statistics(totals):
        return f"{sum(totals.values())} ({counts(totals)})" if totals else "0"

    def show_evidence(claim):
        for evidence in claim["evidence"]:
            lines.extend(evidence_lines(evidence))
        if claim["evidence_omitted"]:
            lines.append(f"- … {claim['evidence_omitted']} more evidence records, including "
                         f"{claim['challenges_omitted']} with review conditions. Use --full or --json.")

    if view["goal"]:
        c = view["claims"][0]
        lines.extend([f"# Goal {c['id']} · revision {c['revision']} · {c['status']}", "",
                      c["statement"], "", f"**Regime** {c['regime']} · **Level** {c['level']}",
                      "**Hypotheses** " + (" · ".join(c["hypotheses"]) or "none recorded")])
        if "statement_artifact" in c:
            a = c["statement_artifact"]
            lines.append(f"Statement in {a['path']} at {a['locator']}")
        if c["dependencies"]:
            lines.append("Mandatory dependencies: " + ", ".join(c["dependencies"]))
        if c["blocked_by"]:
            lines.append("Blocked by " + joined(c, "blocked_by"))
        lines.append("")
        if not c["evidence"]:
            lines.append("No active evidence recorded for this goal.")
        show_evidence(c)
    else:
        lines.append("# Research state")
    scope = view["check"]["scope_issues"]
    global_count = view["check"]["global_issues"]
    lines.extend(["", "Recorded evidence only. Inspect the artifacts before a mathematical verdict.",
                  f"Selected integrity/freshness issues: {scope}. Project-wide: {global_count}. "
                  "Use --json check for all issues."])
    if view["progress"]:
        section("Latest reconciliations by target")
        for row in view["progress"]:
            lines.append(f"- {row['target']} via {row['route']} ({row['event_id']}, {row['decision']}, "
                         f"results {joined(row, 'results')}). {row['reason']}")
            lines.append(f"  - **Next** {row['next_question']}")
        omitted("progress", "targets")
    if view["conflicts"]:
        section("Recorded conflicts")
        for row in view["conflicts"]:
            lines.append(f"- {row['event_id']} on {row['route']} ({row['decision']}). {joined(row, 'conflicts')}")
        omitted("conflicts", "conflict records")
    if view.get("run_evidence"):
        section("Run outputs")
        lines.extend(contribution_lines(view["run_evidence"]))
        omitted("run_evidence", "linked results")
    if view["programs"] or view["runs"] or view["reconciliations"]:
        section("Executions")
        pending = len(view["attention"]) + view["attention_omitted"]
        lines.append(f"Programs: {statistics(view['programs'])}; runs: {statistics(view['runs'])}; "
                     f"reconciliations: {view['reconciliations']}; runs needing attention: {pending}.")
        if view["open_programs"]:
            live = [f"{p['id']} ({p['status']})" for p in view["open_programs"]]
            lines.append("Open programs: " + ", ".join(live) + ".")
            omitted("open_programs", "open programs")
        for run in view["attention"]:
            lines.append(f"- {run['id']}: " + "; ".join(
                [run["status"], f"route {run['route']}", f"program {run['program']}", *run["notes"]]))
            if "result" in run:
                lines.append(f"  - {run['reason']} · **Proposed next step** {run['next_question']}")
        omitted("attention", "runs needing attention")
    if routes is not None:
        section(f"Open routes ({len(routes)})")
        for r in view["routes"]:
            details = joined(r, "resolves")
            if r["runs"]:
                details += "; runs " + ", ".join(f"{x['id']} ({x['status']})" for x in r["runs"])
                if r["runs_omitted"]:
                    details += f", … {r['runs_omitted']} more"
            lines.append(f"- {r['id']}: {'ready' if r['ready'] else 'blocked'}; resolves {details}")
            if r["outdated_targets"]:
                lines.append("  Reassess outdated targets " + joined(r, "outdated_targets"))
            if r["blocked_by"]:
                lines.append("  Blocked by " + joined(r, "blocked_by"))
            if r.get("continuation"):
                cont = r["continuation"]
                if any(row["event_id"] == cont["event_id"] for row in view["progress"]):
                    lines.append(f"  - Continue from {cont['event_id']} above.")
                else:
                    lines.append(f"  - Continue from {cont['event_id']}. {cont['reason']}")
                    lines.append(f"  - **Next** {cont['next_question']}")
            else:
                lines.append(f"  {r['question']} Check: {r['discriminator']}")
        if not routes:
            lines.append("No open route recorded.")
        omitted("routes", "routes")
    if view["issues"]:
        section("Issue sample")
        for issue in view["issues"]:
            lines.append(f"- {issue['event']}: {issue['issue']}")
        omitted("issues", "issues")
    remaining = [c for c in view["claims"] if c["id"] != view["goal"]]
    if remaining:
        section("Other selected claims" if view["goal"] else "Claim sample")
        for c in remaining:
            blocked = (" · blocked by " + joined(c, "blocked_by")) if c["blocked_by"] else ""
            lines.append(f"- {c['id']} · {c['status']}{blocked}")
            show_evidence(c)
        omitted("claims", "claims")
    if closed is not None and closed:
        section(f"Closed routes ({len(closed)})")
        for r in view["closed_routes"]:
            lines.append(f"- {r['id']}: {r['outcome']} at {r['event_id']}. {r['reason']} "
                         f"Next: {r['next_question']}")
        omitted("closed_routes", "closed routes")
    if view["route_context_count"]:
        lines.append(f"Route-context claims: {view['route_context_count']}. Use --full for their contracts.")
    if "relocation_counts" in view:
        c = view["relocation_counts"]
        lines.append(f"{c['verified_references']} artifact references verified at registered "
                     f"archive locations ({c['verified_destinations']} destinations), "
                     f"{c['failed_references']} unresolved relocated references, "
                     f"{c['inactive_references']} inactive references.")
        if not global_count:
            lines.append("No integrity or freshness issues.")
    lines.append(f"\n{view['events']} events. {view['claim_count']} selected claims. "
                 f"Evidence states: {counts(view['statuses']) or 'none'}.")
    return "\n".join(lines) + "\n"
