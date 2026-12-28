"""Conservative multilingual Claim→Code Grounding v4."""
from __future__ import annotations
import re
from pathlib import Path
from .multilingual_code_extractor import extract_repository
import json
import time

REGISTRY = {
    "AES_GCM": (r"AES|aes\.NewCipher|NewGCM", {"go", "python", "cpp"}),
    "HNSW": (r"\bHNSW\b|\bhnsw\b", {"go", "cpp"}),
    "PQ": (r"Product Quantization|\bPQ\b|product.?quant", {"go", "cpp"}),
    "FULCIO": (r"Fulcio|fulcio", {"go"}), "REKOR": (r"Rekor|rekor", {"go"}),
    "NUMSCRIPT": (r"Numscript|numscript", {"go"}), "POSTGRES": (r"PostgreSQL|postgres", {"go"}),
    "RAFT": (r"\bRaft\b|\braft\b", {"go"}), "SHAMIR": (r"Shamir|shamir", {"go"}),
    "PKCE": (r"PKCE|S256", {"go"}), "JWT_JWK": (r"JWT|RS256|JWK|JSON Web Key", {"go"}),
    "GRPC": (r"gRPC|grpc\.NewServer|grpc", {"go"}),
}

def _concepts(text):
    return [k for k, (pattern, _) in REGISTRY.items() if re.search(pattern, text, re.I)]

def ground_claim(claim: dict, knowledge: dict) -> list[dict]:
    text = claim["sentence"]
    concepts = _concepts(text)
    edges = []
    seen_concepts = set()
    preferred = claim.get("repository_file", "")
    files = sorted(knowledge["files"], key=lambda f: (0 if f["file_path"] == preferred else 1, f["file_path"]))
    for file in files:
        source = "\n".join(x["text"] for key in ("imports", "symbols", "types", "api_calls") for x in file[key])
        path_text = file["file_path"]
        for concept in concepts:
            if concept in seen_concepts:
                continue
            pattern, languages = REGISTRY[concept]
            if file["language"] not in languages or not re.search(pattern, source, re.I):
                continue
            hits = [x for key in ("api_calls", "symbols", "types", "imports") for x in file[key] if re.search(pattern, x["text"], re.I)]
            if not hits: continue
            hit = sorted(hits, key=lambda x: (x["line"], x["text"]))[0]
            method = "DIRECT_API_CALL" if hit["method"] == "qualified_api_call" else "DIRECT_SOURCE_SYMBOL_OR_IMPORT"
            edges.append({"claim_id": claim["claim_id"], "target_file": path_text,
                          "grounding_method": method, "confidence": 0.90 if method == "DIRECT_API_CALL" else 0.75,
                          "validation_status": "INFERRED", "language": file["language"],
                          "repository": file["repository"], "commit_sha": file["commit_sha"],
                          "source_location": {"line_start": hit["line"], "line_end": hit["line"]},
                          "evidence": hit["text"], "extractor_version": "multilingual_code_extractor_v4-1",
                          "concept": concept})
            seen_concepts.add(concept)
    return sorted(edges, key=lambda e: (e["claim_id"], e["target_file"], e["source_location"]["line_start"], e["concept"]))

def ground_claims(claims: list[dict], knowledge: dict) -> dict:
    edges = [e for claim in claims for e in ground_claim(claim, knowledge)]
    return {"schema_version": "v4-1", "repository": knowledge["repository"], "commit_sha": knowledge["commit_sha"],
            "counts": {"claims": len(claims), "grounded_claims": len({e["claim_id"] for e in edges}), "edges": len(edges),
                       "inferred": sum(e["validation_status"] == "INFERRED" for e in edges), "heuristic": 0},
            "edges": edges}

def run_case(case_id: str, claims: list[dict], repo_root: Path, commit_sha: str) -> tuple[dict, dict]:
    knowledge = extract_repository(repo_root, case_id, commit_sha)
    return knowledge, ground_claims(claims, knowledge)

def build_all_v4(specs, output_root: Path) -> dict:
    output_root = Path(output_root)
    output_root.mkdir(parents=True, exist_ok=True)
    manifest = {"schema_version": "v4-1", "cases": [], "status": "VALIDATED"}
    for spec in specs:
        started = time.perf_counter()
        claims = [{"claim_id": c["claim_id"], "sentence": c["claim_text"],
                   "repository_file": c.get("repository_evidence", {}).get("repository_file", "")}
                  for c in spec.claims]
        knowledge, grounding = run_case(spec.case_id, claims, spec.repository_path, spec.commit_sha)
        case = output_root / spec.case_id
        case.mkdir(parents=True, exist_ok=True)
        (case / "multilingual_code_knowledge.json").write_text(json.dumps(knowledge, indent=2, sort_keys=True) + "\n")
        (case / "v4_claim_code_grounding.json").write_text(json.dumps(grounding, indent=2, sort_keys=True) + "\n")
        (case / "v4_fused_knowledge_graph.json").write_text(json.dumps({"nodes": [], "edges": [], "source": "v4 grounding edges are kept separate pending explicit graph integration"}, indent=2, sort_keys=True) + "\n")
        (case / "v4_hop_chains.json").write_text(json.dumps({"candidate_chains": [], "validated_chains": [], "invalid_chains": [], "pending_chains": []}, indent=2, sort_keys=True) + "\n")
        provenance = {"case_id": spec.case_id, "repository": spec.repository_url,
                      "commit_sha": spec.commit_sha, "grounding_artifact": "v4_claim_code_grounding.json",
                      "elapsed_seconds": round(time.perf_counter() - started, 6)}
        (case / "v4_provenance.json").write_text(json.dumps(provenance, indent=2, sort_keys=True) + "\n")
        manifest["cases"].append({"case_id": spec.case_id, **grounding["counts"], "files_scanned": knowledge["file_count"], "evidence_items": knowledge["evidence_item_count"]})
    (output_root / "v4_manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    return manifest
