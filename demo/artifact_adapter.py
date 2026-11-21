"""Build a presentation payload strictly from existing replay artifacts."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .config import PROJECT_ROOT, SNAPSHOT_PATH


class ReplayArtifactError(RuntimeError):
    pass


def _read(path: Path) -> dict:
    if not path.exists():
        raise ReplayArtifactError(f"ARTIFACT UNAVAILABLE: {path}")
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ReplayArtifactError(f"ARTIFACT COULD NOT BE PARSED: {path}") from exc
    return value if isinstance(value, dict) else {"items": value}


def manifest() -> dict:
    return _read(SNAPSHOT_PATH)


def _path(key: str) -> Path:
    relative = manifest().get("artifacts", {}).get(key)
    if not relative:
        raise ReplayArtifactError(f"Unknown replay artifact: {key}")
    path = (PROJECT_ROOT / relative).resolve()
    if PROJECT_ROOT not in path.parents:
        raise ReplayArtifactError("Invalid replay artifact path")
    return path


def _claim(data: dict, claim_id: str) -> dict:
    for claim in data.get("technical_claims", []):
        if claim.get("claim_id") == claim_id:
            return claim
    raise ReplayArtifactError(f"Claim unavailable: {claim_id}")


def build_demo_payload() -> dict:
    spec = manifest()
    claim_data = _read(_path("claim"))
    evidence_data = _read(_path("evidence"))
    graph = _read(_path("graph"))
    hops = _read(_path("hop_chains"))
    questions = _read(_path("questions"))
    audit = _read(_path("audit"))
    claim_id = spec["selected_claim_id"]
    chain_id = spec["selected_chain_id"]
    claim = _claim(claim_data, claim_id)
    evidence = next((x for x in evidence_data.get("evidence_objects", [])
                     if x.get("claim_id") == claim_id), None)
    question = next((x for x in questions.get("questions", [])
                     if x.get("chain_id") == chain_id), None)
    audit_item = next((x for x in audit.get("audited_items", [])
                       if x.get("question") == (question or {}).get("question")), None)
    edges = graph.get("edges") or graph.get("links") or []
    metadata = graph.get("metadata", {})
    return {
        "case": {"case_id": spec["case_id"], "display_name": spec["display_name"],
                 "mode": spec["mode"], "read_only": spec["read_only"]},
        "claim": {"id": claim_id, "text": claim.get("sentence", ""),
                  "source": "Halcyon AI pitch deck", "page": claim.get("page"),
                  "status": "OBSERVED"},
        "evidence": evidence or {"status": "UNAVAILABLE"},
        "grounding": {"status": spec.get("grounding_status", "UNAVAILABLE"),
                      "message": "No clean claim-to-code grounding artifact is connected to this root demonstration run."},
        "graph": {"nodes": len(graph.get("nodes", [])), "edges": len(edges),
                  "node_type_counts": metadata.get("node_type_counts", {}),
                  "selected_claim_in_graph": any(n.get("id") == claim_id for n in graph.get("nodes", [])),
                  "relationship_source": "fused_knowledge_graph.json"},
        "reasoning": {"path": (evidence or {}).get("reasoning_path", []),
                      "path_length": (evidence or {}).get("path_length"),
                      "confidence": (evidence or {}).get("confidence_score"),
                      "risk_type": (evidence or {}).get("risk_type"),
                      "source": "structured_evidence.json",
                      "hop_chains_count": len(hops.get("chains", [])),
                      "status": "OBSERVED" if evidence else "UNAVAILABLE"},
        "question": question or {"status": "UNAVAILABLE"},
        "questions": questions.get("questions", []),
        "claims_count": len(claim_data.get("technical_claims", [])),
        "questions_count": len(questions.get("questions", [])),
        "provenance": audit_item or {"status": "UNAVAILABLE"},
        "completeness": completeness(),
    }


def completeness() -> dict:
    spec = manifest()
    checks = []
    for key, relative in spec.get("artifacts", {}).items():
        path = (PROJECT_ROOT / relative).resolve()
        checks.append({"key": key, "path": relative, "available": path.exists()})
    return {
        "checks": checks,
        "grounding": {"available": False, "message": "Claim-to-code grounding is unavailable for this replay."},
        "hop_chains": {"available": False, "message": "No multi-hop chains are present in this replay artifact."},
    }


def raw_artifact(key: str) -> dict:
    return _read(_path(key))


def build_live_payload(processed_dir: Path, changed_files: set[str]) -> dict:
    """Read only artifacts proven to have been written by the current run."""
    required = {"fused_knowledge_graph.json"}
    if not required.issubset(changed_files):
        missing = ", ".join(sorted(required - changed_files))
        raise ReplayArtifactError(
            f"Analysis did not complete successfully. Current-run artifacts missing: {missing}"
        )
    def read_name(name: str) -> dict:
        if name not in changed_files:
            return {"status": "UNAVAILABLE", "artifact": name}
        return _read(processed_dir / name)

    claim_data = read_name("halcyon_ai_pitch_deck_parsed.json")
    evidence_data = read_name("structured_evidence.json")
    graph = read_name("fused_knowledge_graph.json")
    hops = read_name("hop_chains.json")
    questions = read_name("questions.json")
    fallback = read_name("due_diligence_questions.json")
    audit = read_name("audited_vc_report.json")
    claims = claim_data.get("technical_claims", [])
    claim = claims[0] if claims else {}
    evidence = next((x for x in evidence_data.get("evidence_objects", [])
                     if x.get("claim_id") == claim.get("claim_id")), None)
    generated_questions = questions.get("questions", [])
    fallback_questions = fallback.get("questions", [])
    active_questions = generated_questions or fallback_questions
    question = active_questions[0] if active_questions else None
    audit_item = next((x for x in audit.get("audited_items", [])
                       if x.get("question") == (question or {}).get("question")), None)
    edges = graph.get("edges") or graph.get("links") or []
    return {
        "case": {"case_id": "LIVE_RUN", "display_name": "Current analysis",
                 "mode": "LIVE", "read_only": False},
        "claim": {"id": claim.get("claim_id"), "text": claim.get("sentence", ""),
                  "source": claim_data.get("source_file", "Current pitch deck"),
                  "page": claim.get("page"), "status": "OBSERVED" if claim else "UNAVAILABLE"},
        "evidence": evidence or {
            "status": "UNAVAILABLE",
            "message": "No structured evidence record is available for this claim in the current live run.",
        },
        "grounding": {"status": "UNAVAILABLE", "message": "No current-run claim-to-code grounding artifact was produced."},
        "graph": {"nodes": len(graph.get("nodes", [])), "edges": len(edges),
                  "node_type_counts": graph.get("metadata", {}).get("node_type_counts", {}),
                  "relationship_source": "fused_knowledge_graph.json"},
        "reasoning": {"path": (evidence or {}).get("reasoning_path", []),
                      "path_length": (evidence or {}).get("path_length"),
                      "confidence": (evidence or {}).get("confidence_score"),
                      "risk_type": (evidence or {}).get("risk_type"),
                      "source": "structured_evidence.json",
                      "hop_chains_count": len(hops.get("chains", [])),
                      "status": "OBSERVED" if evidence else "UNAVAILABLE",
                      "message": "No multi-hop reasoning chains were produced for this run." if not hops.get("chains") else ""},
        "question": question or {"status": "UNAVAILABLE"},
        "questions": active_questions,
        "question_source": "Ollama / selected model" if generated_questions else ("Deterministic fallback" if fallback_questions else "Unavailable"),
        "claims_count": len(claims),
        "questions_count": len(active_questions),
        "provenance": audit_item or {"status": "UNAVAILABLE"},
        "completeness": {"changed_files": sorted(changed_files)},
    }
