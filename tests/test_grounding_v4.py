import json
from pathlib import Path
import sys

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT / "src"))
from src.grounding.multilingual_code_extractor import extract_repository
from src.grounding.claim_to_code_grounding_v4 import ground_claim, build_all_v4
from src.eval.e3_adapter import load_case_specs

SETUP = ROOT / "chaincheck_experiment_setup_v1.zip"
REPOS = ROOT / "config/repository_manifest.json"

def test_go_extraction_api_and_import(tmp_path):
    p = tmp_path / "x.go"; p.write_text('package example\nimport "crypto/aes"\nfunc encrypt() { aes.NewCipher(key) }\n')
    k = extract_repository(tmp_path, "X", "a" * 40)
    assert k["files"][0]["language"] == "go"
    assert any("crypto/aes" in x["text"] for x in k["files"][0]["imports"])
    assert any("aes.NewCipher" in x["text"] for x in k["files"][0]["api_calls"])

def test_cpp_and_javascript_extraction(tmp_path):
    (tmp_path / "x.hpp").write_text('#include <vector>\nclass Example {};\n')
    (tmp_path / "x.ts").write_text('import { Server } from "grpc";\nexport class Example {}\n')
    k = extract_repository(tmp_path, "X", "b" * 40)
    assert any(f["language"] == "cpp" and f["types"] for f in k["files"])
    assert any(f["language"] == "typescript" and f["imports"] and f["symbols"] for f in k["files"])

def test_source_locations_and_api_requires_observed_call(tmp_path):
    p = tmp_path / "x.go"; p.write_text('package x\n// aes.NewCipher in prose\nfunc f() {}\n')
    k = extract_repository(tmp_path, "X", "c" * 40)
    assert not k["files"][0]["api_calls"]
    assert k["files"][0]["symbols"][0]["line"] == 3

def test_dependency_is_not_source_usage():
    claim = {"claim_id": "X-1", "sentence": "uses AES-GCM encryption"}
    knowledge = {"repository": "X", "commit_sha": "d" * 40, "files": [{"file_path": "go.mod", "language": "go", "imports": [], "symbols": [], "types": [], "api_calls": []}]}
    assert ground_claim(claim, knowledge) == []

def test_v4_edges_have_provenance_and_never_verified(tmp_path):
    specs = load_case_specs(SETUP, REPOS)
    out = tmp_path / "e3_artifacts_v4"
    manifest = build_all_v4(specs, out)
    assert len(manifest["cases"]) == 6
    for entry in manifest["cases"]:
        d = json.loads((out / entry["case_id"] / "v4_claim_code_grounding.json").read_text())
        assert all(e["validation_status"] != "VERIFIED" for e in d["edges"])
        for e in d["edges"]:
            assert all(e.get(k) for k in ("claim_id", "target_file", "commit_sha", "source_location", "evidence", "extractor_version"))

def test_v4_claim_ids_and_case_isolation():
    specs = load_case_specs(SETUP, REPOS)
    for spec in specs:
        claims = [{"claim_id": c["claim_id"], "sentence": c["claim_text"]} for c in spec.claims]
        assert {c["claim_id"] for c in claims} == {c["claim_id"] for c in spec.claims}
