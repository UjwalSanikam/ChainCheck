import json
from pathlib import Path

import web.server as server


def _payload():
    return {
        "pitch": "data/raw/pitch_decks/halcyon_ai_pitch_deck.pdf",
        "repo": "data/raw/repositories/open-webui",
        "patents": "data/raw/patents",
        "provider": "ollama",
        "model": "qwen2.5-coder:latest",
    }


def test_live_validation_rejects_missing_inputs(monkeypatch):
    monkeypatch.setattr(server, "_ollama_models", lambda: ["qwen2.5-coder:latest"])
    payload = _payload()
    payload["pitch"] = "does/not/exist.pdf"
    normalized, errors = server._validate_live_payload(payload)
    assert normalized is None
    assert "Pitch deck not found." in errors


def test_live_validation_does_not_fallback_when_model_is_missing(monkeypatch):
    monkeypatch.setattr(server, "_ollama_models", lambda: ["phi3:latest"])
    normalized, errors = server._validate_live_payload(_payload())
    assert normalized is None
    assert any("qwen2.5-coder:latest" in error and "MODEL NOT AVAILABLE" in error for error in errors)


def test_live_command_uses_selected_model_without_substitution():
    command = server._build_live_command(_payload())
    assert command[-2:] == ["--model", "qwen2.5-coder:latest"]


def test_live_payload_requires_current_run_outputs(tmp_path):
    from demo.artifact_adapter import ReplayArtifactError, build_live_payload

    try:
        build_live_payload(tmp_path, {"questions.json"})
    except ReplayArtifactError as exc:
        assert "fused_knowledge_graph.json" in str(exc)
    else:
        raise AssertionError("stale/incomplete live artifacts were accepted")


def test_current_run_uses_real_deterministic_fallback_questions_when_llm_output_is_empty(monkeypatch, tmp_path):
    import demo.artifact_adapter as adapter

    processed = tmp_path / "processed"
    processed.mkdir()
    (processed / "halcyon_ai_pitch_deck_parsed.json").write_text(json.dumps({"technical_claims": []}))
    (processed / "structured_evidence.json").write_text(json.dumps({"evidence_objects": []}))
    (processed / "fused_knowledge_graph.json").write_text(json.dumps({"nodes": [], "edges": []}))
    (processed / "hop_chains.json").write_text(json.dumps({"chains": []}))
    (processed / "questions.json").write_text(json.dumps({"questions": []}))
    (processed / "due_diligence_questions.json").write_text(json.dumps({
        "questions": [{"generated_question": f"Fallback question {i}"} for i in range(9)]
    }))
    (processed / "audited_vc_report.json").write_text(json.dumps({"audited_items": []}))
    monkeypatch.setattr(server, "PROCESSED_DIR", processed)
    build_live_payload = adapter.build_live_payload

    changed = {
        "halcyon_ai_pitch_deck_parsed.json", "structured_evidence.json",
        "fused_knowledge_graph.json", "hop_chains.json", "questions.json",
        "due_diligence_questions.json", "audited_vc_report.json",
    }
    payload = build_live_payload(processed, changed)
    assert payload["questions_count"] == 9
    assert payload["question_source"] == "Deterministic fallback"
    assert payload["questions"][0]["generated_question"]
    assert payload["evidence"]["status"] == "UNAVAILABLE"
    assert payload["provenance"]["status"] == "UNAVAILABLE"
