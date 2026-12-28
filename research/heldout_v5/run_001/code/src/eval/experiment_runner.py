"""Preparation-only E0-E3 runner.

The command intentionally plans runs by default.  Generation requires an
explicit future implementation and is not performed by this preparation pass.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import zipfile
from datetime import datetime, timezone
from dataclasses import asdict
from pathlib import Path
from typing import Any

from .experiment_adapter import CONDITIONS, load_items, take_global_budget
from .experiment_generation import (
    MAX_GENERATION_TOKENS, OLLAMA_MODEL_ID, OLLAMA_MODEL_TAG,
    OLLAMA_PROVIDER, OLLAMA_TEMPERATURE, SYSTEM_PROMPT_VERSION,
    generate_one, mock_provider, persist_result,
)


def _git_commit(root: Path) -> str:
    try:
        return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root,
                                       text=True, stderr=subprocess.DEVNULL).strip()
    except (OSError, subprocess.CalledProcessError):
        return "NOT_SET"


def build_manifest(condition: str, setup_zip: Path, root: Path, budget: int = 20) -> dict[str, Any]:
    items = load_items(condition, setup_zip)
    selected = take_global_budget(items, budget)
    with zipfile.ZipFile(setup_zip) as archive:
        setup_manifest = json.loads(archive.read("eval/experiment_manifest.json"))
    return {
        "experiment_id": f"chaincheck-{condition.lower()}-preparation",
        "condition": condition,
        "case_ids": sorted({x.case_id for x in items}),
        "claim_set_id": "chaincheck_experiment_setup_v1",
        "repository_commit_shas": setup_manifest.get("repository_commit_shas", {}),
        "question_budget": budget,
        "selected_claim_count": len(selected),
        "actual_generated_question_count": 0,
        "provider": OLLAMA_PROVIDER,
        "model_identifier": OLLAMA_MODEL_ID,
        "model_tag": OLLAMA_MODEL_TAG,
        "generation_template_version": SYSTEM_PROMPT_VERSION,
        "temperature": OLLAMA_TEMPERATURE,
        "max_generation_tokens": MAX_GENERATION_TOKENS,
        "embedding_backend": "deterministic_local_hashing_384_default; sentence-transformers/all-MiniLM-L6-v2_opt_in",
        "similarity_thresholds": {
            "knowledge_fusion_similarity_threshold": 0.4,
            "path_reasoner_chain_threshold": 0.45,
        },
        "max_reasoning_hops": 3,
        "grounding_configuration": "NOT_SET",
        "evaluation_version": "NOT_SET",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "git_commit": _git_commit(root),
        "status": "PREPARATION_ONLY",
        "real_experiments_run": False,
        "raw_artifacts": [],
    }


def dry_run_condition(condition: str, setup_zip: Path, output_dir: Path,
                      root: Path, budget: int = 20) -> list[dict[str, Any]]:
    """Run all claims through the offline provider in a temporary/output dir."""
    items = take_global_budget(load_items(condition, setup_zip), budget)
    if condition == "E3":
        # load_items permits enumeration but generate_one/build_prompt blocks it.
        raise RuntimeError("E3_ARTIFACTS_NOT_AVAILABLE")
    results = []
    for item in items:
        stem = f"{condition}_{item.case_id}_{item.claim_id}"
        result = generate_one(item, mock_provider, experiment_id="MOCK_DRY_RUN",
                              prompt_path=output_dir / "prompts" / f"{stem}.txt",
                              raw_output_path=output_dir / "raw_outputs" / f"{stem}.txt")
        persist_result(result, output_dir / "parsed_outputs" / f"{stem}.json")
        results.append(asdict(result))
    return results


def main() -> int:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)
    for command in ("prepare", "validate", "dry-run", "execute"):
        p = sub.add_parser(command)
        p.add_argument("--condition", choices=CONDITIONS, required=True)
        p.add_argument("--setup-zip", type=Path, default=Path("chaincheck_experiment_setup_v1.zip"))
        p.add_argument("--budget", type=int, default=20)
        p.add_argument("--output", type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[2]
    if args.command == "execute":
        parser.error("real experiments are disabled in this task")
    if args.command == "prepare":
        manifest = build_manifest(args.condition, args.setup_zip, root, args.budget)
        text = json.dumps(manifest, indent=2) + "\n"
        if args.output:
            args.output.write_text(text, encoding="utf-8")
        else:
            print(text, end="")
    elif args.command == "validate":
        items = load_items(args.condition, args.setup_zip)
        if len(items) != 20:
            parser.error(f"expected 20 claims, found {len(items)}")
        print(f"{args.condition}: valid 20-claim preparation input")
    else:
        if not args.output:
            parser.error("dry-run requires --output for mock artifacts")
        results = dry_run_condition(args.condition, args.setup_zip, args.output, root, args.budget)
        print(f"{args.condition}: MOCK dry-run generated {len(results)} units")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
