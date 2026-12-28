"""Freeze, acquire and evaluate project-held-out repositories without tuning.

Acquired code is read as text and parsed with ast; never imported or executed.
No replacement, retries of generations or outcome-based exclusions are allowed.
"""
from __future__ import annotations

import argparse
import concurrent.futures
import json
import math
import shutil
import subprocess
from pathlib import Path
from statistics import NormalDist

from .artifact_integrity import read_json, audit_run
from .evidence_contract import prepare as contract_prepare, diagnostics
from .expanded_study import ROOT, run, verify_prepared
from .public_pilot import _save
from .retrieval_study import BM25, contexts
from .source_evidence import chunks, python_import_edges, read_repository, sha256, validate_span, validate_chain


def validate_split(spec):
    repos = [r["repository"].lower().removesuffix(".git") for r in spec["repositories"]]
    previous = {r.lower().removesuffix(".git") for r in spec["development_repositories"]}
    if len(set(repos)) != len(repos) or set(repos) & previous:
        raise ValueError("duplicate or development repository in held-out split")
    if len({r["case_id"] for r in spec["repositories"]}) != len(repos):
        raise ValueError("duplicate case ID")
    if len(repos) != spec["sample_size"]["repositories"]:
        raise ValueError("sample size does not match frozen selection")
    if len({r.split('/')[0] for r in repos}) != len(repos):
        raise ValueError("select distinct repository organizations to reduce family dependence")
    for r in spec["repositories"]:
        if not r.get("claim", "").strip() or not r.get("prefixes"):
            raise ValueError("each repository needs a frozen claim and source scope")


def freeze(config: Path, output: Path):
    spec = read_json(config)
    validate_split(spec)
    output.mkdir(parents=True, exist_ok=False)
    _save(output / "selection_protocol.json", spec)
    for path in sorted((ROOT / "src").rglob("*.py")):
        dest = output / "code" / path.relative_to(ROOT)
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(path.read_bytes())
    files = {p.relative_to(output).as_posix(): sha256(p.read_bytes()) for p in output.rglob("*") if p.is_file()}
    _save(output / "freeze_manifest.json", {"status": "FROZEN_BEFORE_SOURCE_ACQUISITION_AND_GENERATION",
        "files_sha256": files, "model_calls": 0, "source_repositories_acquired": 0})
    return {"repositories": len(spec["repositories"]), "planned_generations": spec["sample_size"]["model_calls"]}


def verify_freeze(frozen):
    manifest = read_json(frozen / "freeze_manifest.json")
    for path, digest in manifest["files_sha256"].items():
        if sha256((frozen / path).read_bytes()) != digest:
            raise ValueError("frozen method/config changed: " + path)
        if path.startswith("code/") and sha256((ROOT / path[5:]).read_bytes()) != digest:
            raise ValueError("active method differs from frozen source: " + path)
    return read_json(frozen / "selection_protocol.json")


def acquire(frozen: Path, output: Path):
    spec = verify_freeze(frozen)
    output.mkdir(parents=True, exist_ok=False)
    def clone(repo):
        destination = output / repo["case_id"]
        try:
            process = subprocess.run(["git", "clone", "--depth", "1", "--", "https://github.com/" + repo["repository"] + ".git",
                                      str(destination)], capture_output=True, text=True, timeout=300)
            if process.returncode:
                raise ValueError(process.stderr[-2000:])
            commit = subprocess.check_output(["git", "-C", str(destination), "rev-parse", "HEAD"], text=True).strip()
            return {**repo, "commit": commit, "checkout": destination.relative_to(ROOT).as_posix(), "status": "ACQUIRED"}
        except (OSError, ValueError, subprocess.SubprocessError) as exc:
            return {**repo, "status": "FAILED", "error": str(exc)}
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        rows = list(pool.map(clone, spec["repositories"]))
    _save(output / "acquisition_manifest.json", {"repositories": rows, "status": "COMPLETE" if all(r["status"] == "ACQUIRED" for r in rows) else "INCOMPLETE",
        "selection_protocol_sha256": sha256((frozen / "selection_protocol.json").read_bytes()),
        "replacement_policy": "NONE; every selected repository remains in denominator"})
    return {"acquired": sum(r["status"] == "ACQUIRED" for r in rows), "planned": len(rows)}


