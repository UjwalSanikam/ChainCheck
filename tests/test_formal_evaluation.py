import json
from pathlib import Path

from src.eval.formal_evaluation import evaluate

ROOT = Path(__file__).parents[1]

def test_formal_evaluation_covers_all_frozen_instances():
    data = evaluate(ROOT / "experiments/controlled_experiment_v1")
    assert len(data["question_validation"]) == 100
    assert len(data["claim_results"]) == 100
    assert all(x["valid"] for x in data["question_validation"])

def test_unsupported_ground_truth_is_not_converted_to_metrics():
    data = evaluate(ROOT / "experiments/controlled_experiment_v1")
    assert data["faithfulness"]["status"] == "NOT_SUPPORTED_BY_CURRENT_GROUND_TRUTH"
    assert data["finding_evaluation"]["status"] == "NOT_SUPPORTED_BY_CURRENT_GROUND_TRUTH"
    assert data["edge_evaluation"]["status"] == "NOT_SUPPORTED_BY_CURRENT_GROUND_TRUTH"

def test_evaluation_does_not_touch_generation_manifest():
    root = ROOT / "experiments/controlled_experiment_v1"
    before = (root / "config/prompt_manifest.json").read_bytes()
    evaluate(root)
    assert (root / "config/prompt_manifest.json").read_bytes() == before
