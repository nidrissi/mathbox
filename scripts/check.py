#!/usr/bin/env python3
"""Package, local-link, syntax and executable regression gate; no keyword grading."""
import argparse
import ast
from contextlib import contextmanager
import json
import os
from pathlib import Path
import re
import subprocess
import sys


@contextmanager
def guard(errors, label):
    """Record one unit's failure and keep checking the rest of the repository."""
    try:
        yield
    except (OSError, ValueError, KeyError, SyntaxError, subprocess.CalledProcessError) as exc:
        errors.append(f"{label}: {exc}")


def folded_lines(lines):
    """Fold ordinary lines, retaining paragraph breaks and extra indentation."""
    nonempty = [index for index, line in enumerate(lines) if line]
    if not nonempty:
        return ""
    result = "\n" * nonempty[0] + lines[nonempty[0]]
    for previous, current in zip(nonempty, nonempty[1:]):
        breaks = current - previous
        if lines[previous][0] in " \t" or lines[current][0] in " \t":
            separator = "\n" * breaks
        else:
            separator = " " if breaks == 1 else "\n" * (breaks - 1)
        result += separator + lines[current]
    return result


def block_description(style, continuation):
    """Decode the supported auto-indented YAML block scalars without dependencies."""
    lines = continuation.split("\n")[:-1]
    first = next((line for line in lines if line.strip()), "")
    indent = len(first) - len(first.lstrip(" "))
    if not first or not indent:
        raise ValueError("description must be an indented YAML string scalar")
    content = []
    leading = True
    for line in lines:
        if line.strip():
            if not line.startswith(" " * indent):
                raise ValueError("inconsistent description indentation")
            leading = False
        elif leading and len(line) > indent:
            raise ValueError("leading blank line exceeds description indentation")
        if "\t" in line[:indent]:
            raise ValueError("tabs are not supported in description indentation")
        content.append(line[indent:])
    description = folded_lines(content) if style.startswith(">") else "\n".join(content).rstrip("\n")
    if not style.endswith("-"):
        description += "\n"
    return description


def skill_frontmatter(body, name):
    """Parse the suite's portable name and folded/literal description subset."""
    parts = body.split("---", 2)
    if len(parts) != 3 or parts[0].strip():
        raise ValueError("missing opening/closing frontmatter")
    header = parts[1]
    keys = re.findall(r"^([^\s:#][^:]*):", header, re.M)
    if sorted(keys) != ["description", "name"]:
        raise ValueError("frontmatter must contain only name and description, once each")
    if not re.search(r"^name: " + re.escape(name) + r"\s*$", header, re.M):
        raise ValueError("frontmatter name differs from skill directory")
    match = re.search(r"^description:[ \t]*([^\n]*)\n((?:[ \t]+[^\n]*\n|\n)*)", header, re.M)
    if match is None:
        raise ValueError("missing description")
    initial, continuation = match.groups()
    initial = initial.strip()
    if initial in {">", ">-", "|", "|-"}:
        description = block_description(initial, continuation)
    elif initial.startswith(('"', "'")):
        if continuation.strip():
            raise ValueError("quoted descriptions must use one line")
        if initial.startswith('"'):
            description = json.loads(initial)
        elif len(initial) >= 2 and initial.endswith("'"):
            inner = initial[1:-1]
            if "'" in inner.replace("''", ""):
                raise ValueError("invalid single-quoted description")
            description = inner.replace("''", "'")
        else:
            raise ValueError("invalid quoted description")
    else:
        plain = [initial, *continuation.splitlines()]
        if (not initial or initial[0] in "[]{},&*!#>|%@`"
                or re.match(r"^[-?:](?:[ \t]|$)", initial)
                or initial.lower() in {"true", "false", "yes", "no", "on", "off", "null", "~"}
                or re.fullmatch(r"[-+]?\d+(?:\.\d+)?", initial)
                or any(re.search(r":(?:[ \t]|$)|[ \t]#", line) for line in plain)
                or any("\t" in line[:len(line) - len(line.lstrip())] for line in plain)):
            raise ValueError("description must be a supported YAML string scalar")
        description = folded_lines([line.strip() for line in plain])
    if not description.strip() or len(description) > 1024:
        raise ValueError("description must contain 1..1024 characters")
    other = header[:match.start()] + header[match.end():]
    other = re.sub(r"^name: " + re.escape(name) + r"[ \t]*$|^#[^\n]*$", "", other, flags=re.M)
    if other.strip():
        raise ValueError("unsupported frontmatter content outside name and description")
    return description


