"""Exact source-span auditing and conservative file-import graphs.

Source presence and Python import syntax are machine-checkable. Neither is a
proof that a natural-language claim is true or that a reasoning chain is needed.
No third-party repository code is imported or executed by this module.
"""
from __future__ import annotations

import ast
import hashlib
import subprocess
from pathlib import Path

from .artifact_integrity import artifact_path


def sha256(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def read_repository(root: Path, *, case_id: str, repository: str, commit: str, prefixes: list[str]) -> list[dict]:
    root = Path(root).resolve()
    head = subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip()
    if head != commit:
        raise ValueError(f"{case_id}: repository commit mismatch")
    if subprocess.check_output(["git", "-C", str(root), "status", "--porcelain"], text=True).strip():
        raise ValueError(f"{case_id}: source checkout is modified")
    paths = subprocess.check_output(["git", "-C", str(root), "ls-files", "-z"]).decode().split("\0")
    result = []
    for relative in sorted(p for p in paths if p):
        path = artifact_path(root, relative)
        production = any(relative.startswith(p) for p in prefixes) and path.suffix in {".py", ".go"}
        supporting = relative in {"README.md", "pyproject.toml", "go.mod", "LICENSE", "LICENSE.md", "LICENSE.txt"}
        if not production and not supporting:
            continue
        if path.is_symlink() or any(part.lower() in {"tests", "test", "_examples", "examples", "vendor"} for part in Path(relative).parts):
            continue
        if path.name.endswith("_test.go"):
            continue
        raw = path.read_bytes()
        if len(raw) > 500_000:
            raise ValueError(f"source exceeds the declared 500 KB limit: {relative}")
        text = raw.decode("utf-8")
        result.append({"case_id": case_id, "repository": repository, "commit": commit, "path": relative,
                       "sha256": sha256(raw), "bytes": len(raw), "text": text,
                       "source_url": f"https://github.com/{repository}/blob/{commit}/{relative}"})
    if not result:
        raise ValueError(f"{case_id}: no matching source files")
    return result


def make_span(source: dict, start: int, end: int) -> dict:
    lines = source["text"].splitlines()
    if not 1 <= start <= end <= len(lines):
        raise ValueError("source line range is invalid")
    return {"case_id": source["case_id"], "path": source["path"], "commit": source["commit"],
            "source_sha256": source["sha256"], "source_url": source["source_url"],
            "line_start": start, "line_end": end, "text": "\n".join(lines[start-1:end])}


def validate_span(span: dict, sources: dict[tuple[str, str], dict]) -> dict:
    errors = []
    source = sources.get((span.get("case_id"), span.get("path")))
    if source is None:
        return {"structural_status": "INVALID", "errors": ["unknown case/file"], "semantic_status": "NOT_EVALUATED"}
    if span.get("commit") != source["commit"] or span.get("source_sha256") != source["sha256"]:
        errors.append("source commit or SHA-256 mismatch")
    try:
        if isinstance(span["line_start"], bool) or isinstance(span["line_end"], bool):
            raise ValueError("line numbers must be integers")
        if not isinstance(span["line_start"], int) or not isinstance(span["line_end"], int):
            raise ValueError("line numbers must be integers")
        expected = make_span(source, span["line_start"], span["line_end"])
        if expected["text"] != span.get("text"):
            errors.append("excerpt differs from the exact source lines")
    except (KeyError, ValueError, TypeError) as exc:
        errors.append(str(exc))
    return {"structural_status": "VALID" if not errors else "INVALID", "errors": errors,
            "semantic_status": "NOT_EVALUATED"}


def chunks(sources: list[dict], *, lines_per_chunk=16, max_chars=1200) -> list[dict]:
    result = []
    for source in sources:
        if source["path"].split("/")[-1].startswith("LICENSE"):
            continue
        lines = source["text"].splitlines()
        i = 0
        while i < len(lines):
            end = min(i + lines_per_chunk, len(lines))
            while end > i and len("\n".join(lines[i:end])) > max_chars:
                end -= 1
            if end == i:
                i += 1  # Explicitly bounded: oversized single lines are not indexed.
                continue
            span = make_span(source, i+1, end)
            if span["text"].strip():
                result.append({"evidence_id": f"{source['case_id']}/{source['path']}:{i+1}-{end}", **span})
            i = end
    return result


def python_import_edges(sources: list[dict]) -> tuple[list[dict], list[dict]]:
    """Resolve only imports with an unambiguous local Python module target.

    Go package membership, comments, symbol-name coincidence and external
    dependency declarations do not become local import edges.
    """
    modules = {}
    for source in sources:
        if not source["path"].endswith(".py"):
            continue
        parts = Path(source["path"]).with_suffix("").parts
        if parts[0] == "src":
            parts = parts[1:]
        if parts[-1] == "__init__":
            parts = parts[:-1]
        key = (source["case_id"], ".".join(parts))
        if key in modules:
            raise ValueError(f"ambiguous local module identity: {key}")
        modules[key] = source
    edges, failures = [], []
    for (case, module), source in sorted(modules.items()):
        try:
            tree = ast.parse(source["text"])
        except SyntaxError as exc:
            failures.append({"case_id": case, "path": source["path"], "error": str(exc)})
            continue
        package = module if source["path"].endswith("/__init__.py") else module.rpartition(".")[0]
        for node in ast.walk(tree):
            targets = []
            if isinstance(node, ast.Import):
                targets = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom):
                if node.level:
                    parts = package.split(".") if package else []
                    if node.level > len(parts):
                        continue
                    base = ".".join(parts[:len(parts)-node.level+1])
                    target = ".".join(x for x in (base, node.module) if x)
                else:
                    target = node.module or ""
                targets = [target] + [target + "." + alias.name for alias in node.names if alias.name != "*"]
            for target in sorted(set(targets)):
                destination = modules.get((case, target))
                if destination is None or destination["path"] == source["path"]:
                    continue
                span = make_span(source, node.lineno, node.end_lineno)
                edges.append({"edge_id": f"{case}:{source['path']}:{node.lineno}->{destination['path']}",
                              "case_id": case, "source_file": source["path"], "target_file": destination["path"],
                              "relation": "OBSERVED_LOCAL_IMPORT", "evidence": span,
                              "target_commit": destination["commit"], "target_sha256": destination["sha256"],
                              "runtime_usage": "NOT_ESTABLISHED"})
    return edges, failures


