"""Synthetic integrity fixtures test the evaluator, never research outcomes."""
import hashlib
import json
import zipfile
from pathlib import Path

import pytest

from src.eval.artifact_integrity import CONDITIONS, artifact_path, audit_run
from src.eval.formal_evaluation import evaluate, write_evaluation
from src.eval.controlled_experiment import run_experiment


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value), encoding="utf-8")


@pytest.fixture
def recorded_run(tmp_path):
    root = tmp_path / "run"
    rows, prompts = [], []
    for condition in CONDITIONS:
        for case, claim in (("A", "C1"), ("B", "C1")):
            stem = f"{condition}/{case}/{claim}"
            prompt = f"Fixture claim from {case}; condition {condition}"
            path = root / "prompts" / f"{stem}.txt"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(prompt.encode("utf-8"))
            meta = {"condition": condition, "case_id": case, "claim_id": claim,
                    "prompt_path": f"prompts/{stem}.txt",
                    "prompt_hash": hashlib.sha256(prompt.encode()).hexdigest(),
                    "model": "TEST_ONLY", "digest": "TEST_DIGEST", "temperature": 0,
                    "max_tokens": 128, "system_prompt_version": "TEST_ONLY"}
            question = "Which evidence supports this claim?"
            raw_path, normalized_path = f"raw/{stem}.json", f"normalized/{stem}.json"
            write_json(root / raw_path, {"response": question + "\n"})
            write_json(root / normalized_path, {"question": question})
            prompts.append(meta)
            rows.append({**meta, "question": question, "status": "SUCCESS", "timestamp": "2026-01-01T00:00:00Z",
                         "raw_path": raw_path, "normalized_path": normalized_path})
    write_json(root / "config/prompt_manifest.json", prompts)
    write_json(root / "provenance/results.json", rows)
    archive = tmp_path / "setup.zip"
    with zipfile.ZipFile(archive, "w") as z:
        z.writestr("eval/inputs/e0_claim_only.json", json.dumps({"cases": [
            {"case_id": case, "claims": [{"claim_id": "C1", "claim_text": f"Claim from {case}"}]}
            for case in ("A", "B")]}))
    return root, archive, rows


def test_non_twenty_denominator_and_shared_claim_ids(recorded_run, tmp_path, monkeypatch):
    root, setup, _ = recorded_run
    monkeypatch.chdir(tmp_path.parent)
    data = evaluate(root, setup_zip=setup, repository_root=tmp_path)
    assert data["integrity"]["status"] == "PASS"
    assert {r["claim_text"] for r in data["claim_results"]} == {"Claim from A", "Claim from B"}
    assert all(r["value"] == 1 for r in data["condition_comparison"] if r["metric"] == "valid_question_rate")
    assert data["chain_evaluation"]["cases"]["v4"]["A"]["candidate_chains"] is None
    assert data["faithfulness"]["status"] == "NOT_SUPPORTED_BY_CURRENT_GROUND_TRUTH"


def test_tampered_prompt_cannot_have_full_provenance(recorded_run):
    root, _, rows = recorded_run
    (root / rows[0]["prompt_path"]).write_text("tampered", encoding="utf-8")
    report = audit_run(root, expected_units=[("A", "C1"), ("B", "C1")])
    assert report["status"] == "FAIL"
    assert report["condition_comparison"][0]["provenance_coverage"] == 0.5


def test_missing_generation_and_duplicate_do_not_inflate_rates(recorded_run):
    root, _, rows = recorded_run
    rows[0] = rows[1]
    write_json(root / "provenance/results.json", rows)
    report = audit_run(root, expected_units=[("A", "C1"), ("B", "C1")])
    assert report["status"] == "FAIL"
    assert any("duplicate" in e for e in report["errors"])
    assert any("missing expected" in e for e in report["errors"])
    assert report["condition_comparison"][0]["valid_question_rate"] == 0.5