def trigger_contract(cases):
    if not isinstance(cases, list) or not cases:
        raise ValueError("trigger evals must be a nonempty array")
    seen = set()
    for case in cases:
        if (not isinstance(case, dict) or set(case) != {"query", "should_trigger"}
                or not isinstance(case["query"], str) or not case["query"].strip()
                or type(case["should_trigger"]) is not bool):
            raise ValueError("trigger case must be {query: nonempty str, should_trigger: bool}")
        if case["query"] in seen:
            raise ValueError(f"duplicate trigger query: {case['query']}")
        seen.add(case["query"])


def nonblank(value):
    return isinstance(value, str) and bool(value.strip())


def text_list(value):
    return isinstance(value, list) and bool(value) and all(map(nonblank, value))


def behavior_contract(behavior, skill):
    """Validate grading inputs, without attempting to judge the response."""
    if not isinstance(behavior, dict) or behavior.get("skill_name") != skill:
        raise ValueError(f"behavior evals must name {skill}")
    cases = behavior.get("evals")
    if not isinstance(cases, list) or not cases:
        raise ValueError("behavior evals need a nonempty evals array")
    seen = set()
    for case in cases:
        if not isinstance(case, dict) or type(case.get("id")) is not int:
            raise ValueError("each eval needs an integer ID")
        key = case["id"]
        if key in seen:
            raise ValueError(f"duplicate eval ID {key}")
        seen.add(key)
        for field in ("prompt", "expected_output"):
            if not nonblank(case.get(field)):
                raise ValueError(f"eval {key} needs a nonempty {field}")
        if not text_list(case.get("assertions")):
            raise ValueError(f"eval {key} needs an array of nonempty assertions")
        if "fixture_setup" in case and not nonblank(case["fixture_setup"]):
            raise ValueError(f"invalid fixture_setup in eval {key}")
        if "host_metadata" in case:
            metadata = case["host_metadata"]
            if (not isinstance(metadata, dict)
                    or not {"model_id"} <= metadata.keys()
                    <= {"model_id", "model_family", "host", "persona"}
                    or "persona" in metadata and "host" not in metadata
                    or any(not nonblank(value) for key, value in metadata.items()
                           if key != "model_id" or value is not None)):
                raise ValueError(f"invalid host_metadata in eval {key}")


def named_cases(inventory):
    if (not isinstance(inventory, dict) or type(inventory.get("schema_version")) is not int
            or inventory["schema_version"] != 1):
        raise ValueError("unsupported case inventory version")
    cases = inventory.get("cases")
    if not isinstance(cases, list) or not cases:
        raise ValueError("inventory needs a nonempty cases array")
    seen = set()
    for case in cases:
        if not isinstance(case, dict) or not nonblank(case.get("id")) or case["id"] in seen:
            raise ValueError("case IDs must be nonempty unique strings")
        seen.add(case["id"])
        yield case


def fixture_contract(inventory, root, names):
    fixtures_root = (root / "evals/fixtures").resolve()
    covered = set()
    for case in named_cases(inventory):
        key = case["id"]
        if not nonblank(case.get("skill")) or case["skill"] not in names:
            raise ValueError(f"unknown behavior fixture skill in {key}")
        covered.add(case["skill"])
        fixture = case.get("fixture")
        if not nonblank(fixture) or Path(fixture).is_absolute() or ".." in Path(fixture).parts:
            raise ValueError(f"invalid fixture path for {key}")
        target = (root / "evals" / fixture).resolve()
        if not target.is_relative_to(fixtures_root) or not target.is_file():
            raise ValueError(f"missing or unsafe behavior fixture: {fixture}")
        if not text_list(case.get("obligations")) or not nonblank(case.get("critical_failure")):
            raise ValueError(f"{key} needs obligations and a critical failure")
        if "turns" in case and not text_list(case["turns"]):
            raise ValueError(f"{key} needs a nonempty array of user turns")
    if covered != set(names):
        raise ValueError(f"missing behavior fixtures for {sorted(set(names) - covered)}")


