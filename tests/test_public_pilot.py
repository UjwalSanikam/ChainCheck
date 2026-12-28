import hashlib
import json
from io import BytesIO

import pytest

from src.eval.public_pilot import materialize, fetch_sources


@pytest.fixture
def public_inputs(tmp_path):
    root = tmp_path / "sources"
    root.mkdir()
    files = []
    for path, text in (("CASE/README.md", "A documented feature."), ("CASE/go.mod", "module test-only\nrequire example.org/lib v1.0.0")):
        p = root / path
        p.parent.mkdir(exist_ok=True)
        p.write_bytes(text.encode())
        files.append({"path": path, "case_id": "CASE", "sha256": hashlib.sha256(text.encode()).hexdigest(), "source_url": "https://example.org/test-only"})
    (root / "source_manifest.json").write_text(json.dumps({"status": "COMPLETE", "files": files}), encoding="utf-8")
    benchmark = tmp_path / "benchmark.json"
    benchmark.write_text(json.dumps({"conditions": ["P0", "P1", "P2"], "claims": [
        {"case_id": "CASE", "claim_id": "TEST-1", "claim_text": "Feature claim", "review_evidence": [
            {"source_path": "CASE/README.md", "quote": "documented feature"}]}]}), encoding="utf-8")
    return benchmark, root


def test_pilot_evidence_boundaries_and_determinism(public_inputs):
    benchmark, root = public_inputs
    prepared = materialize(benchmark, root)
    assert prepared == materialize(benchmark, root)
    assert len(prepared) == 3
    assert "documented feature" not in prepared[0][1]
    assert "documented feature" in prepared[1][1]
    assert "declared_dependencies" not in prepared[1][1]
    assert "declared_dependencies" in prepared[2][1]


def test_source_tamper_stops_before_generation(public_inputs):
    benchmark, root = public_inputs
    (root / "CASE/README.md").write_text("changed", encoding="utf-8")
    with pytest.raises(ValueError, match="checksum"):
        materialize(benchmark, root)


def test_invented_excerpt_is_rejected(public_inputs):
    benchmark, root = public_inputs
    data = json.loads(benchmark.read_text())
    data["claims"][0]["review_evidence"][0]["quote"] = "a fabricated claim"
    benchmark.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(ValueError, match="does not occur"):
        materialize(benchmark, root)


def test_source_acquisition_requires_immutable_commits(tmp_path):
    config = tmp_path / "config.json"
    config.write_text(json.dumps({"repositories": [{"repository": "test/repo", "case_id": "CASE", "commit": "main", "files": ["README.md"]}]}), encoding="utf-8")
    with pytest.raises(ValueError, match="immutable"):
        fetch_sources(config, tmp_path / "output")
    assert json.loads((tmp_path / "output/source_manifest.json").read_text())["status"] == "INCOMPLETE"


def test_source_acquisition_resolves_relative_output_and_records_hashes(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr("src.eval.public_pilot.urlopen", lambda *a, **kw: BytesIO(b"TEST_ONLY_SOURCE"))
    config = tmp_path / "config.json"
    config.write_text(json.dumps({"repositories": [{"repository": "test/repo", "case_id": "CASE", "commit": "a" * 40, "files": ["README.md"]}]}), encoding="utf-8")
    from pathlib import Path
    report = fetch_sources(config, Path("relative-output"))
    assert report["status"] == "COMPLETE"
    assert report["files"][0]["path"] == "CASE/README.md"
    assert report["files"][0]["sha256"] == hashlib.sha256(b"TEST_ONLY_SOURCE").hexdigest()
