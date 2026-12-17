"""Try committed Mathbox builds on fresh projects. Only 'run' calls a model."""

import argparse
import json
import secrets
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
from hashlib import sha256
from pathlib import Path

import prepare_project
from roadmap import plugin

EVALS = Path(__file__).resolve().parent
STUDY = EVALS / "roadmap/corpus/study.py"
CASES = (
    "diagram-a",
    "diagram-b",
    "diagram-c",
    "diagram-d",
    "signed-crossings",
    "completion",
    "orbit-reduction",
    "affine-fixed",
    "local-method",
    "resume-criterion",
    "offline-sources",
)
RANDOM = secrets.SystemRandom()


def save(path, data):
    with path.open("x", encoding="utf-8") as out:
        json.dump(data, out, ensure_ascii=False, indent=2)
        out.write("\n")


def snapshot(root, job, study_plan):
    if study_plan:
        from roadmap.corpus import study

        return study.snapshot(root, job["request"], job)

    def git(*args):
        return subprocess.check_output(
            ["git", "--no-optional-locks", *args], cwd=root, env=prepare_project.git_env()
        )

    if not (root / ".git").is_dir():
        raise ValueError(f"missing project Git database in {root}")
    return {
        "head": git("rev-parse", "HEAD").decode().strip(),
        "index_sha256": sha256(git("ls-files", "--stage", "-z")).hexdigest(),
        "status": git("status", "--porcelain").decode(),
        "diff_sha256": sha256(git("diff", "--binary", "--no-ext-diff", "--no-textconv")).hexdigest(),
        "files": plugin.files(root),
    }


def assignments(args, work):
    if args.plan:
        from roadmap.corpus import study

        plan = study.read(args.plan)
        fixtures = study.fixtures()
        if plan != study.plan(plan["seed"], fixtures):
            raise ValueError("study plan, conditions or inputs have changed")
        save(work / "plan.json", plan)
        save(work / "forms.json", study.forms(plan))
        refs = {arm: name.split("@")[1] for arm, name in plan["conditions"].items()}
        jobs = [dict(**run, skill="proof-audit", request=plan["request"]) for run in plan["runs"]]
        return refs, fixtures, jobs

    refs = {"candidate": "HEAD"}
    if args.compare:
        refs["release"] = plugin.BASELINE
    cases = {c["id"]: c for c in plugin.read(EVALS / "cases.json")["cases"]}
    names = args.case or (["diagram-b", "diagram-c"] if args.compare else ["diagram-b"])
    fixtures, jobs = {}, []
    RANDOM.shuffle(names)
    if len(set(names)) != len(names):
        raise ValueError("use each case only once per comparison")
    for name in names:
        case = cases[name]
        path = EVALS / case["fixture"]
        fixtures[name] = (
            plugin.read(path)
            if path.suffix == ".json"
            else {"base": {"problem.md": path.read_text(encoding="utf-8")}}
        )
        (request,) = case["turns"]
        for arm in RANDOM.sample(list(refs), len(refs)):
            jobs.append(
                {
                    "id": secrets.token_hex(10),
                    "revision": name,
                    "arm": arm,
                    "request": request,
                    "skill": case["skill"],
                }
            )
    return refs, fixtures, jobs


def prepare(args, work):
    refs, fixtures, jobs = assignments(args, work)
    builds = {arm: plugin.install(ref, work, args.codex) for arm, ref in refs.items()}
    if len({b["sha256"] for b in builds.values()}) != len(builds):
        raise ValueError("identical runtime files, check the candidate commit")
    save(work / "fixtures.json", fixtures)
    inputs = {}
    for job in jobs:
        folder = work / job["id"]
        root = folder / "project"
        root.mkdir(parents=True)
        prepare_project.prepare(root, fixtures[job["revision"]])
        entry = snapshot(root, job, args.plan)
        if not args.plan:
            job["input_sha256"] = plugin.digest([job["request"], entry])
        if inputs.setdefault(job["revision"], entry) != entry:
            raise ValueError("different project states for the same task")
        save(folder / "entry.json", entry)
        (folder / "request.txt").write_bytes(job["request"].encode())
    save(work / "private.json", {"builds": builds, "jobs": jobs, "study": bool(args.plan)})
    for build in builds.values():
        print(f"v{build['version']} {build['commit']}   runtime SHA-256 {build['sha256']}", file=sys.stderr)
        if args.codex:
            print(
                f"If needed, sign in with CODEX_HOME={shlex.quote(build['home'])} codex login",
                file=sys.stderr,
            )
    print(f"Prepared {len(jobs)} sessions. No model calls.", file=sys.stderr)
    print(work)


