"""Leakage-controlled adapters for the ChainCheck E0-E3 benchmark.

This module is preparation infrastructure only.  It does not call an LLM,
run the production pipeline, or evaluate generated questions.
"""
from __future__ import annotations

import json
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any

CONDITIONS = ("E0", "E1", "E2", "E3")
INPUT_FILES = {
    "E0": "eval/inputs/e0_claim_only.json",
    "E1": "eval/inputs/e1_claim_repository.json",
    "E2": "eval/inputs/e2_claim_repository_external.json",
    "E3": "eval/inputs/e3_full_chaincheck.json",
}
FORBIDDEN_KEYS = {
    "ground_truth", "ground_truth_labels", "human_validation",
    "human_validation_labels", "reviewer_rationales", "expected_answer",
    "evaluation_scores", "evaluator_outputs", "correct", "vaultchain",
}


@dataclass(frozen=True)
class ExperimentItem:
    condition: str
    case_id: str
    claim_id: str
    claim_text: str
    evidence: dict[str, Any]
    enumeration_only: bool = False

    def model_context(self) -> dict[str, Any]:
        """Return the sole context that may be serialized into a model prompt."""
        result = {"case_id": self.case_id, "claim_id": self.claim_id,
                  "claim_text": self.claim_text}
        result.update(self.evidence)
        return result

def _assert_no_forbidden(value: Any, path: str = "input") -> None:
    if isinstance(value, dict):
        for key, child in value.items():
            if key.lower() in FORBIDDEN_KEYS:
                raise ValueError(f"forbidden evaluation field at {path}.{key}")
            _assert_no_forbidden(child, f"{path}.{key}")
    elif isinstance(value, list):
        for i, child in enumerate(value):
            _assert_no_forbidden(child, f"{path}[{i}]")


def _read_json_from_zip(archive: Path, member: str) -> dict[str, Any]:
    with zipfile.ZipFile(archive) as zf:
        try:
            raw = zf.read(member)
        except KeyError as exc:
            raise FileNotFoundError(f"{member} is not present in {archive}") from exc
    data = json.loads(raw.decode("utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{member} must contain a JSON object")
    return data


def load_items(condition: str, setup_zip: Path) -> list[ExperimentItem]:
    """Load one condition from the authoritative setup archive."""
    if condition not in CONDITIONS:
        raise ValueError(f"condition must be one of {CONDITIONS}")
    data = _read_json_from_zip(setup_zip, INPUT_FILES[condition])
    # The supplied E3 file is intentionally schema-only in this preparation
    # pass.  Reuse the authoritative claim list solely to enumerate work; do
    # not invent the pending grounding/graph artifacts.
    enumeration_only = condition == "E3" and not data.get("cases")
    if enumeration_only:
        data = _read_json_from_zip(setup_zip, INPUT_FILES["E0"])
    _assert_no_forbidden(data)
    items: list[ExperimentItem] = []
    for case in data.get("cases", []):
        for claim in case.get("claims", []):
            known = {"case_id", "claim_id", "claim_text"}
            evidence = {k: v for k, v in claim.items() if k not in known}
            if "external_evidence" in case:
                evidence["external_evidence"] = case["external_evidence"]
            items.append(ExperimentItem(condition, case["case_id"],
                                        claim["claim_id"], claim["claim_text"], evidence,
                                        enumeration_only=enumeration_only))
    if not items:
        raise ValueError(f"{condition} contains no claims")
    return items


def build_prompt_context(item: ExperimentItem) -> dict[str, Any]:
    """Adapter boundary: preserve evidence, never add production/evaluation data."""
    return item.model_context()


def take_global_budget(items: list[ExperimentItem], budget: int = 20) -> list[ExperimentItem]:
    if budget < 0:
        raise ValueError("budget must be non-negative")
    return items[:budget]