def test_failed_and_missing_outputs_stay_in_denominator(recorded_run):
    root, _, rows = recorded_run
    (root / rows[0]["raw_path"]).unlink()
    rows[1]["status"] = "FAILED"
    write_json(root / "provenance/results.json", rows)
    report = audit_run(root, expected_units=[("A", "C1"), ("B", "C1")])
    assert report["status"] == "FAIL"
    assert report["condition_comparison"][0]["valid_question_rate"] == 0.5
    assert report["condition_comparison"][0]["provenance_coverage"] == 0


@pytest.mark.parametrize("relative", ["../outside.json", "/tmp/a", "C:\\outside.json", "\\\\server\\file", "D:relative", ""])
def test_artifact_paths_cannot_escape_run(tmp_path, relative):
    with pytest.raises(ValueError):
        artifact_path(tmp_path, relative)


def test_windows_relative_archive_path_is_portable(tmp_path):
    assert artifact_path(tmp_path, "raw\\A.json") == tmp_path / "raw" / "A.json"


def test_evaluation_cannot_overwrite_frozen_run(recorded_run, tmp_path):
    root, setup, _ = recorded_run
    before = {str(p): p.read_bytes() for p in root.rglob("*") if p.is_file()}
    with pytest.raises(ValueError, match="outside"):
        write_evaluation(root, output_dir=root / "evaluation", setup_zip=setup)
    out = tmp_path / "evaluation_v2"
    write_evaluation(root, output_dir=out, setup_zip=setup, repository_root=tmp_path)
    with pytest.raises(FileExistsError):
        write_evaluation(root, output_dir=out, setup_zip=setup, repository_root=tmp_path)
    assert before == {str(p): p.read_bytes() for p in root.rglob("*") if p.is_file()}


def test_historical_runner_refuses_overwrite_before_provider_request(tmp_path, monkeypatch):
    def forbidden(*args, **kwargs):
        raise AssertionError("provider must not be probed")
    monkeypatch.setattr("src.eval.controlled_experiment.ollama_preflight", forbidden)
    with pytest.raises(FileExistsError):
        run_experiment(tmp_path / "missing.zip", tmp_path, tmp_path)


def test_e3_builder_serializes_real_reasoner_objects(tmp_path, monkeypatch):
    """Force one typed trace through the real builder using a tiny test repo."""
    import sys
    from src.eval import e3_adapter
    sys.path.insert(0, str(Path(__file__).parents[1] / "src"))
    from reasoning.path_reasoner import HopChain
    import reasoning.path_reasoner as reasoner
    import grounding.claim_to_code_grounding as grounding

    # This is a serialization test, not a model acquisition/inference test.
    # Preserve the frozen implementation while forcing its local hashing backend.
    monkeypatch.setattr(grounding, "SentenceTransformer", None)

    repo = tmp_path / "TEST_REPO"
    repo.mkdir()
    (repo / "main.py").write_text("import hashlib\ndef digest(data):\n    return hashlib.sha256(data)\n", encoding="utf-8")
    spec = e3_adapter.CaseSpec("TEST_ONLY", "https://example.org/test-only", "a" * 40, repo,
        [{"claim_id": "claim_0001", "claim_text": "This test system computes SHA256 digests."}],
        {"dependencies": {}, "licenses": {}, "patents": {"patents": []}})
    chain = HopChain("test-chain", "claim_0001", ["claim_0001", "module"], ["Claim", "Library"],
                     ["TEST_ONLY"], .5, 1, False, False, {"source": "TEST_FIXTURE"})
    monkeypatch.setattr(e3_adapter, "_verify_repo", lambda s: None)
    monkeypatch.setattr(reasoner, "reason", lambda *a, **kw: [chain])
    result = e3_adapter.build_case(spec, tmp_path / "artifacts")
    context = json.loads((Path(result["artifact_root"]) / "processed/e3_context.json").read_text(encoding="utf-8"))
    assert context["claims"][0]["multi_hop_reasoning_traces"][0]["chain_id"] == "test-chain"
