"""Conservative pre-display checks, evidence inspection and commit snapshots.

This module never certifies semantic support. Static evidence can qualify for
review; insufficient evidence produces an evidence request, not a risk finding.
Historical generation artifacts are never modified.
"""

from __future__ import annotations
import argparse
import ast
import hashlib
import json
import re
import subprocess
from pathlib import Path, PurePosixPath

VERSION = "reliability-v6"
REQUEST = "What implementation evidence and a reproducible test demonstrate the claimed capability?"


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def citations(question):
    return sorted(
        {
            token
            for group in re.findall(r"\[([^\]]+)\]", question or "")
            for token in re.findall(r"\bE[A-Za-z0-9_-]+\b", group)
        }
    )


def implementation_observed(text, start, end, path):
    parts = {p.lower() for p in PurePosixPath(path).parts}
    if parts & {"tests", "test", "examples", "vendor"} or PurePosixPath(path).name.startswith(
        "test_"
    ):
        return False
    if not path.endswith(".py"):
        return False  # Other languages need their own parser; do not guess.
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return False
    for function in ast.walk(tree):
        if isinstance(function, (ast.FunctionDef, ast.AsyncFunctionDef)):
            for node in function.body:
                docstring = isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant)
                placeholder = isinstance(node, (ast.Pass, ast.Import, ast.ImportFrom))
                if not docstring and not placeholder and start <= node.lineno <= end:
                    return True
    return False


def gate(packet, question, sources):
    evidence = packet.get("evidence", [])
    errors = []
    ids = [e.get("id") for e in evidence]
    if len(ids) != len(set(ids)) or any(
        not isinstance(i, str) or not re.fullmatch(r"E[A-Za-z0-9_-]+", i) for i in ids
    ):
        errors.append("INVALID_OR_DUPLICATE_EVIDENCE_ID")
    cited = citations(question)
    unknown = sorted(set(cited) - set(i for i in ids if isinstance(i, str)))
    if unknown:
        errors.append("UNKNOWN_CITATION")
    if evidence and not cited:
        errors.append("MISSING_CITATION")
    question_body = (
        re.sub(r"(?:\s*\[E[A-Za-z0-9_,;\s-]+\])+\s*$", "", question.strip())
        if isinstance(question, str)
        else ""
    )
    if not isinstance(question, str) or question.count("?") != 1 or not question_body.endswith("?"):
        errors.append("INVALID_QUESTION_FORMAT")
    observations = []
    for e in evidence:
        source = sources.get(e.get("path"))
        valid = False
        implementation = False
        try:
            start, end = e["line_start"], e["line_end"]
            if (
                isinstance(start, bool)
                or isinstance(end, bool)
                or not isinstance(start, int)
                or not isinstance(end, int)
            ):
                raise ValueError("invalid line range")
            raw = source["raw"] if source is not None else b""
            lines = raw.decode("utf-8").splitlines()
            valid = (
                source is not None
                and 1 <= start <= end <= len(lines)
                and sha(raw) == e["source_sha256"]
                and "\n".join(lines[start - 1 : end]) == e["text"]
            )
            if valid:
                implementation = implementation_observed(raw.decode("utf-8"), start, end, e["path"])
        except (KeyError, ValueError, TypeError, UnicodeError):
            pass
        if not valid:
            errors.append("SOURCE_SPAN_UNVERIFIED")
        observations.append(
            {
                "id": e.get("id"),
                "source_verified": valid,
                "production_implementation_observed": implementation,
            }
        )
    available = set(i for i in ids if isinstance(i, str))
    for relation in packet.get("relations", []):
        if (
            relation.get("from") not in available | {"CLAIM"}
            or relation.get("to") not in available
            or (relation.get("proof") is not None and relation["proof"] not in available)
        ):
            errors.append("DANGLING_GRAPH_REFERENCE")
    # Relevance and entailment are never inferred from a resolved identifier.
    sufficient = any(
        o["production_implementation_observed"] and o["id"] in cited for o in observations
    )
    status = "BLOCKED" if errors else ("REVIEW_REQUIRED" if sufficient else "EVIDENCE_REQUEST")
    return {
        "version": VERSION,
        "status": status,
        "original_question": question,
        "display_question": question if status == "REVIEW_REQUIRED" else REQUEST,
        "errors": sorted(set(errors)),
        "unknown_citations": unknown,
        "citations": cited,
        "observations": observations,
        "static_evidence_sufficient_for_review": sufficient,
        "semantic_support": "NOT_VERIFIED",
        "replacement_kind": (
            None if status == "REVIEW_REQUIRED" else "DETERMINISTIC_EVIDENCE_REQUEST"
        ),
    }


