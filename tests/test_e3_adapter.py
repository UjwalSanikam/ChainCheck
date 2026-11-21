import json
import subprocess
from pathlib import Path

import pytest

from src.eval.e3_adapter import load_case_specs, _claim_seed

ROOT = Path(__file__).parents[1]
SETUP = ROOT / "chaincheck_experiment_setup_v1.zip"
REPOS = ROOT / "config/repository_manifest.json"


def test_all_six_case_specs_are_authoritative_and_ordered():
    specs = load_case_specs(SETUP, REPOS)
    assert [s.case_id for s in specs] == ["CLICKHOUSE", "WEAVIATE", "COSIGN", "FORMANCE_LEDGER", "ORY_HYDRA", "HASHICORP_VAULT"]
    assert sum(len(s.claims) for s in specs) == 20


def test_claim_seed_excludes_ground_truth():
    spec = load_case_specs(SETUP, REPOS)[0]
    seed = _claim_seed(spec)
    serialized = json.dumps(seed)
    assert "human_validation" not in serialized
    assert "human_validation_rationale" not in serialized


def test_wrong_repository_sha_fails_before_artifact_build(tmp_path):
    specs = load_case_specs(SETUP, REPOS)
    bad = specs[0]
    checkout = tmp_path / "checkout"
    checkout.mkdir()
    subprocess.run(["git", "init", str(checkout)], check=True, stdout=subprocess.DEVNULL)
    (checkout / "README").write_text("fixture\n")
    subprocess.run(["git", "-C", str(checkout), "add", "README"], check=True)
    subprocess.run(["git", "-C", str(checkout), "-c", "user.name=Test", "-c", "user.email=test@example.com", "commit", "-m", "fixture"], check=True, stdout=subprocess.DEVNULL)
    object.__setattr__(bad, "repository_path", checkout)
    object.__setattr__(bad, "commit_sha", "0" * 40)
    from src.eval.e3_adapter import build_case
    with pytest.raises(ValueError, match="checkout SHA"):
        build_case(bad, tmp_path)


def test_built_e3_artifacts_cover_all_cases_without_evaluation_fields():
    root = ROOT / "experiments/e3_artifacts"
    manifest = json.loads((root / "e3_manifest.json").read_text())
    assert manifest["status"] == "VALIDATED"
    assert len(manifest["cases"]) == 6
    for case in manifest["cases"]:
        processed = root / case["case_id"] / "processed"
        for name in ("startup_parsed.json", "codebase_knowledge.json",
                     "codebase_knowledge_full.json", "benchmark_repository_evidence.json",
                     "claim_code_grounding.json", "fused_knowledge_graph.json",
                     "hop_chains.json", "e3_context.json", "external_evidence.json"):
            assert (processed / name).exists()
        serialized = " ".join(p.read_text(encoding="utf-8") for p in processed.glob("*.json"))
        assert "human_validation" not in serialized
        assert "human_validation_rationale" not in serialized


def test_docker_is_not_required_by_native_artifact_layout():
    assert not (ROOT / "Dockerfile").exists()
    assert not (ROOT / "Dockerfile.ollama").exists()
    assert not (ROOT / "docker-compose.yml").exists()


def test_clickhouse_false_positive_modules_are_not_grounded():
    grounding = json.loads((ROOT / "experiments/e3_artifacts/CLICKHOUSE/processed/claim_code_grounding.json").read_text())
    serialized = json.dumps(grounding)
    assert "utils.backupview.clickhouse_backupview" not in serialized
    assert "ci.workflows.optimize_clickhouse" not in serialized


def test_e3_artifacts_are_case_isolated_and_claim_ids_are_authoritative():
    specs = {s.case_id: s for s in load_case_specs(SETUP, REPOS)}
    for case_id, spec in specs.items():
        processed = ROOT / "experiments/e3_artifacts" / case_id / "processed"
        context = json.loads((processed / "e3_context.json").read_text())
        assert {c["claim_id"] for c in context["claims"]} == {c["claim_id"] for c in spec.claims}
        knowledge = json.loads((processed / "codebase_knowledge.json").read_text())
        assert knowledge.get("case_id") == case_id