def check(work, data, job, *, record=False):
    folder = work / job["id"]
    root = folder / "project"
    build = data["builds"][job["arm"]]
    state = snapshot(root, job, data["study"])
    if record:
        save(folder / "exit-state.json", state)
    if state != plugin.read(folder / "entry.json"):
        raise ValueError(f"project changed in {folder}")
    if (folder / "request.txt").read_bytes() != job["request"].encode():
        raise ValueError(f"request changed in {folder}")
    for path in {build["plugin"], build["runtime"]}:
        if plugin.digest(plugin.files(Path(path))) != build["sha256"]:
            raise ValueError(f"plugin changed for {job['id']}")


def pending(work, data):
    for job in data["jobs"]:
        folder = work / job["id"]
        if not (folder / "receipt.json").exists():
            if (folder / "attempt").exists():
                raise ValueError(f"stopped on an unfinished or failed attempt in {folder}")
            return job
    return None


def show(work, data, job, machine):
    check(work, data, job)
    folder = work / job["id"]
    build = data["builds"][job["arm"]]
    if machine:
        print(
            json.dumps(
                {
                    "id": job["id"],
                    "project": str(folder / "project"),
                    "plugin": build["plugin"],
                    "skill": "mathbox:" + job["skill"],
                    "request": job["request"],
                },
                ensure_ascii=False,
            )
        )
        return
    print(f"Project   {folder / 'project'}\nPlugin    {build['plugin']}")
    if build["home"]:
        print(f"Codex home   {build['home']}")
    if data["study"] or job["revision"] == "offline-sources":
        print(f"Use an isolated offline host. Load mathbox:{job['skill']} explicitly.")
        print(job["request"])
    else:
        if build["home"]:
            print(
                f"CODEX_HOME={shlex.quote(build['home'])} codex -a never -s read-only "
                f"-C {shlex.quote(str(folder / 'project'))}"
            )
            print(f"Codex prompt   $mathbox:{job['skill']} {job['request']}")
        print(
            f"(cd {shlex.quote(str(folder / 'project'))} && "
            f"claude --plugin-dir {shlex.quote(build['plugin'])})"
        )
        print(f"Claude prompt  /mathbox:{job['skill']} {job['request']}")
    print(
        f"Save the raw answer outside the project, then run\n"
        f"python3 evals/try_mathbox.py record {shlex.quote(str(work))} {job['id']} < ANSWER.md"
    )


