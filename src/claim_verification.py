"""Verify narrowly defined facts against files in a local pinned Git commit."""

from __future__ import annotations

import argparse
import ast
import json
import os
import re
import subprocess
import tokenize
import tomllib
import xml.etree.ElementTree as ET
from io import BytesIO
from pathlib import Path, PurePosixPath

from src.reliability_v6 import sha

CHECKS = {
    "python_function": "A top-level Python function is declared in the file.",
    "project_dependency": "An exact requirement appears in project.dependencies.",
    "recorded_test_pass": "The JUnit report records one matching test as passed.",
}


def repository_path(path: str) -> PurePosixPath:
    if not isinstance(path, str) or not path or re.search(r"[\\:\x00-\x1f]", path):
        raise ValueError("Use a repository-relative path with forward slashes.")
    parsed = PurePosixPath(path)
    if parsed.is_absolute() or ".." in parsed.parts or parsed.as_posix() != path:
        raise ValueError("Use a canonical repository-relative path.")
    return parsed


def _git(repository: Path, *args: str) -> subprocess.CompletedProcess:
    env = {key: value for key, value in os.environ.items() if not key.upper().startswith("GIT_")}
    env["GIT_NO_LAZY_FETCH"] = "1"
    return subprocess.run(
        ["git", "--no-replace-objects", "--literal-pathspecs", "-C", str(repository), *args],
        capture_output=True,
        timeout=10,
        env=env,
    )


def _source(repository: Path, commit: str, path: str) -> bytes | None:
    pinned = _git(repository, "rev-parse", "--verify", commit + "^{commit}")
    if pinned.returncode or pinned.stdout.strip() != commit.encode("ascii"):
        return None
    tree = _git(repository, "ls-tree", "-z", "--full-tree", commit, "--", path)
    if tree.returncode or tree.stdout.count(b"\0") != 1:
        return None
    metadata, _, _ = tree.stdout.partition(b"\t")
    mode, kind, oid = metadata.split()
    if mode not in {b"100644", b"100755"} or kind != b"blob":
        return None
    object_id = oid.decode("ascii")
    size = _git(repository, "cat-file", "-s", object_id)
    if size.returncode or int(size.stdout) > 5_000_000:
        return None
    blob = _git(repository, "cat-file", "blob", object_id)
    return None if blob.returncode else blob.stdout


def _testcases(root: ET.Element):
    suites = [root] if root.tag == "testsuite" else root.findall("testsuite")
    while suites:
        suite = suites.pop()
        yield from suite.findall("testcase")
        suites.extend(suite.findall("testsuite"))


def _observation(claim_type: str, path: PurePosixPath, target: str, raw: bytes) -> dict | None:
    if claim_type == "python_function" and path.suffix == ".py" and target.isidentifier():
        encoding, _ = tokenize.detect_encoding(BytesIO(raw).readline)
        source = raw.decode(encoding).replace("\r\n", "\n").replace("\r", "\n")
        for node in ast.parse(source).body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == target:
                return {
                    "line_start": node.lineno,
                    "line_end": node.end_lineno,
                    "excerpt": "\n".join(source.split("\n")[node.lineno - 1 : node.end_lineno]),
                }
    if claim_type == "project_dependency" and path.name == "pyproject.toml":
        project = tomllib.loads(raw.decode("utf-8")).get("project")
        dependencies = project.get("dependencies") if isinstance(project, dict) else None
        if isinstance(dependencies, list) and target in dependencies:
            return {"field": "project.dependencies", "declared_requirement": target}
    if claim_type == "recorded_test_pass" and path.suffix == ".xml":
        report = raw.decode("utf-8-sig")
        if "<!DOCTYPE" in report or "\0" in report:
            return None
        root = ET.fromstring(report)
        classname, _, name = target.partition("::")
        if root.tag not in {"testsuite", "testsuites"} or not classname or not name:
            return None
        matches = [
            case
            for case in _testcases(root)
            if case.get("classname") == classname and case.get("name") == name
        ]
        if len(matches) == 1 and all(
            child.tag in {"properties", "system-out", "system-err"} for child in matches[0]
        ):
            case = matches[0]
            if (
                case.get("status", "passed") == "passed"
                and case.get("result", "passed") == "passed"
            ):
                excerpt = ET.tostring(case, encoding="unicode").strip()
                return {"recorded_outcome": "passed", "excerpt": excerpt}
    return None


def verify(repository: Path, claim: dict) -> dict:
    """Check the structured fact and return an auditable result for unattended use."""
    if not isinstance(claim, dict) or any(
        not isinstance(claim.get(key), str) or not claim[key].strip()
        for key in ("type", "commit", "path", "target")
    ):
        raise ValueError("Provide non-empty type, commit, path and target strings.")
    claim_type, commit, path, target = (claim[key] for key in ("type", "commit", "path", "target"))
    if not re.fullmatch(r"[a-f0-9]{40}|[a-f0-9]{64}", commit):
        raise ValueError("Use a full pinned Git commit SHA.")
    parsed_path = repository_path(path)
    result = {
        "claim": {"type": claim_type, "commit": commit, "path": path, "target": target},
        "status": "UNRESOLVED",
        "scope": CHECKS.get(claim_type),
        "evidence": None,
    }
    if claim_type not in CHECKS:
        return {**result, "reason": "This claim type has no automated check."}
    try:
        raw = _source(repository, commit, path) if (repository / ".git").exists() else None
    except (OSError, subprocess.TimeoutExpired):
        raw = None
    if raw is None:
        return {
            **result,
            "status": "EVIDENCE_REQUEST",
            "reason": "Provide a readable regular file of up to 5 MB at the pinned commit.",
        }
    evidence = {"sha256": sha(raw)}
    result["evidence"] = evidence
    try:
        observation = _observation(claim_type, parsed_path, target, raw)
    except (SyntaxError, ValueError, ET.ParseError, RecursionError):
        return {**result, "reason": "The pinned file could not be parsed for this check."}
    if observation is None:
        return {**result, "reason": "The pinned file did not establish the requested fact."}
    return {**result, "status": "VERIFIED", "evidence": {**evidence, **observation}}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repository", type=Path, default=Path.cwd())
    parser.add_argument("--commit", required=True)
    parser.add_argument("--path", required=True)
    parser.add_argument("--target", required=True)
    parser.add_argument("--type", required=True)
    args = vars(parser.parse_args())
    repository = args.pop("repository")
    try:
        result = verify(repository, args)
    except ValueError as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
