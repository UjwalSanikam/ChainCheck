"""Case-isolated, native E3 artifact builder.

This builder creates evidence artifacts only. It never calls Ollama and never
reads evaluation labels. Benchmark claims are authoritative inputs; repository
and graph artifacts are produced by the existing ChainCheck components.
"""
from __future__ import annotations

import hashlib
import json
import shutil
import sys
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
import zipfile

ROOT = Path(__file__).resolve().parents[2]
EXPECTED_CASES = ("CLICKHOUSE", "WEAVIATE", "COSIGN", "FORMANCE_LEDGER", "ORY_HYDRA", "HASHICORP_VAULT")
GROUNDING_SHA = "e0be6a06f3d1732f9c9dd9889dd47646e24c89df4dbf3a9bcf35e52fce81d56e"
FORBIDDEN = {"human_validation", "human_validation_rationale", "ground_truth",
             "reviewer_rationales", "vaultchain", "evaluation_scores"}


@dataclass(frozen=True)
class CaseSpec:
    case_id: str
    repository_url: str
    commit_sha: str
    repository_path: Path
    claims: list[dict[str, Any]]
    external: dict[str, Any]


def _read_member(zf: zipfile.ZipFile, name: str) -> Any:
    return json.loads(zf.read(name).decode("utf-8"))


def load_case_specs(setup_zip: Path, repository_manifest: Path) -> list[CaseSpec]:
    setup_zip = Path(setup_zip)
    manifest = json.loads(Path(repository_manifest).read_text(encoding="utf-8"))
    repos = {x["case_id"]: x for x in manifest["repositories"]}
    specs = []
    with zipfile.ZipFile(setup_zip) as zf:
        for case_id in EXPECTED_CASES:
            meta = _read_member(zf, f"output/{case_id}/case_metadata.json")
            claims = _read_member(zf, f"output/{case_id}/claims.json")["claims"]
            external = {
                "dependencies": _read_member(zf, f"output/{case_id}/dependencies.json"),
                "licenses": _read_member(zf, f"output/{case_id}/licenses.json"),
                "patents": _read_member(zf, f"output/{case_id}/patents.json"),
            }
            repo = repos[case_id]
            if repo["expected_sha"] != meta["commit_sha"]:
                raise ValueError(f"{case_id}: setup/repository manifest SHA mismatch")
            if repo["actual_sha"] != repo["expected_sha"]:
                raise ValueError(f"{case_id}: repository is not checked out at expected SHA")
            specs.append(CaseSpec(case_id, meta["repository_url"], meta["commit_sha"],
                                  ROOT / repo["checkout_path"], claims, external))
    return specs


def _assert_no_forbidden(value: Any, path: str = "artifact") -> None:
    if isinstance(value, dict):
        for k, v in value.items():
            if k.lower() in FORBIDDEN:
                raise ValueError(f"ground-truth/evaluation field in {path}.{k}")
            _assert_no_forbidden(v, f"{path}.{k}")
    elif isinstance(value, list):
        for i, v in enumerate(value):
            _assert_no_forbidden(v, f"{path}[{i}]")


def _write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def _hash_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _claim_seed(spec: CaseSpec) -> dict[str, Any]:
    # Human/evaluation fields are deliberately omitted. Public source metadata
    # is retained as provenance, while claim text remains unchanged.
    claims = []
    for c in spec.claims:
        claims.append({
            "claim_id": c["claim_id"], "sentence": c["claim_text"],
            "claim_type": c.get("claim_type", "general"),
            "source_url": c.get("source_url"), "source_title": c.get("source_title"),
            "source_type": c.get("source_type"), "source_location": c.get("source_location"),
            "repository_evidence": c.get("repository_evidence", {}),
        })
    return {"case_id": spec.case_id, "technical_claims": claims,
            "metadata": {"source": "chaincheck_experiment_setup_v1", "case_id": spec.case_id}}


def _verify_repo(spec: CaseSpec) -> None:
    import subprocess
    actual = subprocess.check_output(["git", "-C", str(spec.repository_path), "rev-parse", "HEAD"], text=True).strip()
    if actual != spec.commit_sha:
        raise ValueError(f"{spec.case_id}: checkout SHA {actual} != {spec.commit_sha}")
    if subprocess.check_output(["git", "-C", str(spec.repository_path), "status", "--porcelain"], text=True):
        raise ValueError(f"{spec.case_id}: repository checkout is dirty")


def _production_grounding_view(codebase: dict[str, Any]) -> dict[str, Any]:
    """Keep actual production modules out of CI/tooling false-positive paths.

    The full parser output remains preserved separately. This view only removes
    clearly non-production namespaces before the frozen grounder sees them.
    """
    excluded = {"ci", ".github", "tests", "test", "testing", "utils", "scripts"}
    graph = codebase.get("import_graph_structure") or {"nodes": [], "edges": []}
    nodes = [n for n in graph.get("nodes", [])
             if not any(part.lower() in excluded for part in str(n.get("id", "")).split("."))]
    ids = {n.get("id") for n in nodes}
    edges = [e for e in graph.get("edges", [])
             if e.get("source") in ids and e.get("target") in ids]
    view = dict(codebase)
    view["import_graph_structure"] = {"nodes": nodes, "edges": edges}
    view["grounding_view"] = "production_source_excluding_ci_tooling_tests"
    return view