def prepare(frozen: Path, acquisition: Path, base: Path, output: Path):
    spec = verify_freeze(frozen)
    acquired = read_json(acquisition / "acquisition_manifest.json")
    if acquired["status"] != "COMPLETE":
        raise ValueError("incomplete acquisition; cannot drop selected repositories")
    if acquired["selection_protocol_sha256"] != sha256((frozen / "selection_protocol.json").read_bytes()):
        raise ValueError("acquisition belongs to different selection protocol")
    rows = acquired["repositories"]
    if [(r["case_id"], r["repository"], r["claim"], r["prefixes"]) for r in rows] != [
            (r["case_id"], r["repository"], r["claim"], r["prefixes"]) for r in spec["repositories"]]:
        raise ValueError("acquisition selection changed")
    if base.exists() or output.exists():
        raise FileExistsError("fresh preparation directories required")
    sources, selections, claims, all_edges, failures = [], [], [], [], []
    for repo in rows:
        current = read_repository(ROOT / repo["checkout"], case_id=repo["case_id"], repository=repo["repository"], commit=repo["commit"], prefixes=repo["prefixes"])
        production = [s for s in current if s["path"].endswith(".py")]
        if not production:
            raise ValueError("no production source files for " + repo["case_id"])
        # Supporting docs stay in the source manifest/review dossier, not ranking.
        evidence = chunks(production, lines_per_chunk=12, max_chars=800)
        source_map = {(s["case_id"], s["path"]): s for s in current}
        if any(validate_span(e, source_map)["structural_status"] != "VALID" for e in evidence):
            raise ValueError("invalid source excerpt")
        edges, parse_failures = python_import_edges(production)
        lexical = BM25(evidence, 1.2, .75)
        # The selector's semantic output is unused; no dense baseline is claimed.
        selected, chain, _ = contexts(repo["claim"], lexical, lexical, source_map, edges, case_id=repo["case_id"],
                                      max_items=4, max_characters=6000, seed_candidates=2)
        audit = validate_chain(chain, source_map, {e["edge_id"]: e for e in edges}) if chain else None
        if audit and audit["structural_status"] != "VALID":
            raise ValueError("invalid candidate import chain")
        selections.append({"case_id": repo["case_id"], "claim_id": "C01", "contexts": {"IMPORT_GRAPH": selected["IMPORT_GRAPH"]},
            "candidate_chain": chain, "chain_audit": audit, "semantic_chain_validity": "INDEPENDENT_REVIEW_PENDING"})
        claims.append({"case_id": repo["case_id"], "claim_id": "C01", "claim_text": repo["claim"],
            "origin": spec["claim_origin"], "review_evidence": [{"source_url": f"https://github.com/{repo['repository']}/tree/{repo['commit']}",
              "instruction": "Independently inspect the pinned production sources; the claim is an unverified hypothesis, not a ground-truth label."}]})
        sources.extend(current)
        all_edges.extend(edges)
        failures.extend(parse_failures)
    base.mkdir(parents=True, exist_ok=False)
    _save(base / "config/protocol.json", {**spec, "repositories": rows})
    _save(base / "config/benchmark.json", {"conditions": spec["conditions"], "claims": claims, "label_status": "NO_INDEPENDENT_TRUTH_LABELS"})
    _save(base / "config/source_manifest.json", {"files": [{k:v for k,v in s.items() if k != "text"} for s in sources]})
    _save(base / "retrieval/context_selection.json", selections)
    _save(base / "graph/import_edges.json", all_edges)
    (base / "prompts").mkdir()
    shutil.copytree(frozen / "code", base / "code")
    _save(base / "prepared_manifest.json", {"study_id": spec["study_id"], "status": "FROZEN_BEFORE_GENERATION",
        "files_sha256": {p.relative_to(base).as_posix(): sha256(p.read_bytes()) for p in base.rglob("*") if p.is_file()},
        "sources": len(sources), "claims": len(claims), "candidate_chains": sum(bool(s["candidate_chain"]) for s in selections),
        "source_span_integrity": "PASS", "parse_failures": failures, "model_calls": 0})
    return contract_prepare(base, output, preserve_identity=True)


