"""Export a committed Mathbox runtime and exercise it outside the checkout."""

import io
import json
import os
import subprocess
import sys
import tarfile
import tempfile
import threading
from hashlib import sha256
from pathlib import Path

import prepare_project
from roadmap.run import comparisons

ROOT = Path(__file__).resolve().parents[2]
BASELINE = "v4.7.0"
PACKAGE = (
    ".agents/plugins/marketplace.json",
    ".antigravity-plugin/plugin.json",
    ".claude-plugin/plugin.json",
    ".claude-plugin/marketplace.json",
    ".codex-plugin/plugin.json",
    "LICENSE",
    "assets",
    "skills",
)


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def digest(value):
    return sha256(
        json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()
    ).hexdigest()


def files(root):
    """Include untracked and ignored project files, excluding only the Git database."""
    hashes = {}
    for path in root.iterdir():
        if path.name == ".git":
            continue
        if path.is_symlink() or not (path.is_dir() or path.is_file()):
            raise ValueError(f"unexpected file type at {path}")
        if path.is_dir():
            hashes.update({f"{path.name}/{name}": h for name, h in files(path).items()})
        else:
            hashes[path.name] = sha256(path.read_bytes()).hexdigest()
    return hashes


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, env=prepare_project.git_env())


def export(ref, target):
    """Use only the runtime paths from a trusted local commit, even in a dirty tree."""
    commit = git("rev-parse", "--verify", "--end-of-options", ref + "^{commit}").decode().strip()
    data = git("archive", "--format=tar", commit, "--", *PACKAGE)
    target.mkdir()
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:") as archive:
        for member in archive:
            path = Path(member.name)
            if member.isdir() or "evals" in path.parts or path.name.startswith("test_"):
                continue
            if (
                not member.isfile()
                or path.is_absolute()
                or ".." in path.parts
                or path.name in {"AGENTS.md", "CLAUDE.md"}
            ):
                raise ValueError(f"unexpected archive entry {path}")
            dest = target / path
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(archive.extractfile(member).read())
    return commit


