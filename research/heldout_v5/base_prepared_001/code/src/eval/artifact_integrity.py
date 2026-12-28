"""Read-only checks of recorded generations; never infer scientific quality.

All metrics here describe file integrity or output format. They do not measure
faithfulness, evidence correctness, multi-hop validity or investor usefulness.
"""
from __future__ import annotations

import hashlib
import json
from collections import Counter
from pathlib import Path, PureWindowsPath

from .experiment_generation import validate_question

CONDITIONS = ("E0", "E1", "E2", "E3_v3", "E3_v4")


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def artifact_path(root: Path, relative: str) -> Path:
    """Accept portable archive paths, refusing absolute paths and traversal."""
    if not isinstance(relative, str) or not relative:
        raise ValueError("artifact path must be a nonempty relative string")
    if PureWindowsPath(relative).drive or relative.startswith(("/", "\\")):
        raise ValueError(f"absolute artifact path rejected: {relative}")
    path = (root / relative.replace("\\", "/")).resolve()
    if not path.is_relative_to(root.resolve()):
        raise ValueError(f"artifact path escapes run directory: {relative}")
    return path


def identity(row: dict) -> tuple[str, str, str]:
    key = tuple(row.get(k) for k in ("condition", "case_id", "claim_id"))
    if not all(isinstance(x, str) and x for x in key):
        raise ValueError("each generation needs condition, case_id and claim_id")
    return key


def audit_run(root: Path, expected_units=None, conditions=CONDITIONS) -> dict:
    """Audit observed outputs against an optional independent expected claim set.

    Missing/duplicated/failed units remain in the report. Missing files never
    become 100% provenance coverage. The caller supplies (case_id, claim_id)
    pairs from the benchmark rather than deriving completeness from outputs.
    """
    root = Path(root).resolve()
    errors = []
    results = read_json(root / "provenance/results.json")
    prompts = read_json(root / "config/prompt_manifest.json")
    if not isinstance(results, list) or not isinstance(prompts, list):
        raise ValueError("results and prompt manifests must be JSON lists")
    if not results:
        errors.append("no recorded generations")
    keys = [identity(r) for r in results]
    prompt_keys = [identity(r) for r in prompts]
    for label, values in (("results", keys), ("prompt_manifest", prompt_keys)):
        for key, count in Counter(values).items():
            if count > 1:
                errors.append(f"duplicate {label} identity: {key}")
    by_prompt = {identity(r): r for r in prompts}
    if set(keys) != set(prompt_keys):
        errors.append("result and prompt manifest identities differ")
    expected = None
    if expected_units is not None:
        units = set(expected_units)
        if not units:
            raise ValueError("independent expected claim set must not be empty")
        expected = {(c, case, claim) for c in conditions for case, claim in units}
        for key in sorted(expected - set(keys)):
            errors.append(f"missing expected generation: {key}")
        for key in sorted(set(keys) - expected):
            errors.append(f"unexpected generation: {key}")
    rows = []
    for r, key in zip(results, keys):
        row_errors = []
        valid = False
        raw_matches = False
        question = None
        try:
            raw = read_json(artifact_path(root, r.get("raw_path")))
            norm = read_json(artifact_path(root, r.get("normalized_path")))
            question = norm.get("question")
            validate_question(question)
            valid = True
            # The generator trims leading/trailing whitespace only.
            raw_matches = isinstance(raw.get("response"), str) and raw["response"].strip() == question
            if not raw_matches:
                row_errors.append("raw response differs from normalized question")
            if raw.get("model") is not None and raw["model"] != r.get("model"):
                row_errors.append("raw response model differs from recorded model")
            if raw.get("done") is False or raw.get("done_reason") == "length":
                row_errors.append("provider response is incomplete or token-truncated")
            if "question" in r and r["question"] != question:
                row_errors.append("provenance question differs from normalized question")
        except (OSError, ValueError, TypeError, AttributeError) as exc:
            row_errors.append(f"invalid question artifacts: {exc}")
        if r.get("status") != "SUCCESS":
            row_errors.append("generation status is not SUCCESS")
        prompt_verified = False
        try:
            p = by_prompt[key]
            prompt_bytes = artifact_path(root, p["prompt_path"]).read_bytes()
            digest = hashlib.sha256(prompt_bytes).hexdigest()
            if digest != p.get("prompt_hash") or digest != r.get("prompt_hash"):
                raise ValueError("prompt SHA-256 mismatch")
            for field in ("model", "digest", "temperature", "max_tokens", "system_prompt_version"):
                if p.get(field) is None or p.get(field) != r.get(field):
                    raise ValueError(f"missing or inconsistent prompt metadata: {field}")
            if not r.get("timestamp"):
                raise ValueError("generation timestamp missing")
            prompt_verified = True
        except (OSError, ValueError, TypeError, KeyError) as exc:
            row_errors.append(f"invalid prompt provenance: {exc}")
        if key[0] not in conditions:
            row_errors.append(f"unknown condition: {key[0]}")
        row = {"condition": key[0], "case_id": key[1], "claim_id": key[2],
               "valid": valid, "question": question, "raw_matches_normalized": raw_matches,
               "provenance_verified": prompt_verified and raw_matches and valid and not row_errors,
               "errors": row_errors}
        rows.append(row)
        errors.extend(f"{'/'.join(key)}: {e}" for e in row_errors)
    comparison = []
    for condition in conditions:
        observed = [r for r in rows if r["condition"] == condition]
        denominator = len({u[1:] for u in expected if u[0] == condition}) if expected is not None else len(observed)
        # Count identities once. Duplicates invalidate the audit, never inflate rates.
        unique = {(r["case_id"], r["claim_id"]): r for r in observed
                  if expected is None or (condition, r["case_id"], r["claim_id"]) in expected}
        comparison.append({"condition": condition, "expected": denominator if expected is not None else None,
                           "observed": len(observed), "valid_question_rate":
                           sum(r["valid"] for r in unique.values()) / denominator if denominator else None,
                           "provenance_coverage":
                           sum(r["provenance_verified"] for r in unique.values()) / denominator if denominator else None})
    return {"schema_version": "artifact-integrity-v2", "status": "PASS" if not errors else "FAIL",
            "expected_coverage_checked": expected is not None, "errors": errors,
            "question_validation": rows, "condition_comparison": comparison,
            "quality_metrics": "NOT_MEASURED"}
