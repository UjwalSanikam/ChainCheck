import json

from demo.artifact_adapter import build_demo_payload, completeness, raw_artifact


def test_halcyon_replay_loads_from_real_artifacts():
    payload = build_demo_payload()
    assert payload["case"]["mode"] == "REPLAY"
    assert payload["claim"]["id"] == "claim_0002"


def test_exact_claim_question_and_trace_are_replayed():
    payload = build_demo_payload()
    assert payload["claim"]["text"] == "Every layer - ingestion,\n \n indexing, ranking, and serving - is built and owned in-house."
    assert payload["question"]["chain_id"] == "chain_0001"
    assert payload["provenance"]["traceability_id"] == "TRC-53109B752BBF-1786817085"


def test_graph_counts_and_unavailable_states_are_artifact_based():
    payload = build_demo_payload()
    assert payload["graph"]["nodes"] == 1110
    assert payload["graph"]["edges"] == 4442
    assert payload["grounding"]["status"] == "UNAVAILABLE"
    assert payload["reasoning"]["path"] == ["claim_0002", "patent:patent_US12511322"]
    assert payload["reasoning"]["hop_chains_count"] == 0


def test_completeness_reports_missing_grounding_and_empty_hops():
    report = completeness()
    assert all(item["available"] for item in report["checks"])
    assert report["grounding"]["available"] is False
    assert report["hop_chains"]["available"] is False


def test_raw_artifact_is_allowlisted_by_manifest():
    data = raw_artifact("questions")
    assert data["questions"][0]["chain_id"] == "chain_0001"
