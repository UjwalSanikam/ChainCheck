import csv
import json

import pytest

from src.eval.annotation_validation import make_guide_forms, validate_chain_labels, validate_claim_labels


@pytest.fixture
def guide_inputs(tmp_path):
    prepared = tmp_path / "prepared"
    (prepared / "config").mkdir(parents=True)
    (prepared / "retrieval").mkdir()
    (prepared / "config/benchmark.json").write_text(json.dumps({"claims": [
        {"case_id": "TEST", "claim_id": "X", "claim_text": "TEST_ONLY claim", "silver_files": ["SECRET_REFERENCE"]}]}))
    (prepared / "config/protocol.json").write_text(json.dumps({"repositories": [
        {"case_id": "TEST", "repository": "test/fixture", "commit": "a"*40, "checkout": "TEST", "prefixes": [""]}]}))
    (prepared / "retrieval/context_selection.json").write_text(json.dumps([
        {"case_id": "TEST", "claim_id": "X", "candidate_chain": None}]))
    forms = make_guide_forms(prepared, tmp_path / "forms")
    return prepared, forms


def test_guide_form_is_blank_and_does_not_reveal_silver_references(guide_inputs):
    _, forms = guide_inputs
    text = (forms / "claim_source_labels.csv").read_text()
    assert "SECRET_REFERENCE" not in text
    with (forms / "claim_source_labels.csv").open(newline="") as f:
        row = next(csv.DictReader(f))
    assert not row["support_status"] and not row["reviewer_name"]


def test_blank_guide_forms_do_not_become_expert_labels(guide_inputs):
    prepared, forms = guide_inputs
    with pytest.raises(ValueError, match="actual reviewer"):
        validate_claim_labels(forms / "claim_source_labels.csv", prepared)


def test_duplicate_and_unknown_claim_labels_are_rejected(guide_inputs):
    prepared, forms = guide_inputs
    path = forms / "claim_source_labels.csv"
    with path.open(newline="") as f:
        rows = list(csv.DictReader(f))
    rows[0].update(reviewer_name="TEST_REVIEWER", rationale="Fixture judgment only", claim_id="UNKNOWN")
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys()); w.writeheader(); w.writerows(rows)
    with pytest.raises(ValueError, match="unknown"):
        validate_claim_labels(path, prepared)