def snapshot(repository, commit, paths):
    repository = Path(repository).resolve()
    if not re.fullmatch(r"[a-f0-9]{40}", commit):
        raise ValueError("use a full pinned commit SHA")
    subprocess.run(
        ["git", "-C", str(repository), "cat-file", "-e", commit + "^{commit}"],
        check=True,
        capture_output=True,
    )
    files = {}
    for path in sorted(set(paths)):
        if (
            not isinstance(path, str)
            or "\\" in path
            or ":" in path
            or PurePosixPath(path).is_absolute()
            or ".." in PurePosixPath(path).parts
        ):
            raise ValueError("invalid repository-relative path")
        mode = subprocess.check_output(
            ["git", "-C", str(repository), "ls-tree", commit, "--", path], text=True
        ).split()
        if not mode:
            files[path] = {"status": "ABSENT"}
            continue
        if mode and mode[0] not in {"100644", "100755"}:
            raise ValueError("tracked evidence must be a regular file")
        result = subprocess.run(
            ["git", "-C", str(repository), "show", commit + ":" + path], capture_output=True
        )
        if result.returncode:
            raise ValueError("could not read tracked Git object: " + path)
        files[path] = {"sha256": sha(result.stdout), "bytes": len(result.stdout)}
    return {
        "version": VERSION,
        "commit": commit,
        "files": files,
        "scope": "Only the explicitly tracked evidence files; unchanged hashes do not prove unchanged runtime behavior",
    }


def compare(before, after):
    paths = set(before["files"]) | set(after["files"])
    changes = []
    for path in sorted(paths):
        a, b = before["files"].get(path, {"status": "ABSENT"}), after["files"].get(
            path, {"status": "ABSENT"}
        )
        present_a, present_b = "sha256" in a, "sha256" in b
        status = (
            "ADDED"
            if not present_a and present_b
            else "REMOVED" if present_a and not present_b else "CHANGED" if a != b else "UNCHANGED"
        )
        changes.append({"path": path, "status": status, "review_required": status != "UNCHANGED"})
    return {
        "version": VERSION,
        "before_commit": before["commit"],
        "after_commit": after["commit"],
        "files": changes,
        "claims_to_recheck": [
            c
            for c in sorted(set(before.get("claims", {})) | set(after.get("claims", {})))
            if any(
                x["review_required"]
                and x["path"]
                in set(before.get("claims", {}).get(c, []))
                | set(after.get("claims", {}).get(c, []))
                for x in changes
            )
        ],
        "conclusion": "File changes invalidate prior evidence review; this is not a conclusion that the claim became false",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("gate", "snapshot", "compare"))
    parser.add_argument("--input", type=Path)
    parser.add_argument("--after", type=Path)
    parser.add_argument("--repository", type=Path)
    parser.add_argument("--commit")
    parser.add_argument("--paths", nargs="+")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.command == "snapshot":
        if not args.repository or not args.commit or not args.paths:
            parser.error("snapshot needs repository, commit and paths")
        result = snapshot(args.repository, args.commit, args.paths)
    else:
        if not args.input:
            parser.error("input is required")
        data = json.loads(args.input.read_text(encoding="utf-8"))
        if args.command == "compare":
            if not args.after:
                parser.error("compare needs --after")
            result = compare(data, json.loads(args.after.read_text(encoding="utf-8")))
        else:
            sources = {p: {"raw": s["text"].encode("utf-8")} for p, s in data["sources"].items()}
            result = gate(data["packet"], data["question"], sources)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8") as f:
        f.write(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    main()
