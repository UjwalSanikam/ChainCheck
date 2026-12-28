import pytest
from scripts import package_heldout_review as review


def artifacts(monkeypatch):
    # Explicit software fixture; no real reviewer ratings are generated.
    claim = {
        "case_id": "TEST",
        "claim_id": "C1",
        "claim_text": "Test claim",
        "review_evidence": [{"source_url": "https://example.org/test-only"}],
    }
    spec = {"conditions": [*review.PRIMARY, "REMOVE_IMPORTING_FILE"], "claims": [claim]}
    rows = [
        {
            "case_id": "TEST",
            "claim_id": "C1",
            "condition": condition,
            "provenance_verified": True,
            "question": "Which evidence supports this test-only claim?",
        }
        for condition in review.PRIMARY
    ]
    audit = {
        "status": "FAIL",
        "errors": ["TEST_ONLY secondary failed"],
        "question_validation": rows,
    }
    monkeypatch.setattr(review, "read_json", lambda _: spec)
    monkeypatch.setattr(review, "audit_run", lambda *args: audit)
    return audit


def test_primary_package_preserves_all_claims_and_discloses_secondary_failures(
    tmp_path, monkeypatch
):
    artifacts(monkeypatch)
    result = review.package(tmp_path, tmp_path / "review")
    assert result["items"] == 2
    assert result["full_three_condition_artifact_status"] == "FAIL"
    assert result["full_audit_errors"]
    assert result["quality_scores_generated"] is False


def test_no_silent_exclusion_of_failed_primary_question(tmp_path, monkeypatch):
    audit = artifacts(monkeypatch)
    audit["question_validation"][0]["provenance_verified"] = False
    with pytest.raises(ValueError, match="no complete-case"):
        review.package(tmp_path, tmp_path / "review")
    assert not (tmp_path / "review").exists()
