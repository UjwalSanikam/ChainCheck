from pathlib import Path

from src.eval.experiment_adapter import load_items
from src.eval.experiment_generation import (build_ollama_payload, build_prompt,
                                            generate_one, mock_provider, validate_question)
from src.eval.experiment_runner import dry_run_condition

ROOT = Path(__file__).parents[1]
SETUP = ROOT / "chaincheck_experiment_setup_v1.zip"


def test_condition_prompts_expose_actual_evidence_boundaries():
    e0, e1, e2 = (load_items(x, SETUP)[0] for x in ("E0", "E1", "E2"))
    p0, p1, p2 = map(build_prompt, (e0, e1, e2))
    assert e0.claim_text in p0 and "repository_file" not in p0
    assert e1.evidence["repository_evidence"]["repository_file"] in p1
    assert e1.evidence["repository_evidence"]["repository_file"] not in p0
    assert "CASE-LEVEL EXTERNAL EVIDENCE" in p2
    assert "dependencies" in p2 and "knowledge_graph" not in p2


def test_mock_receives_exact_prompt_and_persists_artifacts(tmp_path):
    item = load_items("E1", SETUP)[0]
    seen = []
    def provider(prompt, **kwargs):
        seen.append((prompt, kwargs))
        return mock_provider(prompt, **kwargs)
    result = generate_one(item, provider, prompt_path=tmp_path / "p.txt",
                          raw_output_path=tmp_path / "o.txt")
    assert result.generation_status == "SUCCESS"
    assert seen[0][0] == (tmp_path / "p.txt").read_text()
    assert result.question and (tmp_path / "o.txt").read_text() == result.question


def test_failed_generation_is_failed_without_template_fallback(tmp_path):
    item = load_items("E0", SETUP)[0]
    result = generate_one(item, lambda *_args, **_kwargs: "not a question",
                          prompt_path=tmp_path / "p.txt")
    assert result.generation_status == "FAILED"
    assert result.question is None
    assert result.error["exception_class"] == "ValueError"


def test_question_validation_counts_sentences_without_splitting_common_abbreviations():
    assert validate_question("Is this supported, e.g. in production?")
    assert validate_question("First question? Follow-up sentence. Final sentence!")
    try:
        validate_question("One? Two. Three! Four.")
    except ValueError as exc:
        assert "three-sentence" in str(exc)
    else:
        raise AssertionError("four sentences must be rejected")


def test_e3_generation_is_blocked():
    item = load_items("E3", SETUP)[0]
    try:
        build_prompt(item)
    except RuntimeError as exc:
        assert str(exc) == "E3_ARTIFACTS_NOT_AVAILABLE"
    else:
        raise AssertionError("schema-only E3 must not build a prompt")


def test_mock_end_to_end_runs_exactly_20_units_per_condition(tmp_path):
    runs = {}
    for condition in ("E0", "E1", "E2"):
        results = dry_run_condition(condition, SETUP, tmp_path / condition, ROOT)
        runs[condition] = results
        assert len(results) == 20
        assert all(r["generation_status"] == "SUCCESS" for r in results)
        assert all(r["experiment_id"] == "MOCK_DRY_RUN" for r in results)
    assert [r["claim_id"] for r in runs["E0"]] == [r["claim_id"] for r in runs["E1"]]
    assert [r["claim_id"] for r in runs["E1"]] == [r["claim_id"] for r in runs["E2"]]


def test_locked_ollama_payload_is_explicit_but_not_sent():
    payload = build_ollama_payload("prompt")
    assert payload["model"] == "qwen2.5-coder:latest"
    assert payload["options"] == {"temperature": 0, "num_predict": 512}
