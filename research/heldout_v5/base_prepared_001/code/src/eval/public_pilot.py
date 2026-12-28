"""Acquire pinned public documents and run a separately identified pilot.

This intentionally does not reconstruct missing v1 data or claim to evaluate
the graph pipeline. P0/P1/P2 isolate claim, public documentation and declared
dependencies. Declarations are not evidence of runtime usage or infringement.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
import re
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen

from .artifact_integrity import artifact_path, read_json
from .experiment_generation import SYSTEM_PROMPT, validate_question


def _save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def fetch_sources(config: Path, output: Path):
    config = read_json(Path(config))
    output = Path(output).resolve()
    output.mkdir(parents=True, exist_ok=False)
    manifest = {"schema_version": "public-pilot-sources-v2", "files": [], "status": "INCOMPLETE"}
    try:
        for repo in config["repositories"]:
            if not re.fullmatch(r"[a-f0-9]{40}", repo["commit"]):
                raise ValueError("public sources require immutable 40-character commit IDs")
            if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repo["repository"]):
                raise ValueError("invalid GitHub owner/repository")
            for name in repo["files"]:
                destination = artifact_path(output, repo["case_id"] + "/" + name)
                url = f"https://raw.githubusercontent.com/{repo['repository']}/{repo['commit']}/{name}"
                with urlopen(Request(url, headers={"User-Agent": "ChainCheck-research-pilot/2"}), timeout=30) as response:
                    content = response.read(2_000_001)
                if len(content) > 2_000_000:
                    raise ValueError("source document exceeds the 2 MB pilot limit")
                content.decode("utf-8")
                destination.parent.mkdir(parents=True, exist_ok=True)
                destination.write_bytes(content)
                manifest["files"].append({"case_id": repo["case_id"], "repository": repo["repository"],
                    "commit": repo["commit"], "path": destination.relative_to(output).as_posix(),
                    "source_url": url, "sha256": hashlib.sha256(content).hexdigest(), "bytes": len(content)})
        manifest["status"] = "COMPLETE"
    finally:
        _save(output / "source_manifest.json", manifest)
    return manifest


def materialize(benchmark: Path, sources: Path):
    """Build all prompts deterministically before any model request."""
    spec = read_json(Path(benchmark))
    manifest = read_json(Path(sources) / "source_manifest.json")
    if manifest["status"] != "COMPLETE":
        raise ValueError("public source acquisition is incomplete")
    source_index = {r["path"]: r for r in manifest["files"]}
    conditions = spec["conditions"]
    if conditions != ["P0", "P1", "P2"]:
        raise ValueError("pilot conditions must be exactly P0/P1/P2; no multi-hop condition is implemented")
    units = [(c["case_id"], c["claim_id"]) for c in spec["claims"]]
    if not units or len(units) != len(set(units)):
        raise ValueError("pilot claim identities must be unique and nonempty")
    prepared = []
    for claim in spec["claims"]:
        excerpts = []
        for evidence in claim["review_evidence"]:
            source = source_index[evidence["source_path"]]
            content = artifact_path(Path(sources), source["path"]).read_bytes()
            if hashlib.sha256(content).hexdigest() != source["sha256"]:
                raise ValueError("source checksum mismatch")
            if source["case_id"] != claim["case_id"]:
                raise ValueError("cross-case source evidence rejected")
            if evidence["quote"] not in content.decode("utf-8"):
                raise ValueError("review excerpt does not occur in the pinned source")
            if evidence.get("kind", "documentation") == "documentation":
                excerpts.append({"quote": evidence["quote"], "source_url": source["source_url"],
                                 "source_sha256": source["sha256"]})
        if not excerpts:
            raise ValueError("each pilot claim needs a sourced documentation excerpt")
        dep_source = source_index[f"{claim['case_id']}/go.mod"]
        dep_content = artifact_path(Path(sources), dep_source["path"]).read_bytes()
        if hashlib.sha256(dep_content).hexdigest() != dep_source["sha256"]:
            raise ValueError("dependency source checksum mismatch")
        for condition in conditions:
            context = {"claim_text": claim["claim_text"]}
            if condition in {"P1", "P2"}:
                context["public_documentation"] = excerpts
            if condition == "P2":
                # Fixed lexical budget, recorded and identical across reruns.
                context["declared_dependencies"] = {"text": dep_content.decode("utf-8")[:12000],
                    "source_url": dep_source["source_url"], "character_limit": 12000,
                    "interpretation": "declared dependencies; runtime usage is not established"}
            prompt = json.dumps(context, indent=2, ensure_ascii=False, sort_keys=True) + "\nGenerate exactly one question."
            prepared.append(({"condition": condition, "case_id": claim["case_id"], "claim_id": claim["claim_id"]}, prompt))
    return prepared


def _api(host, path, payload=None):
    body = None if payload is None else json.dumps(payload).encode("utf-8")
    request = Request(host.rstrip("/") + path, data=body,
                      headers={"Content-Type": "application/json"} if body else {})
    with urlopen(request, timeout=300) as response:
        return response.read()


def run(benchmark: Path, sources: Path, output: Path, *, model="qwen2.5:14b", host="http://127.0.0.1:11434"):
    output = Path(output)
    if output.exists():
        raise FileExistsError("pilot output exists; use a new run directory")
    prepared = materialize(benchmark, sources)
    models = json.loads(_api(host, "/api/tags"))["models"]
    selected = next((m for m in models if m.get("name") == model), None)
    if not selected or not selected.get("digest"):
        raise ValueError("explicitly requested local model/digest unavailable; no substitution")
    output.mkdir(parents=True, exist_ok=False)
    _save(output / "config/benchmark.json", read_json(Path(benchmark)))
    _save(output / "config/source_manifest.json", read_json(Path(sources) / "source_manifest.json"))
    _save(output / "config/model_config.json", {"model": model, "digest": selected["digest"],
        "temperature": 0, "max_tokens": 256, "num_ctx": 8192, "seed": 20261121,
        "system_prompt": SYSTEM_PROMPT, "python": platform.python_version(),
        "platform": platform.platform(), "research_quality_evaluation": "NOT_PERFORMED"})
    manifest, results = [], []
    for meta, prompt in prepared:
        stem = f"{meta['condition']}/{meta['case_id']}/{meta['claim_id']}"
        prompt_path = f"prompts/{stem}.txt"
        path = output / prompt_path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(prompt.encode("utf-8"))
        manifest.append({**meta, "prompt_path": prompt_path, "prompt_hash": hashlib.sha256(prompt.encode()).hexdigest(),
            "model": model, "digest": selected["digest"], "temperature": 0, "max_tokens": 256,
            "system_prompt_version": "experiment-neutral-v1"})
    _save(output / "config/prompt_manifest.json", manifest)
    for meta in manifest:
        started = time.perf_counter()
        timestamp = datetime.now(timezone.utc).isoformat()
        stem = f"{meta['condition']}/{meta['case_id']}/{meta['claim_id']}"
        raw_path, normalized_path = f"raw_outputs/{stem}.json", f"normalized_outputs/{stem}.json"
        status, question, error = "FAILED", None, None
        try:
            raw = _api(host, "/api/generate", {"model": model, "system": SYSTEM_PROMPT,
                "prompt": (output / meta["prompt_path"]).read_text(encoding="utf-8"), "stream": False,
                "options": {"temperature": 0, "num_predict": 256, "num_ctx": 8192, "seed": 20261121}})
            path = output / raw_path
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
            question = validate_question(json.loads(raw).get("response", ""))
            status = "SUCCESS"
        except (OSError, ValueError, TypeError) as exc:
            error = {"type": type(exc).__name__, "message": str(exc)}
        _save(output / normalized_path, {"question": question})
        results.append({**meta, "status": status, "question": question, "timestamp": timestamp,
            "elapsed_seconds": time.perf_counter() - started, "raw_path": raw_path,
            "normalized_path": normalized_path, "error": error})
        _save(output / "provenance/results.json", results)
        print(f"{meta['condition']}/{meta['case_id']}/{meta['claim_id']}: {status}", flush=True)
    _save(output / "manifest.json", {"schema_version": "public-pilot-v2", "planned": len(manifest),
        "successful": sum(r["status"] == "SUCCESS" for r in results), "failed": sum(r["status"] != "SUCCESS" for r in results),
        "historical_experiment_reproduction": False, "multi_hop_evaluation": False,
        "quality_evaluation": "AWAITING_INDEPENDENT_ANNOTATION"})
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    fetch = sub.add_parser("fetch")
    fetch.add_argument("--config", type=Path, required=True)
    fetch.add_argument("--output", type=Path, required=True)
    generate = sub.add_parser("run")
    generate.add_argument("--benchmark", type=Path, required=True)
    generate.add_argument("--sources", type=Path, required=True)
    generate.add_argument("--output", type=Path, required=True)
    generate.add_argument("--model", default="qwen2.5:14b")
    args = parser.parse_args()
    try:
        if args.command == "fetch":
            fetch_sources(args.config, args.output)
            return 0
        results = run(args.benchmark, args.sources, args.output, model=args.model)
        return 0 if all(r["status"] == "SUCCESS" for r in results) else 1
    except (OSError, ValueError, KeyError) as exc:
        parser.exit(2, f"Public pilot blocked: {exc}\n")


if __name__ == "__main__":
    raise SystemExit(main())