def routing_contract(inventory, policies):
    """Check that the routing key can be exercised with the declared installations."""
    covered = set()
    seen = set()
    for case in named_cases(inventory):
        key = case["id"]
        if not nonblank(case.get("query")):
            raise ValueError(f"{key} needs a query")
        installed = case.get("installed", list(policies))
        if (not text_list(installed) or len(set(installed)) != len(installed)
                or not set(installed) <= policies.keys()):
            raise ValueError(f"invalid skill installation for {key}")
        request = (case["query"], frozenset(installed))
        if request in seen:
            raise ValueError(f"duplicate routing query for {key}")
        seen.add(request)
        for field in ("first", "followups", "excluded", "codex_auto"):
            values = case.get(field)
            if not isinstance(values, list) or (values and not text_list(values)):
                raise ValueError(f"{key} needs a skill array for {field}")
            if len(set(values)) != len(values) or not set(values) <= set(installed):
                raise ValueError(f"{key} has a duplicate or unavailable {field} skill")
        first, followups, excluded = (set(case[k]) for k in ("first", "followups", "excluded"))
        if first & followups or excluded & (first | followups) or (not first and followups):
            raise ValueError(f"contradictory routing choices for {key}")
        if set(case["codex_auto"]) != {name for name in first if policies[name]}:
            raise ValueError(f"Codex auto choices disagree with the policy for {key}")
        covered.update(first)
    if covered != policies.keys():
        raise ValueError(f"missing direct routing queries for {sorted(policies.keys() - covered)}")


def codex_marketplace_contract(marketplace, manifest, marketplace_name):
    """Keep the Codex catalog installable from the canonical repository root."""
    if marketplace.get("name") != marketplace_name:
        raise ValueError("Codex and Claude marketplace names disagree")
    if marketplace.get("interface", {}).get("displayName") != manifest["interface"]["displayName"]:
        raise ValueError("Codex marketplace display name differs from manifest")
    plugins = marketplace.get("plugins")
    if not isinstance(plugins, list) or len(plugins) != 1 or not isinstance(plugins[0], dict):
        raise ValueError("Codex marketplace must expose exactly the repository-root plugin")
    plugin = plugins[0]
    if plugin.get("name") != manifest["name"]:
        raise ValueError("Codex marketplace plugin identity differs from manifest")
    if plugin.get("source") != {"source": "local", "path": "./"}:
        raise ValueError("Codex marketplace source must be local at ./")
    if plugin.get("policy") != {"installation": "AVAILABLE", "authentication": "ON_INSTALL"}:
        raise ValueError("Codex marketplace install policies disagree")
    if plugin.get("category") != manifest["interface"]["category"]:
        raise ValueError("Codex marketplace category differs from manifest")


