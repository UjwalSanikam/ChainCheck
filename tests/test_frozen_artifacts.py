import hashlib
import importlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).parents[1]


def test_frozen_grounding_hash_and_manifest():
    manifest = json.loads((ROOT / "config/frozen_artifacts.json").read_text())
    entry = manifest["claim_to_code_grounding_v3"]
    actual = hashlib.sha256((ROOT / entry["path"]).read_bytes()).hexdigest()
    assert actual == entry["sha256"]
    assert actual == "e0be6a06f3d1732f9c9dd9889dd47646e24c89df4dbf3a9bcf35e52fce81d56e"


def test_frozen_grounding_module_imports():
    sys.path.insert(0, str(ROOT / "src"))
    try:
        module = importlib.import_module("grounding.claim_to_code_grounding")
        assert hasattr(module, "ground_claim")
    finally:
        sys.path.pop(0)


def test_experiment_configuration_is_locked_without_unknown_guesses():
    config = json.loads((ROOT / "config/experiment_generation.json").read_text())
    assert config["provider"] == "ollama"
    assert config["model_tag"] == "qwen2.5-coder:latest"
    assert config["model_identifier"] == "dae161e27b0e"
    assert config["temperature"] == 0
    assert config["max_generation_tokens"] == 512
    assert config["embedding_backend"].startswith("deterministic_local_hashing_384_default")
