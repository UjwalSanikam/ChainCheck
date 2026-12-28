"""Deterministic, conservative multilingual source evidence extractor for v4.

This is intentionally a lightweight static extractor, not a compiler or a
semantic parser. It emits only directly observed file, import, symbol, type,
and qualified-call evidence.
"""
from __future__ import annotations

import hashlib
import re
from pathlib import Path

EXTENSIONS = {
    ".py": "python", ".go": "go", ".cpp": "cpp", ".cc": "cpp",
    ".cxx": "cpp", ".h": "cpp", ".hpp": "cpp", ".js": "javascript",
    ".jsx": "javascript", ".ts": "typescript", ".tsx": "typescript",
}
SKIP = {".git", "node_modules", "vendor", "dist", "build", ".cache", "test", "tests", "testing", "fixtures", "examples"}


def _line_item(line_no, text, method):
    return {"line": line_no, "text": text.strip()[:500], "method": method}


def extract_file(path: Path, repository: str, commit_sha: str) -> dict:
    language = EXTENSIONS[path.suffix.lower()]
    text = path.read_text(encoding="utf-8", errors="replace")
    imports, symbols, types, api_calls = [], [], [], []
    for no, line in enumerate(text.splitlines(), 1):
        s = line.strip()
        code_for_api = s.split("//", 1)[0].strip() if language in {"go", "cpp", "javascript", "typescript"} else s.split("#", 1)[0].strip()
        if language == "go":
            if re.match(r"package\s+", s): imports.append(_line_item(no, s, "go_package"))
            if re.match(r"(?:import\s+|\"[^\"]+\")", s) or s.startswith("import ("):
                imports.append(_line_item(no, s, "go_import"))
            if re.match(r"func\s+", s): symbols.append(_line_item(no, s, "go_function"))
            if re.match(r"type\s+\w+\s+(?:struct|interface)", s): types.append(_line_item(no, s, "go_type"))
        elif language == "cpp":
            if s.startswith("#include") or re.match(r"namespace\s+", s): imports.append(_line_item(no, s, "cpp_include_or_namespace"))
            if re.search(r"\bclass\s+\w+", s): types.append(_line_item(no, s, "cpp_class"))
            if re.search(r"\b(?:void|int|bool|auto|const|static)\s+\w+\s*\([^;]*\)", s): symbols.append(_line_item(no, s, "cpp_function"))
        elif language in {"javascript", "typescript"}:
            if s.startswith("import ") or "require(" in s: imports.append(_line_item(no, s, "js_import_or_require"))
            if re.search(r"\b(?:export\s+)?(?:function|class)\s+\w+", s): symbols.append(_line_item(no, s, "js_symbol"))
        else:
            if s.startswith("import ") or s.startswith("from "): imports.append(_line_item(no, s, "python_import"))
            if re.match(r"(?:async\s+)?def\s+", s) or re.match(r"class\s+", s): symbols.append(_line_item(no, s, "python_symbol"))
        for match in re.finditer(r"\b(?:[A-Za-z_]\w*\.)+[A-Za-z_]\w*\s*\(", code_for_api):
            api_calls.append(_line_item(no, match.group(0), "qualified_api_call"))
    rel = path.as_posix()
    return {"file_path": rel, "language": language, "package_or_namespace": "",
            "imports": imports, "symbols": symbols, "api_calls": api_calls,
            "types": types, "source_locations": {"start_line": 1, "end_line": len(text.splitlines())},
            "source_hash": hashlib.sha256(text.encode()).hexdigest(),
            "repository": repository, "commit_sha": commit_sha}


def extract_repository(repo_root: Path, repository: str, commit_sha: str) -> dict:
    files = []
    for path in sorted(repo_root.rglob("*")):
        if not path.is_file() or path.suffix.lower() not in EXTENSIONS:
            continue
        if path.name.endswith("_test.go") or path.name.endswith(".test.js") or path.name.endswith(".spec.ts"):
            continue
        if any(part in SKIP for part in path.relative_to(repo_root).parts):
            continue
        item = extract_file(path, repository, commit_sha)
        item["file_path"] = path.relative_to(repo_root).as_posix()
        files.append(item)
    return {"schema_version": "v4-1", "repository": repository, "commit_sha": commit_sha,
            "files": files, "file_count": len(files),
            "evidence_item_count": sum(len(f["imports"])+len(f["symbols"])+len(f["types"])+len(f["api_calls"]) for f in files)}