def summarize(frozen: Path, run_root: Path, output: Path):
    spec = verify_freeze(frozen)
    verify_prepared(run_root)
    benchmark = read_json(run_root / "config/benchmark.json")
    audit = audit_run(run_root, [(c["case_id"], c["claim_id"]) for c in benchmark["claims"]], spec["conditions"])
    diag = diagnostics(run_root)
    n = spec["sample_size"]["repositories"]
    successes = diag["successful"]
    # Conservative operational interval: a repository succeeds only if all its calls do.
    completed_repos = sum(p["complete_pair"] for p in diag["pairs"])
    p, z = completed_repos/n, NormalDist().inv_cdf(.975)
    center, half = (p+z*z/(2*n))/(1+z*z/n), z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/(1+z*z/n)
    result = {"study_id": spec["study_id"], "project_repository_disjoint": True,
        "model_pretraining_disjoint": "UNKNOWN_NOT_CLAIMED", "repositories": n,
        "claims": len(benchmark["claims"]), "planned_generations": spec["sample_size"]["model_calls"],
        "successful_generations": successes, "artifact_integrity": audit["status"], "artifact_errors": audit["errors"],
        "repository_complete_generations": completed_repos, "repository_completion_wilson_95": [center-half, center+half],
        "interval_scope": "Descriptive binomial working-model interval; purposive/related projects limit population interpretation",
        "path_repositories": sum(p["has_candidate_chain"] for p in diag["pairs"]),
        "questions_with_unknown_citations": sum(bool(p["citation_errors"]) for p in diag["pairs"]),
        "sample_size_plan": spec["sample_size"], "human_usefulness": "AWAITING_INDEPENDENT_RATINGS",
        "semantic_grounding": "AWAITING_INDEPENDENT_LABELS", "diagnostics": diag,
        "conclusion": "Completed automated held-out transfer test; no quality improvement or validated human-outcome power claim"}
    with output.open("x", encoding="utf-8") as f:
        f.write(json.dumps(result, indent=2) + "\n")
    return {k: v for k,v in result.items() if k not in ("diagnostics", "sample_size_plan", "artifact_errors")}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("freeze", "acquire", "prepare", "run", "summarize"))
    parser.add_argument("--config", type=Path, default=ROOT / "config/heldout_v5.json")
    parser.add_argument("--frozen", type=Path, default=ROOT / "research/heldout_v5/frozen_001")
    parser.add_argument("--sources", type=Path, default=ROOT / "data/raw/heldout_v5")
    parser.add_argument("--base", type=Path, default=ROOT / "research/heldout_v5/base_prepared_001")
    parser.add_argument("--prepared", type=Path, default=ROOT / "research/heldout_v5/prepared_001")
    parser.add_argument("--run", type=Path, default=ROOT / "research/heldout_v5/run_001")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.command == "freeze":
        result = freeze(args.config, args.frozen)
    elif args.command == "acquire":
        result = acquire(args.frozen, args.sources)
    elif args.command == "prepare":
        manifest = prepare(args.frozen, args.sources, args.base, args.prepared)
        result = {k: manifest[k] for k in ("study_id", "claims", "candidate_chains", "prompts")}
    elif args.command == "run":
        verify_freeze(args.frozen)
        result = run(args.prepared, args.run)
        print(json.dumps({"artifact_integrity": result["status"]}))
        return 0 if result["status"] == "PASS" else 1
    else:
        if args.output is None:
            parser.error("summarize requires --output")
        result = summarize(args.frozen, args.run, args.output)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    raise SystemExit(main())
