"""Research-safe generation layer, separate from production question_gen.py.

This module builds condition-specific prompts and supports only mock generation
in this preparation pass. Real providers are intentionally disabled.
"""
from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from .experiment_adapter import ExperimentItem

SYSTEM_PROMPT_VERSION = "experiment-neutral-v1"
OLLAMA_PROVIDER = "ollama"
OLLAMA_MODEL_TAG = "qwen2.5-coder:latest"
OLLAMA_MODEL_ID = "dae161e27b0e"
OLLAMA_TEMPERATURE = 0
MAX_GENERATION_TOKENS = 512
SYSTEM_PROMPT = (
    "You are an adversarial technical due-diligence analyst.\n"
    "Generate exactly ONE sharp technical question that an investor should ask "
    "startup founders about the supplied startup claim and evidence.\n"
    "Use ONLY the supplied information. Do not introduce facts that are not "
    "present in the supplied context. Do not make unsupported claims about "
    "infringement, ownership, licensing, security, or implementation. If "
    "evidence is uncertain or incomplete, ask for clarification or confirmation.\n"
    "Maximum 3 sentences. Output only the question."
)
ALLOWED = {
    "E0": {"claim_text"},
    "E1": {"claim_text", "repository_evidence"},
    "E2": {"claim_text", "repository_evidence", "external_evidence"},
    "E3": {"claim_text", "repository_evidence", "external_evidence",
           "claim_to_code_grounding", "knowledge_graph_edges",
           "multi_hop_reasoning_traces", "provenance_metadata"},
}
FORBIDDEN = {"ground_truth", "human_validation", "reviewer_rationale",
             "evaluator_output", "evaluation_score", "expected_answer",
             "vaultchain"}


def _find_forbidden(value: Any, path: str = "context") -> str | None:
    if isinstance(value, dict):
        for key, child in value.items():
            if key.lower() in FORBIDDEN:
                return f"forbidden field: {path}.{key}"
            found = _find_forbidden(child, f"{path}.{key}")
            if found:
                return found
    elif isinstance(value, list):
        for i, child in enumerate(value):
            found = _find_forbidden(child, f"{path}[{i}]")
            if found:
                return found
    return None


def model_context(item: ExperimentItem) -> dict[str, Any]:
    if item.enumeration_only:
        raise RuntimeError("E3_ARTIFACTS_NOT_AVAILABLE")
    context = item.model_context()
    factual = {k: v for k, v in context.items() if k not in {"case_id", "claim_id"}}
    unknown = set(factual) - ALLOWED[item.condition]
    if unknown:
        raise ValueError(f"fields not allowed for {item.condition}: {sorted(unknown)}")
    found = _find_forbidden(factual)
    if found:
        raise ValueError(found)
    return factual


def _pretty(value: Any) -> str:
    return json.dumps(value, indent=2, ensure_ascii=False, sort_keys=True)


def build_prompt(item: ExperimentItem) -> str:
    """Build the exact user prompt sent to every provider."""
    context = model_context(item)
    sections = [f"STARTUP CLAIM\n{context['claim_text']}"]
    if item.condition in {"E1", "E2", "E3"}:
        sections.append("REPOSITORY EVIDENCE\n" + _pretty(context.get("repository_evidence", {})))
    if item.condition in {"E2", "E3"}:
        sections.append("CASE-LEVEL EXTERNAL EVIDENCE\n" + _pretty(context.get("external_evidence", {})))
    if item.condition == "E3":
        for key, title in (("claim_to_code_grounding", "CLAIM-TO-CODE GROUNDING"),
                           ("knowledge_graph_edges", "KNOWLEDGE GRAPH EDGES"),
                           ("multi_hop_reasoning_traces", "MULTI-HOP REASONING TRACES"),
                           ("provenance_metadata", "PROVENANCE METADATA")):
            sections.append(f"{title}\n" + _pretty(context.get(key, {})))
    return "\n\n".join(sections) + "\n\nGenerate exactly one question."


def validate_question(text: str) -> str:
    cleaned = text.strip()
    if not cleaned or "?" not in cleaned:
        raise ValueError("model output is not a question")
    if len(re.findall(r"\?", cleaned)) != 1:
        raise ValueError("model output must contain exactly one question")
    if cleaned.count("\n") > 0 or re.search(r"(^|\n)\s*[-*]\s", cleaned):
        raise ValueError("model output must not be a list")
    # Protect common abbreviations before counting terminal punctuation. This
    # intentionally stays lightweight and deterministic; it is not NLP.
    without_abbreviations = re.sub(
        r"\b(?:e\.g|i\.e|etc|vs|mr|mrs|ms|dr|fig)\.", "ABBREVIATION", cleaned,
        flags=re.IGNORECASE,
    )
    sentence_count = len(re.findall(r"[.!?]+(?=\s+|$)", without_abbreviations))
    if sentence_count > 3:
        raise ValueError("model output exceeds the three-sentence safety limit")
    return cleaned


@dataclass
class GenerationResult:
    experiment_id: str
    condition: str
    case_id: str
    claim_id: str
    claim_text: str
    question: str | None
    generation_status: str
    provider: str
    model: str
    temperature: Any
    max_tokens: int
    prompt_path: str | None
    raw_output_path: str | None
    timestamp: str
    error: dict[str, Any] | None = None


def mock_provider(prompt: str, **_: Any) -> str:
    """Offline provider used by tests; receives the exact production prompt."""
    return "What implementation detail should the team clarify about this claim?"


def build_ollama_payload(prompt: str, *, model_tag: str = OLLAMA_MODEL_TAG,
                         temperature: int = OLLAMA_TEMPERATURE,
                         max_tokens: int = MAX_GENERATION_TOKENS) -> dict[str, Any]:
    """Build, but do not send, the locked Ollama request payload."""
    return {
        "model": model_tag,
        "stream": False,
        "options": {"temperature": temperature, "num_predict": max_tokens},
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
    }


def generate_one(item: ExperimentItem, provider: Callable[..., str], *,
                 experiment_id: str = "MOCK", model: str = "MOCK",
                 temperature: Any = "NOT_SET", max_tokens: int = 512,
                 prompt_path: Path | None = None, raw_output_path: Path | None = None) -> GenerationResult:
    prompt = build_prompt(item)
    if prompt_path:
        prompt_path.parent.mkdir(parents=True, exist_ok=True)
        prompt_path.write_text(prompt, encoding="utf-8")
    timestamp = datetime.now(timezone.utc).isoformat()
    try:
        output = provider(prompt, model=model, temperature=temperature, max_tokens=max_tokens)
        question = validate_question(output)
        if raw_output_path:
            raw_output_path.parent.mkdir(parents=True, exist_ok=True)
            raw_output_path.write_text(output, encoding="utf-8")
        return GenerationResult(experiment_id, item.condition, item.case_id, item.claim_id,
                                item.claim_text, question, "SUCCESS", "MOCK" if provider is mock_provider else "CUSTOM",
                                model, temperature, max_tokens, str(prompt_path) if prompt_path else None,
                                str(raw_output_path) if raw_output_path else None, timestamp)
    except Exception as exc:
        return GenerationResult(experiment_id, item.condition, item.case_id, item.claim_id,
                                item.claim_text, None, "FAILED", "MOCK" if provider is mock_provider else "CUSTOM",
                                model, temperature, max_tokens, str(prompt_path) if prompt_path else None,
                                str(raw_output_path) if raw_output_path else None, timestamp,
                                {"exception_class": type(exc).__name__, "message": str(exc)})


def persist_result(result: GenerationResult, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(asdict(result), indent=2) + "\n", encoding="utf-8")