def test_e3_provenance_and_repository_evidence_are_current_case_only():
    manifest = json.loads((ROOT / "experiments/e3_artifacts/e3_manifest.json").read_text())
    for entry in manifest["cases"]:
        case_id = entry["case_id"]
        case_root = ROOT / "experiments/e3_artifacts" / case_id
        provenance = json.loads((case_root / "provenance.json").read_text())
        evidence = json.loads((case_root / "processed/benchmark_repository_evidence.json").read_text())
        assert provenance["case_id"] == case_id
        assert evidence["case_id"] == case_id
        expected_ids = {
            claim["claim_id"]
            for case in load_case_specs(SETUP, REPOS)
            if case.case_id == case_id
            for claim in case.claims
        }
        assert {c["claim_id"] for c in evidence["claims"]} == expected_ids
        assert all("human_validation" not in json.dumps(c) for c in evidence["claims"])


def test_representative_repository_evidence_reaches_e3_artifacts():
    expected = {
        "CLICKHOUSE": "src/Core/Block.h",
        "WEAVIATE": "adapters/handlers/grpc/server.go",
        "ORY_HYDRA": "jwk/handler.go",
        "HASHICORP_VAULT": "vault/barrier_aes_gcm.go",
    }
    for case_id, relative_path in expected.items():
        evidence = json.loads((ROOT / "experiments/e3_artifacts" / case_id / "processed/benchmark_repository_evidence.json").read_text())
        files = {c["repository_evidence"].get("repository_file") for c in evidence["claims"]}
        assert relative_path in files


def test_representative_evidence_is_not_in_v3_python_module_view():
    representatives = {
        "CLICKHOUSE": ("CH-CLAIM-001", "src/Core/Block.h"),
        "COSIGN": ("CS-CLAIM-002", "pkg/cosign/tlog.go"),
        "FORMANCE_LEDGER": ("FL-CLAIM-001", "internal/controller/ledger/numscript_parser.go"),
        "HASHICORP_VAULT": ("VLT-CLAIM-001", "vault/barrier_aes_gcm.go"),
        "ORY_HYDRA": ("OH-CLAIM-003", "jwk/handler.go"),
        "WEAVIATE": ("WV-CLAIM-003", "adapters/handlers/grpc/server.go"),
    }
    for case_id, (claim_id, evidence_path) in representatives.items():
        processed = ROOT / "experiments/e3_artifacts" / case_id / "processed"
        view = json.loads((processed / "codebase_knowledge.json").read_text())
        modules = view["import_graph_structure"]["nodes"]
        module_text = json.dumps(modules)
        assert evidence_path not in module_text
        assert all(not str(node.get("id", "")).endswith(('.go', '.cpp', '.h', '.js')) for node in modules)
        claims = json.loads((processed / "startup_parsed.json").read_text())["technical_claims"]
        assert any(c["claim_id"] == claim_id and c["sentence"] for c in claims)


def test_frozen_v3_representative_zero_result_is_reproducible(tmp_path):
    from src.grounding.claim_to_code_grounding import run_grounding

    cases = ["CLICKHOUSE", "COSIGN", "FORMANCE_LEDGER", "HASHICORP_VAULT", "ORY_HYDRA", "WEAVIATE"]
    for case_id in cases:
        processed = ROOT / "experiments/e3_artifacts" / case_id / "processed"
        result = run_grounding(
            processed / "startup_parsed.json",
            processed / "codebase_knowledge.json",
            ROOT / "data/raw/repositories" / case_id,
            use_semantic=True,
            regenerate_graphml_after=False,
        )
        assert result["counts"]["num_claims_grounded"] == 0
        assert result["edges"] == []
