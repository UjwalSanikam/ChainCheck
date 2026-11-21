import json
from pathlib import Path

import pytest

from src.eval.experiment_adapter import load_items, take_global_budget
from src.eval.experiment_runner import build_manifest


ROOT = Path(__file__).parents[1]
SETUP = ROOT / "chaincheck_experiment_setup_v1.zip"


def test_all_conditions_load_without_running_generation():
    for condition in ("E0", "E1", "E2", "E3"):
        items = load_items(condition, SETUP)
        assert items
        assert len(take_global_budget(items)) <= 20


def test_e0_context_is_claim_only():
    item = load_items("E0", SETUP)[0]
    assert set(item.model_context()) == {"case_id", "claim_id", "claim_text"}


def test_manifest_is_explicitly_preparation_only():
    manifest = build_manifest("E0", SETUP, ROOT)
    assert manifest["status"] == "PREPARATION_ONLY"
    assert manifest["real_experiments_run"] is False
    assert manifest["actual_generated_question_count"] == 0


def test_schema_only_e3_can_never_fall_back_to_generation_as_e0():
    item = load_items("E3", SETUP)[0]
    assert item.enumeration_only is True