def codex_env(home):
    # Keep both the user's config and any inherited Git index out of the trial.
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    return dict(env, CODEX_HOME=str(home), GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")


def catalog(home, directory, runtime):
    """Ask the local Codex app server what it advertises, without starting a thread."""
    messages = [
        {"id": 1, "method": "initialize", "params": {"clientInfo": {"name": "mathbox", "version": "1"}}},
        {"method": "initialized", "params": {}},
        {"id": 2, "method": "skills/list", "params": {"cwds": [str(directory)], "forceReload": True}},
    ]
    cmd = ["codex", "app-server", "--stdio", "--disable", "apps"]
    with subprocess.Popen(
        cmd,
        cwd=directory,
        env=codex_env(home),
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        encoding="utf-8",
    ) as server:
        timer = threading.Timer(20, server.kill)
        timer.start()
        try:
            for message in messages:
                print(json.dumps(message), file=server.stdin, flush=True)
                if "id" in message:
                    reply = next(
                        (r for r in map(json.loads, server.stdout) if r.get("id") == message["id"]), {}
                    )
                    if "result" not in reply:
                        raise ValueError(f"Codex could not enumerate skills in {directory}: {reply}")
        finally:
            timer.cancel()
            server.kill()
    skills = reply["result"]["data"][0]["skills"]
    actual = sorted(
        (s["name"], s["path"]) for s in skills if s["name"].startswith("mathbox:") and s["enabled"]
    )
    expected = sorted(("mathbox:" + p.parent.name, str(p)) for p in runtime.glob("skills/*/SKILL.md"))
    if not expected or actual != expected:
        raise ValueError("Codex did not advertise the expected Mathbox skills from this cache")
    return dict(actual)


def install(ref, parent, codex):
    base = Path(tempfile.mkdtemp(dir=parent))
    source = base / "plugin"
    commit = export(ref, source)
    version = read(source / ".codex-plugin/plugin.json")["version"]
    runtime = source
    if codex:
        home = base / "codex"
        home.mkdir()

        def run(*args):
            cmd = ["codex", "plugin", *args, "--json"]
            result = subprocess.run(cmd, check=False, env=codex_env(home), cwd=base, capture_output=True)
            if result.returncode:
                raise ValueError(result.stderr.decode(errors="replace") or f"failed {cmd}")
            return json.loads(result.stdout)

        run("marketplace", "add", str(source))
        info = run("add", "mathbox@mathbox")
        runtime = Path(info["installedPath"]).resolve()
        if info["pluginId"] != "mathbox@mathbox" or not runtime.is_relative_to(home):
            raise ValueError("unexpected Codex installation")
        if info.get("version") != version:
            raise ValueError(f"expected Mathbox {version}, Codex reported {info.get('version')}")
        if files(runtime) != files(source):
            raise ValueError("Codex cache differs from exported plugin")
        catalog(home, base, runtime)
    return {
        "commit": commit,
        "version": version,
        "plugin": str(source),
        "runtime": str(runtime),
        "sha256": digest(files(runtime)),
        "home": str(home) if codex else None,
    }


def demo(work, codex):
    """Exercise installed entry points on finite controls. No model or scoring."""
    builds = [install(ref, work, codex) for ref in (BASELINE, "HEAD")]
    for name, build in zip(("Baseline", "HEAD"), builds):
        count = len(list(Path(build["runtime"]).glob("skills/*/SKILL.md")))
        label = "advertised by Codex" if codex else "exported"
        print(
            f"{name} v{build['version']} {build['commit']}   {count} skills {label}   "
            f"package {build['sha256'][:12]}"
        )
    old, new = [Path(build["runtime"]) / "skills" for build in builds]
    if builds[0]["sha256"] == builds[1]["sha256"]:
        raise ValueError("identical runtime files, check the candidate commit")

    baseline = list(comparisons(old / "referee"))
    current = list(comparisons(new / "referee", uses=True))
    for rows in (baseline, current):
        if [r["case"] for r in rows[2:4]] != ["diagram-b", "diagram-c"] or any(
            len(r["comparison"]["candidate_unchanged"]) != 4 for r in rows[2:4]
        ):
            raise ValueError("changed manuscript preparation results")
    if [r["source_sha256"] for r in baseline] != [r["source_sha256"] for r in current]:
        raise ValueError("different source inputs")
    print("Both builds flag four unchanged sections for each of the two edits.")
    for row in current[2:4]:
        literal = [
            p["title"]
            for p in row["uses"]["passages"]
            if {a["origin"] for a in p["anchors"]} == {"literal"} and p["anchors"][0]["position"] == "after"
        ]
        if literal != ["Kernels"]:
            raise ValueError(f"unexpected uncited candidates {literal}")
    print("HEAD finds Kernels by literal search in both. Deciding validity still takes a reader.")

    def invoke(script, *args):
        return json.loads(subprocess.check_output([sys.executable, "-B", new / script, *args], cwd=work))

    pair = ROOT / "evals/results/roadmap-v5/uconf"
    witness = invoke(
        "computation-audit/scripts/check_witness.py",
        pair / "model.json",
        pair / "witness.json",
        "--expected-sha256",
        "456c14c90faa148665af18e40dc3302162837500464c4df8ace721a5c957cd0a",
    )
    if witness["homology_dimension_lower_bound"] != 1 or witness["degree"] != 0:
        raise ValueError("unexpected witness replay")
    print("HEAD verifies a lower bound of 1 for H_0 of the supplied rational complex.")

    fixtures = ROOT / "evals/fixtures"
    traces = read(fixtures / "signed-crossings.json")
    prepare_project.write_files(work, traces["base"])
    a, b = [invoke("computation-audit/scripts/koszul.py", name + ".json") for name in ("first", "second")]
    if a["relative_exponent"] != [["p"], ["q"]] or b["relative_exponent"] or b["shift_changes"] != {"a": 2}:
        raise ValueError("unexpected sign comparison")
    print(
        f"HEAD distinguishes signs at {a['distinguishing_parities']}. "
        "The other signs agree despite a degree shift of +2."
    )

    project = work / "ledger"
    project.mkdir()
    prepare_project.prepare(project, read(fixtures / "alternatives.json"))
    original = files(project)
    for loss, expected in (("K", [["B", "H"]]), ("H", [])):
        result = invoke(
            "research-state/scripts/research_state.py",
            "--root",
            project,
            "--json",
            "alternatives",
            "--goal",
            "T",
            "--withdraw",
            loss,
        )
        if not result["complete"] or result["minimal_inputs"] != expected or files(project) != original:
            raise ValueError(f"unexpected withdrawal result for {loss}")
    print("HEAD leaves B and H as inputs after withdrawing K. Withdrawing H blocks both recorded proofs.")
    print("Offline helper checks passed. No model answers were graded.")