def validate_import_edge(edge: dict, sources: dict[tuple[str, str], dict], canonical_edges: dict[str, dict]) -> dict:
    errors = list(validate_span(edge.get("evidence", {}), sources)["errors"])
    expected = canonical_edges.get(edge.get("edge_id"))
    if expected is None or any(edge.get(k) != expected.get(k) for k in (
        "case_id", "source_file", "target_file", "relation", "target_commit", "target_sha256")):
        errors.append("edge does not match a parsed local import")
    if edge.get("evidence", {}).get("path") != edge.get("source_file"):
        errors.append("edge evidence is not from the importing file")
    return {"structural_status": "VALID" if not errors else "INVALID", "errors": errors,
            "semantic_status": "NOT_EVALUATED"}


def validate_chain(chain: dict, sources: dict, canonical_edges: dict) -> dict:
    """Audit claim->retrieved span->imported file; no semantic promotion."""
    errors = []
    seed, target, edge = chain.get("seed", {}), chain.get("target", {}), chain.get("import_edge", {})
    for span in (seed, target):
        errors.extend(validate_span(span, sources)["errors"])
    errors.extend(validate_import_edge(edge, sources, canonical_edges)["errors"])
    if seed.get("case_id") != target.get("case_id") or seed.get("case_id") != chain.get("case_id"):
        errors.append("cross-case chain")
    if seed.get("path") != edge.get("source_file") or target.get("path") != edge.get("target_file"):
        errors.append("chain endpoints do not match the observed import")
    return {"structural_status": "VALID" if not errors else "INVALID", "errors": errors,
            "claim_link": "RETRIEVAL_HYPOTHESIS", "semantic_status": "HUMAN_VALIDATION_REQUIRED",
            "necessity_status": "NOT_ESTABLISHED"}