def antigravity_manifest_contract(antigravity, claude, codex, root):
    """Keep the Antigravity manifest aligned with the canonical plugin manifests."""
    if not isinstance(antigravity, dict):
        raise ValueError("Antigravity manifest must be a JSON object")
    for field in ("name", "version", "description", "author", "homepage", "repository", "license", "keywords"):
        if antigravity.get(field) != claude.get(field):
            raise ValueError(f"Antigravity manifest {field} differs from Claude manifest")
    if antigravity.get("displayName") != codex["interface"]["displayName"]:
        raise ValueError("Antigravity manifest displayName differs from Codex manifest")
    if "skills" in antigravity:
        paths = antigravity["skills"]
        if isinstance(paths, str):
            paths = [paths]
        if not isinstance(paths, list) or any(
            not isinstance(path, str) or not path.strip() for path in paths
        ):
            raise ValueError("Antigravity manifest skills must be a path string or an array of path strings")
    logo = antigravity.get("logo")
    if not isinstance(logo, str) or not logo.strip() or logo.startswith(("/", "~")):
        raise ValueError("Antigravity manifest logo must be a relative path")
    logo_path = (root / logo).resolve()
    if (not logo_path.is_relative_to(root.resolve()) or not logo_path.is_file()
            or logo_path.suffix.lower() not in {".png", ".svg", ".jpg", ".jpeg", ".webp"}):
        raise ValueError(f"Antigravity manifest logo missing or unsupported: {logo}")
    prompts = antigravity.get("suggestedPrompts")
    if (not isinstance(prompts, list) or not 1 <= len(prompts) <= 3
            or any(not isinstance(prompt, str) or not prompt.strip() for prompt in prompts)):
        raise ValueError("Antigravity manifest suggestedPrompts must contain 1..3 nonempty strings")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--static", action="store_true", help="skip executable regression suites")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    errors = []
    skills = sorted((root / "skills").glob("*/SKILL.md"))
    names = [s.parent.name for s in skills]
    with guard(errors, "plugin manifests"):
        codex = json.loads((root / ".codex-plugin/plugin.json").read_text(encoding="utf-8"))
        claude = json.loads((root / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))
        market = json.loads((root / ".claude-plugin/marketplace.json").read_text(encoding="utf-8"))
        if codex["version"] != claude["version"] or claude["version"] != market["plugins"][0]["version"]:
            errors.append("package versions disagree")
        if codex["name"] != claude["name"] or codex["name"] != market["plugins"][0]["name"]:
            errors.append("package identities disagree")
        if codex.get("skills") != "./skills/" or sorted(claude["skills"]) != ["./skills/" + n for n in names]:
            errors.append("manifest inventory differs from canonical skills")
        if codex["description"] != claude["description"] or market["plugins"][0]["description"] != claude["description"]:
            errors.append("package descriptions disagree")
        if market["plugins"][0].get("source") != "./":
            errors.append("Claude marketplace source must be ./ (claude.ai rejects \".\")")
        codex_marketplace_contract(
            json.loads((root / ".agents/plugins/marketplace.json").read_text(encoding="utf-8")),
            codex, market["name"],
        )
        antigravity_manifest_contract(
            json.loads((root / ".antigravity-plugin/plugin.json").read_text(encoding="utf-8")),
            claude, codex, root,
        )
        releases = re.findall(r"^## \[([0-9]+\.[0-9]+\.[0-9]+)\] — \d{4}-\d{2}-\d{2} — .+$",
                              (root / "docs/CHANGELOG.md").read_text(encoding="utf-8"), re.M)
        if not releases or releases[0] != claude["version"]:
            errors.append("latest changelog release differs from manifest version")
    with guard(errors, "README invocation inventory"):
        readme = (root / "README.md").read_text(encoding="utf-8")
        rows = re.findall(r"^\| \[`([^`]+)`\]\(skills/([^/]+)/\) \| [^\n]+ \| (automatic|explicit) \|$", readme, re.M)
        if len(rows) != len(names) or sorted(row[0] for row in rows) != names:
            errors.append("README skill inventory differs from canonical skills")
        for name, directory, mode in rows:
            if name != directory or name not in names:
                errors.append(f"invalid README skill link: {name}")
                continue
            metadata = (root / "skills" / name / "agents/openai.yaml").read_text(encoding="utf-8")
            policy = re.search(r"^  allow_implicit_invocation: (true|false)$", metadata, re.M)
            if policy is None or (mode == "automatic") != (policy[1] == "true"):
                errors.append(f"README invocation policy differs: {name}")
    with guard(errors, "inspector canonical inventory"):
        tree = ast.parse((root / "skills/research-init/scripts/inspect_repo.py").read_text(encoding="utf-8"))
        catalogs = [ast.literal_eval(node.value) for node in tree.body if isinstance(node, ast.Assign)
                    and any(isinstance(target, ast.Name) and target.id == "CANONICAL" for target in node.targets)]
        if catalogs != [set(names)]:
            errors.append("inspector CANONICAL differs from skill directories")
    for path in [*root.glob("skills/**/*.json"), *root.glob("evals/**/*.json")]:
        with guard(errors, path.relative_to(root)):
            json.loads(path.read_text(encoding="utf-8"))
    with guard(errors, "behavior fixture inventory"):
        inventory = json.loads((root / "evals/cases.json").read_text(encoding="utf-8"))
        fixture_contract(inventory, root, names)
    for path in [*root.glob("skills/**/*.py"), *root.glob("scripts/*.py"), *root.glob("evals/**/*.py")]:
        with guard(errors, path.relative_to(root)):
            ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    shared_files = {
        name: (root / "skills/proof-audit" / name).read_bytes()
        for name in ("references/attribution.md", "references/timeline.md", "scripts/codex_model.py")
    }
    policies = {}
    for skill in skills:
        with guard(errors, skill.parent.name):
            body = skill.read_text(encoding="utf-8")
            skill_frontmatter(body, skill.parent.name)
            for name in ("evals/evals.json", "evals/trigger-evals.json", "agents/openai.yaml"):
                if not (skill.parent / name).is_file():
                    errors.append(f"missing {name}: {skill.parent.name}")
            openai = skill.parent / "agents/openai.yaml"
            if openai.is_file():
                flags = re.findall(r"^  allow_implicit_invocation: (true|false)$",
                                   openai.read_text(encoding="utf-8"), re.M)
                if len(flags) != 1:
                    errors.append(f"expected exactly one OpenAI invocation policy: {skill.parent.name}")
                else:
                    policies[skill.parent.name] = flags[0] == "true"
            behavior_contract(json.loads((skill.parent / "evals/evals.json").read_text(encoding="utf-8")),
                              skill.parent.name)
            trigger_contract(json.loads((skill.parent / "evals/trigger-evals.json").read_text(encoding="utf-8")))
            for name, canonical in shared_files.items():
                if (skill.parent / name).read_bytes() != canonical:
                    errors.append(f"{name} differs from proof-audit's: {skill.parent.name}")
                if f"]({name})" not in body:
                    errors.append(f"SKILL.md does not link {name}: {skill.parent.name}")
            for path in [skill, *skill.parent.glob("references/**/*.md")]:
                prose = re.sub(r"^```[^\n]*\n.*?^```[^\n]*$", "", path.read_text(encoding="utf-8"), flags=re.M | re.S)
                for link in re.findall(r"\]\(([^)\s]+)\)", prose):
                    if ":" in link or link.startswith("#") or "<" in link:
                        continue
                    target = (path.parent / link.split("#")[0]).resolve()
                    if not target.is_relative_to(skill.parent.resolve()) or not target.exists():
                        errors.append(f"broken/nonportable resource link {link} in {path.relative_to(root)}")
    with guard(errors, "cross-skill routing"):
        routing_contract(json.loads((root / "evals/routing.json").read_text(encoding="utf-8")), policies)
    with guard(errors, "manifest template"):
        template = root / "skills/computation-audit/assets/computation-manifest.json"
        subprocess.run([sys.executable, str(root / "skills/computation-audit/scripts/validate_manifest.py"),
                        str(template), "--template"], check=True)
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    print(f"Static package checks passed for {len(skills)} skills.", flush=True)
    if not args.static:
        # A caller such as a Git hook may point Git at the user's real index.
        # Tests initialize and stage files only in synthetic repositories.
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        env.update(PYTHONDONTWRITEBYTECODE="1", GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
        for directory in [root / "scripts", *sorted((root / "skills").glob("*/scripts"))]:
            if list(directory.glob("test_*.py")):
                completed = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", str(directory),
                                            "-p", "test_*.py"], cwd=root, env=env)
                if completed.returncode:
                    return completed.returncode
    print("Gate passed. Model behavior and mathematical correctness require separate evaluation.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