def build_case(spec: CaseSpec, output_root: Path) -> dict[str, Any]:
    """Build and validate one isolated case; no model/provider calls occur."""
    _verify_repo(spec)
    case_root = Path(output_root) / spec.case_id
    if case_root.exists():
        raise FileExistsError(f"refusing to overwrite existing case artifacts: {case_root}")
    processed = case_root / "processed"
    processed.mkdir(parents=True)
    claims_path = processed / "startup_parsed.json"
    _write_json(claims_path, _claim_seed(spec))
    _write_json(processed / "external_evidence.json", spec.external)
    _write_json(processed / "knowledge_base.json", spec.external["patents"])

    sys.path.insert(0, str(ROOT))
    sys.path.insert(0, str(ROOT / "src"))
    from extractors.github_parser import build_dependency_map, build_import_graph, build_codebase_knowledge, graph_to_serializable
    dep_map = build_dependency_map(spec.repository_path)
    import_graph, import_analysis = build_import_graph(spec.repository_path)
    codebase = build_codebase_knowledge(dep_map, import_analysis, import_graph)
    # The native parser legitimately returns None when a repository has no
    # importable source files (Cosign at this pinned commit). Downstream native
    # consumers require an empty graph mapping, not a fabricated node set.
    if codebase.get("import_graph_structure") is None:
        codebase["import_graph_structure"] = {"nodes": [], "edges": []}
    codebase["case_id"] = spec.case_id
    codebase["repository_commit_sha"] = spec.commit_sha
    _write_json(processed / "dependency_map.json", dep_map)
    _write_json(processed / "import_graph.json", graph_to_serializable(import_graph))
    _write_json(processed / "codebase_knowledge_full.json", codebase)
    grounding_codebase = _production_grounding_view(codebase)
    _write_json(processed / "codebase_knowledge.json", grounding_codebase)
    _write_json(processed / "benchmark_repository_evidence.json",
                {"case_id": spec.case_id, "claims": [
                    {"claim_id": c["claim_id"], "repository_evidence": c.get("repository_evidence", {})}
                    for c in spec.claims
                ]})

    from extractors.license_parser import run_license_scan
    run_license_scan(case_root)
    from graph.knowledge_fusion import KnowledgeFusionPipeline
    fusion = KnowledgeFusionPipeline(case_root, similarity_threshold=0.40)
    fusion.fuse_knowledge_domains()
    fusion.export_fused_graph()

    from grounding.claim_to_code_grounding import run_grounding
    grounding = run_grounding(claims_path, processed / "codebase_knowledge.json",
                              spec.repository_path, processed / "fused_knowledge_graph.json",
                              use_semantic=True, regenerate_graphml_after=False)
    _write_json(processed / "claim_code_grounding.json", grounding)

    from reasoning.path_reasoner import load_graph, reason, save_chains
    chains = reason(load_graph(processed / "fused_knowledge_graph.json"), max_hops=3,
                    chain_threshold=0.45)
    save_chains(chains, processed / "hop_chains.json")

    grounding_edges = grounding.get("edges", [])
    graph_data = json.loads((processed / "fused_knowledge_graph.json").read_text(encoding="utf-8"))
    graph_edges = graph_data.get("edges", [])
    e3_claims = []
    for claim in spec.claims:
        cid = claim["claim_id"]
        e3_claims.append({
            "claim_id": cid,
            "claim_text": claim["claim_text"],
            "repository_evidence": claim.get("repository_evidence", {}),
            "external_evidence": spec.external,
            "claim_to_code_grounding": [e for e in grounding_edges if e.get("claim_id") == cid],
            "knowledge_graph_edges": [e for e in graph_edges
                                      if e.get("source") == cid or e.get("target") == cid],
            "multi_hop_reasoning_traces": [asdict(c) for c in chains if c.start_node == cid],
            "provenance_metadata": {"case_id": spec.case_id, "repository_commit_sha": spec.commit_sha},
        })
    _write_json(processed / "e3_context.json", {
        "case_id": spec.case_id, "repository_commit_sha": spec.commit_sha,
        "claims": e3_claims,
    })

    provenance = {"case_id": spec.case_id, "repository_commit_sha": spec.commit_sha,
                  "repository_url": spec.repository_url, "generated_at": datetime.now(timezone.utc).isoformat(),
                  "artifacts": {p.name: _hash_file(p) for p in processed.glob("*.json")}}
    _write_json(case_root / "provenance.json", provenance)
    _assert_no_forbidden(provenance)
    required = ("startup_parsed.json", "codebase_knowledge.json", "codebase_knowledge_full.json",
                "benchmark_repository_evidence.json", "claim_code_grounding.json",
                "fused_knowledge_graph.json", "hop_chains.json", "e3_context.json",
                "external_evidence.json")
    missing = [x for x in required if not (processed / x).exists()]
    if missing:
        raise RuntimeError(f"{spec.case_id}: missing artifacts {missing}")
    return {"case_id": spec.case_id, "repository_commit_sha": spec.commit_sha,
            "artifact_root": str(case_root), "status": "GENUINE_ARTIFACTS_BUILT"}


def build_all(setup_zip: Path, repository_manifest: Path, output_root: Path) -> list[dict[str, Any]]:
    specs = load_case_specs(setup_zip, repository_manifest)
    if [s.case_id for s in specs] != list(EXPECTED_CASES):
        raise ValueError("case order does not match canonical case order")
    results = [build_case(s, output_root) for s in specs]
    _write_json(Path(output_root) / "e3_manifest.json", {"status": "VALIDATED", "cases": results})
    return results