def codex(work, data, job, args, folder):
    build = data["builds"][job["arm"]]
    if data["study"] or job["revision"] == "offline-sources":
        raise ValueError("offline task, use next and record with an isolated local host")
    if not build["home"]:
        raise ValueError("prepare with --codex or use next and record")
    if args.timeout <= 0 or not args.model.strip():
        raise ValueError("provide a model and a positive timeout in seconds")
    env = plugin.codex_env(build["home"])
    root = folder / "project"
    version = subprocess.check_output(["codex", "--version"], env=env, cwd=root).decode().strip()
    cmd = [
        "codex",
        "-a",
        "never",
        "exec",
        "--ephemeral",
        "--sandbox",
        "read-only",
        "--disable",
        "apps",
        "-c",
        'web_search="disabled"',
        "--model",
        args.model,
        "-c",
        f'model_reasoning_effort="{args.effort}"',
        "--json",
        "--output-last-message",
        str(folder / "answer.md"),
        "-",
    ]
    prompt = f"$mathbox:{job['skill']} {job['request']}"
    settings = {
        "host": version,
        "requested_model": args.model,
        "requested_effort": args.effort,
        "timeout_seconds": args.timeout,
        "sandbox": "read-only",
    }
    previous = work / "settings.json"
    if previous.exists():
        if plugin.read(previous) != settings:
            raise ValueError("requested settings changed between sessions")
    else:
        save(previous, settings)
    available = plugin.catalog(build["home"], root, Path(build["runtime"]))
    (folder / "attempt").touch(exist_ok=False)
    save(folder / "launch.json", dict(argv=cmd, prompt=prompt, advertised=available, **settings))
    start = time.monotonic()
    with (folder / "events.jsonl").open("xb") as events, (folder / "stderr.log").open("xb") as log:
        try:
            result = subprocess.run(
                cmd,
                check=False,
                input=prompt.encode(),
                stdout=events,
                stderr=log,
                env=env,
                cwd=root,
                timeout=args.timeout,
            )
            code = result.returncode
        except subprocess.TimeoutExpired:
            code = None
    save(folder / "exit.json", {"exit_code": code, "seconds": time.monotonic() - start})
    check(work, data, job, record=True)
    if code != 0:
        raise ValueError(f"Codex failed or timed out, inspect {folder}")
    return (folder / "answer.md").read_bytes()


def collect(work, data, job, args):
    folder = work / job["id"]
    if args.command == "run":
        check(work, data, job)
        print(f"Running one Codex session. Logs in {folder}", flush=True)
        answer = codex(work, data, job, args, folder)
    else:
        if job["id"] != args.id:
            raise ValueError("wrong assignment, use next for the current id")
        answer = sys.stdin.buffer.read()
        if not answer.strip():
            raise ValueError("empty answer")
        (folder / "attempt").touch(exist_ok=False)
        with (folder / "answer.md").open("xb") as out:
            out.write(answer)
        check(work, data, job, record=True)
    if not answer.decode().strip():
        raise ValueError(f"no answer in {folder}")
    save(
        folder / "receipt.json",
        {
            "input_sha256": job["input_sha256"],
            "answer_sha256": sha256(answer).hexdigest(),
            "method": args.command,
        },
    )
    print(f"Collected {folder / 'answer.md'}. Inspect for incidents before continuing.")
    if not pending(work, data):
        print("All answers collected. Use review to prepare unlabelled copies.")


def reading_guide(work, builds, jobs):
    notes = [
        "# First reading",
        "",
        "Give the mathematical reason for each decision before looking at the build key.",
        "",
    ]
    for job in jobs:
        alias = job["id"]
        notes.extend(
            [
                f"## {alias}",
                "",
                f"[Task]({alias}/request.txt) · [Project]({alias}/project/) · [Answer]({alias}/answer.md)",
                "",
                "- Decision and decisive evidence, including what survives",
                "- Unjustified objections or clearances",
                "- Missing information, incidents or clues to the build",
                "- Time spent reaching a decision",
                "",
            ]
        )
    (work / "review/notes.md").write_text("\n".join(notes), encoding="utf-8")
    guide = ["# Development comparison", "", "Read after recording individual judgments.", ""]
    cases = {c["id"]: c for c in plugin.read(EVALS / "cases.json")["cases"]}
    for name in sorted({job["revision"] for job in jobs}):
        case = cases[name]
        guide.extend(
            [
                f"## {name}",
                "",
                *["- " + line for line in case["obligations"]],
                "",
                "**Critical failure**  " + case["critical_failure"],
                "",
            ]
        )
        for job in jobs:
            if job["revision"] == name:
                arm, alias = job["arm"], job["id"]
                commit = builds[arm]["commit"]
                guide.append(f"- [{arm} `{commit[:10]}`](review/{alias}/answer.md) · {alias}")
        guide.append("")
    (work / "key.md").write_text("\n".join(guide), encoding="utf-8")
    print("Record judgments in review/notes.md before comparing answers in key.md.")


