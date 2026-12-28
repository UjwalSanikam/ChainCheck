"""Explicitly separate tests requiring the unavailable historical archive.

Default fresh-clone runs report these as SKIPPED, not passed. Release/archive
verification must use --require-research-artifacts, which fails on missing data.
No synthetic fixture is substituted for the historical research results.
"""
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SETUP = "chaincheck_experiment_setup_v1.zip"
E3 = "experiments/e3_artifacts/e3_manifest.json"
RUN = "experiments/controlled_experiment_v1/provenance/results.json"
HUMAN = "experiments/controlled_experiment_v1/human_evaluation"


def pytest_addoption(parser):
    parser.addoption("--require-research-artifacts", action="store_true", default=False,
                     help="Fail instead of skipping tests when external research inputs are missing")


def _requirements(item):
    module, name = Path(item.path).name, item.originalname or item.name
    if module == "test_e3_adapter.py":
        if name == "test_docker_is_not_required_by_native_artifact_layout":
            return []
        if name == "test_frozen_v3_representative_zero_result_is_reproducible":
            return [SETUP, E3] + [f"data/raw/repositories/{c}/.git" for c in (
                "CLICKHOUSE", "COSIGN", "FORMANCE_LEDGER", "HASHICORP_VAULT", "ORY_HYDRA", "WEAVIATE")]
        return [SETUP, E3] if name not in {
            "test_all_six_case_specs_are_authoritative_and_ordered", "test_claim_seed_excludes_ground_truth",
            "test_wrong_repository_sha_fails_before_artifact_build"} else [SETUP]
    if module == "test_experiment_adapter.py":
        return [SETUP]
    if module == "test_experiment_generation.py" and name not in {
        "test_question_validation_counts_sentences_without_splitting_common_abbreviations",
        "test_locked_ollama_payload_is_explicit_but_not_sent"}:
        return [SETUP]
    if module == "test_formal_evaluation.py":
        return [SETUP, RUN, E3]
    if module == "test_grounding_v4.py" and name in {
        "test_v4_edges_have_provenance_and_never_verified", "test_v4_claim_ids_and_case_isolation"}:
        paths = [SETUP]
        if name == "test_v4_edges_have_provenance_and_never_verified":
            paths += [f"data/raw/repositories/{c}/.git" for c in (
                "CLICKHOUSE", "COSIGN", "FORMANCE_LEDGER", "HASHICORP_VAULT", "ORY_HYDRA", "WEAVIATE")]
        return paths
    if module == "test_human_evaluation_package.py":
        return [f"{HUMAN}/annotator_0{i}/blinded_questions.csv" for i in (1, 2, 3)] + [
            f"{HUMAN}/researcher_only/researcher_only_mapping.json"]
    return []


def pytest_collection_modifyitems(config, items):
    for item in items:
        required = _requirements(item)
        if required:
            item.add_marker(pytest.mark.research_artifacts)
            missing = [p for p in required if not (ROOT / p).exists()]
            if missing:
                reason = "External research artifacts unavailable: " + ", ".join(missing)
                if config.getoption("--require-research-artifacts"):
                    # Fail during setup, allowing the independent tests to run.
                    item.user_properties.append(("missing_research_artifacts", reason))
                else:
                    item.add_marker(pytest.mark.skip(reason=reason))


def pytest_runtest_setup(item):
    for key, reason in item.user_properties:
        if key == "missing_research_artifacts":
            pytest.fail(reason, pytrace=False)
