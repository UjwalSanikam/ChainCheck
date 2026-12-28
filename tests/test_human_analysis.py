"""Artificial ratings exercise statistical logic, not project quality."""
import csv
import json

import pytest

from src.eval.human_analysis import DIMENSIONS, analyze, build_package, clustered_comparison, ordinal_reliability
from tests.test_research_integrity import recorded_run


def write_ratings(path, mapping, *, partial=False):
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["heval_id", *DIMENSIONS])
        writer.writeheader()
        for row in mapping[:-1] if partial else mapping:
            score = 4 if row["condition"] == "E3_v4" else 3
            writer.writerow({"heval_id": row["heval_id"], **{d: score for d in DIMENSIONS}})


@pytest.fixture
def human_package(recorded_run, tmp_path):
    run, _, _ = recorded_run
    benchmark = tmp_path / "review.json"
    benchmark.write_text(json.dumps({"conditions": ["E0", "E1", "E2", "E3_v3", "E3_v4"], "claims": [
        {"case_id": c, "claim_id": "C1", "claim_text": f"Claim from {c}",
         "review_evidence": [{"source": "TEST_FIXTURE_ONLY", "text": c}]} for c in ("A", "B")]}), encoding="utf-8")
    package = build_package(run, benchmark, tmp_path / "human")
    mapping_path = package / "researcher_only/mapping.json"
    return package, mapping_path, json.loads(mapping_path.read_text())


def test_blinded_forms_share_evidence_and_hide_conditions(human_package):
    package, _, mapping = human_package
    index = {r["heval_id"]: r for r in mapping}
    orders = []
    for path in sorted(package.glob("annotator_*.csv")):
        with path.open(encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f))
        orders.append([r["heval_id"] for r in rows])
        assert len(rows) == 10
        assert all("condition" not in r and r["usefulness"] == "" for r in rows)
        for case in ("A", "B"):
            assert len({r["review_evidence"] for r in rows if index[r["heval_id"]]["case_id"] == case}) == 1
    assert orders[0] != orders[1] != orders[2]


def test_blank_forms_are_not_human_results(human_package):
    package, mapping, _ = human_package
    with pytest.raises(ValueError, match="1-5 integer"):
        analyze(mapping, list(package.glob("annotator_*.csv")))


def test_completed_scores_pair_within_claim_then_cluster(human_package):
    package, mapping, rows = human_package
    paths = sorted(package.glob("annotator_*.csv"))
    for p in paths:
        write_ratings(p, rows)
    report = analyze(mapping, paths)
    result = report["dimensions"]["usefulness"]
    assert result["effect"] == 1
    assert result["repository_clusters"] == 2
    assert result["paired_claims"] == 2
    assert result["two_sided_exact_cluster_signflip_p"] == .5
    assert result["cluster_bootstrap_percentile_95_ci"] == [1, 1]
    assert result["pairwise_exact_rater_agreement"] == 1


def test_partial_and_repeated_raters_are_rejected(human_package):
    package, mapping, rows = human_package
    paths = sorted(package.glob("annotator_*.csv"))
    for p in paths:
        write_ratings(p, rows)
    with pytest.raises(ValueError, match="distinct"):
        analyze(mapping, [paths[0], paths[0]])
    write_ratings(paths[0], rows, partial=True)
    with pytest.raises(ValueError, match="missing, duplicate or unknown"):
        analyze(mapping, paths)


def test_zero_difference_and_signflip_resolution():
    zero = clustered_comparison({"A": [0, 0], "B": [0]})
    assert zero["two_sided_exact_cluster_signflip_p"] == 1
    assert zero["effect"] == 0
    six = clustered_comparison({str(i): [1] for i in range(6)})
    assert six["two_sided_exact_cluster_signflip_p"] == 2 / 64


def test_repository_weight_is_not_claim_count_weight():
    result = clustered_comparison({"A": [1] * 9, "B": [-1]})
    assert result["effect"] == 0
    assert result["paired_claims"] == 10


def test_ordinal_reliability_handles_agreement_disagreement_and_no_variance():
    agreed = ordinal_reliability([[1, 1, 1], [3, 3, 3], [5, 5, 5]])
    assert agreed["ordinal_krippendorff_alpha"] == 1
    assert ordinal_reliability([[3, 3], [3, 3]])["ordinal_krippendorff_alpha"] is None
    opposed = ordinal_reliability([[1, 5], [5, 1], [1, 5], [5, 1]])
    assert opposed["ordinal_krippendorff_alpha"] < 0