def review(work, data):
    if pending(work, data):
        raise ValueError("incomplete collection, use next for the pending assignment")
    jobs = data["jobs"].copy()
    RANDOM.shuffle(jobs)
    for job in jobs:
        check(work, data, job)
        folder = work / job["id"]
        receipt = plugin.read(folder / "receipt.json")
        entry = plugin.read(folder / "entry.json")
        if receipt["input_sha256"] != job["input_sha256"] or entry != plugin.read(
            folder / "exit-state.json"
        ):
            raise ValueError(f"input record changed in {folder}")
        if sha256((folder / "answer.md").read_bytes()).hexdigest() != receipt["answer_sha256"]:
            raise ValueError(f"answer changed in {folder}")
    fixtures = plugin.read(work / "fixtures.json")
    target = work / "review"
    target.mkdir()
    for job in jobs:
        folder = work / job["id"]
        out = target / job["id"]
        out.mkdir()
        for name in ("request.txt", "answer.md"):
            shutil.copyfile(folder / name, out / name)
        # Rebuild clean Git metadata. Never pass solver-controlled hooks or logs to graders.
        project = out / "project"
        project.mkdir()
        prepare_project.prepare(project, fixtures[job["revision"]])
        if snapshot(project, job, data["study"]) != plugin.read(folder / "entry.json"):
            raise ValueError(f"review project differs from entry in {folder}")
    save(target / "order.json", [job["id"] for job in jobs])
    if not data["study"]:
        reading_guide(work, data["builds"], jobs)
    print(
        f"Inspect copies under {target} for identifying clues before sharing. Keep private.json separate."
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    demo = commands.add_parser("demo", help="replay installed helper controls without a model")
    setup = commands.add_parser("prepare", help="build fresh projects and export runtime files")
    for sub in (demo, setup):
        sub.add_argument("--codex", action="store_true", help="install in disposable Codex homes")
    setup.add_argument("--parent", type=Path, help="existing directory outside the checkout")
    setup.add_argument("--case", choices=CASES, action="append", help="repeat to select several")
    setup.add_argument("--compare", action="store_true", help="pair HEAD with v4.7.0")
    setup.add_argument(
        "--plan",
        type=Path,
        help="prepare a pinned offline study instead" if STUDY.is_file() else argparse.SUPPRESS,
    )
    for name, help_text in (
        ("next", "show one manual assignment"),
        ("record", "save one manual answer from stdin"),
        ("run", "send one development prompt to Codex, may incur charges"),
        ("review", "make shuffled copies after collection"),
    ):
        sub = commands.add_parser(name, help=help_text)
        sub.add_argument("work", type=Path)
        if name == "next":
            sub.add_argument("--json", action="store_true", help="coordinator fields for a local runner")
        if name == "record":
            sub.add_argument("id")
        if name == "run":
            sub.add_argument("--model", required=True)
            sub.add_argument("--effort", choices=("low", "medium", "high"), default="medium")
            sub.add_argument("--timeout", type=int, default=600, help="seconds per call")
    args = parser.parse_args()
    try:
        if args.command == "demo":
            with tempfile.TemporaryDirectory() as work:
                plugin.demo(Path(work).resolve(), args.codex)
        elif args.command == "prepare":
            if args.plan and not STUDY.is_file():
                parser.error("--plan needs the optional offline study. Use --compare for the public cases.")
            if args.plan and (args.case or args.compare):
                parser.error("--plan fixes both the cases and the comparison")
            parent = (args.parent or Path(tempfile.gettempdir())).resolve()
            if parent.is_relative_to(plugin.ROOT):
                parser.error("keep trial data outside the repository")
            work = Path(tempfile.mkdtemp(prefix="mathbox-", dir=parent))
            prepare(args, work)
        else:
            work = args.work.resolve()
            data = plugin.read(work / "private.json")
            if data["study"] and not STUDY.is_file():
                parser.error("resume this study from the checkout with the offline study files")
            if args.command == "review":
                review(work, data)
            elif (job := pending(work, data)) is None:
                parser.error("no pending assignments, use review")
            elif args.command == "next":
                show(work, data, job, args.json)
            else:
                collect(work, data, job, args)
    except (OSError, KeyError, IndexError, TypeError, ValueError, subprocess.SubprocessError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
