import subprocess
import pytest
from src.reliability_v6 import gate, sha, citations, snapshot, compare
from scripts.reliability_v6_study import hard_negatives


def data():
    text = "def reverse(x):\n    return x[::-1]\n"
    evidence = {
        "id": "E1",
        "path": "impl.py",
        "line_start": 1,
        "line_end": 2,
        "source_sha256": sha(text.encode()),
        "text": text.rstrip("\n"),
    }
    return {"evidence": [evidence], "relations": []}, {"impl.py": {"raw": text.encode()}}


def test_grouped_citations_and_invalid_reference_are_not_silently_fixed():
    assert citations("Why [E1, E2]?") == ["E1", "E2"]
    packet, sources = data()
    result = gate(packet, "Why [E1, E999]?", sources)
    assert result["status"] == "BLOCKED"
    assert result["original_question"] == "Why [E1, E999]?"
    assert result["display_question"] != result["original_question"]
    assert result["unknown_citations"] == ["E999"]


def test_hash_drift_and_missing_citations_block_display():
    packet, sources = data()
    assert gate(packet, "Why?", sources)["status"] == "BLOCKED"
    sources["impl.py"]["raw"] += b"# changed\n"
    assert "SOURCE_SPAN_UNVERIFIED" in gate(packet, "Why [E1]?", sources)["errors"]


def test_valid_static_evidence_never_becomes_semantically_verified():
    packet, sources = data()
    result = gate(packet, "What tests support this [E1]?", sources)
    assert result["status"] == "REVIEW_REQUIRED"
    assert result["semantic_support"] == "NOT_VERIFIED"
    assert gate(packet, "What tests support this? [E1]", sources)["status"] == "REVIEW_REQUIRED"


def test_empty_evidence_requests_verification_and_benchmark_reports_misses():
    assert (
        gate({"evidence": []}, "What evidence supports the claim?", {})["status"]
        == "EVIDENCE_REQUEST"
    )
    benchmark = hard_negatives()
    assert any(not c["matches_desired_status"] for c in benchmark["cases"])
    assert all(c["result"]["semantic_support"] == "NOT_VERIFIED" for c in benchmark["cases"])


def test_git_snapshots_detect_changed_added_removed_evidence_and_claims(tmp_path):
    def git(*args):
        return subprocess.check_output(["git", "-C", str(tmp_path), *args], text=True).strip()

    git("init")
    (tmp_path / "impl.py").write_text("before\n")
    git("add", "impl.py")
    git(
        "-c",
        "user.name=Software Test",
        "-c",
        "user.email=test@example.invalid",
        "commit",
        "-m",
        "fixture1",
    )
    old = git("rev-parse", "HEAD")
    (tmp_path / "impl.py").write_text("after\n")
    (tmp_path / "new.py").write_text("new\n")
    git("add", ".")
    git(
        "-c",
        "user.name=Software Test",
        "-c",
        "user.email=test@example.invalid",
        "commit",
        "-m",
        "fixture2",
    )
    new = git("rev-parse", "HEAD")
    before = snapshot(tmp_path, old, ["impl.py", "new.py"])
    after = snapshot(tmp_path, new, ["impl.py", "new.py"])
    before["claims"] = {"C1": ["impl.py"]}
    change = compare(before, after)
    assert change["claims_to_recheck"] == ["C1"]
    assert {x["status"] for x in change["files"]} == {"CHANGED", "ADDED"}
    assert compare(after, before)["files"][1]["status"] == "REMOVED"
    with pytest.raises(ValueError):
        snapshot(tmp_path, old, ["../outside"])
