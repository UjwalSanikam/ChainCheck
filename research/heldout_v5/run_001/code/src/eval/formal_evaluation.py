"""Portable, read-only descriptive evaluation of frozen generations.

v2 removes fixed denominators, assumed provenance coverage and invented zero
chain counts. It does not turn legacy annotations into semantic quality labels.
New reports are written beside, never into, the immutable generation directory.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from .artifact_integrity import audit_run, read_json
from .experiment_adapter import load_items

ROOT = Path(__file__).resolve().parents[2]
UNSUPPORTED = "NOT_SUPPORTED_BY_CURRENT_GROUND_TRUTH"


def _grounding_and_chains(repository_root: Path, cases):
    grounding = {"v3": {}, "v4": {}}
    chains = {"v3": {}, "v4": {}}
    for case in cases:
        for label, folder, ground_name, chain_name in (
            ("v3", "e3_artifacts", "processed/claim_code_grounding.json", "processed/hop_chains.json"),
            ("v4", "e3_artifacts_v4", "v4_claim_code_grounding.json", "v4_hop_chains.json"),
        ):
            base = repository_root / "experiments" / folder / case
            if (base / ground_name).is_file():
                data = read_json(base / ground_name)
                edges = data.get("edges", [])
                grounding[label][case] = {"status": "OBSERVED", "edges": len(edges),
                                         "grounded_claims": len({e["claim_id"] for e in edges}),
                                         "semantic_accuracy": "NOT_EVALUATED"}
            else:
                grounding[label][case] = {"status": "ARTIFACT_UNAVAILABLE"}
            if (base / chain_name).is_file():
                data = read_json(base / chain_name)
                entries = data.get("chains", data.get("candidate_chains"))
                if not isinstance(entries, list):
                    raise ValueError(f"unrecognized chain schema: {base / chain_name}")
                chains[label][case] = {"status": "OBSERVED", "candidate_chains": len(entries),
                                      "semantic_validation": "NOT_EVALUATED"}
            else:
                chains[label][case] = {"status": "ARTIFACT_UNAVAILABLE", "candidate_chains": None}
    return grounding, chains


def evaluate(root: Path, *, setup_zip: Path | None = None, repository_root: Path = ROOT) -> dict:
    root, repository_root = Path(root).resolve(), Path(repository_root).resolve()
    setup_zip = Path(setup_zip) if setup_zip is not None else repository_root / "chaincheck_experiment_setup_v1.zip"
    items = load_items("E0", setup_zip)
    claim_texts = {(x.case_id, x.claim_id): x.claim_text for x in items}
    if len(claim_texts) != len(items):
        raise ValueError("benchmark contains duplicate case/claim identities")
    integrity = audit_run(root, expected_units=claim_texts)
    claims = []
    for row in integrity["question_validation"]:
        claims.append({"condition": row["condition"], "case_id": row["case_id"],
                       "claim_id": row["claim_id"], "claim_text": claim_texts.get((row["case_id"], row["claim_id"])),
                       "question": row["question"], "grounding_status": "NOT_EVALUATED",
                       "evidence_status": UNSUPPORTED, "faithfulness_status": UNSUPPORTED,
                       "provenance_status": "COMPLETE" if row["provenance_verified"] else "INCOMPLETE",
                       "chain_status": "NOT_EVALUATED"})
    grounding, chains = _grounding_and_chains(repository_root, sorted({x.case_id for x in items}))
    comparison = []
    for condition in integrity["condition_comparison"]:
        for metric in ("valid_question_rate", "provenance_coverage"):
            comparison.append({"metric": metric, "condition": condition["condition"],
                               "value": condition[metric], "denominator": condition["expected"]})
        for metric in ("question_faithfulness", "evidence_precision"):
            comparison.append({"metric": metric, "condition": condition["condition"], "value": "NOT_SUPPORTED"})
    return {"question_validation": integrity["question_validation"], "claim_results": claims,
            "integrity": integrity, "grounding": grounding, "condition_comparison": comparison,
            "faithfulness": {"status": UNSUPPORTED, "reason": "legacy labels do not establish benchmark evidence correctness"},
            "finding_evaluation": {"status": UNSUPPORTED}, "edge_evaluation": {"status": UNSUPPORTED},
            "chain_evaluation": {"status": "DESCRIPTIVE_ONLY", "cases": chains},
            "human_usefulness": "HUMAN_USEFULNESS_EVALUATION_PENDING",
            "statistical_analysis": "STATISTICAL_ANALYSIS_PENDING"}


def write_evaluation(root: Path, *, output_dir: Path | None = None, **kwargs):
    root = Path(root).resolve()
    out = Path(output_dir).resolve() if output_dir is not None else root.with_name(root.name + "_evaluation_v2")
    if out.is_relative_to(root):
        raise ValueError("evaluation output must be outside the immutable generation directory")
    data = evaluate(root, **kwargs)
    out.mkdir(parents=True, exist_ok=False)
    manifest = {"evaluation_version": "formal-evaluation-v2", "generation_root": str(root),
                "total_instances": len(data["claim_results"]),
                "valid_questions": sum(x["valid"] for x in data["question_validation"]),
                "generation_outputs_modified": False,
                "status": "DESCRIPTIVE_ONLY" if data["integrity"]["status"] == "PASS" else "INTEGRITY_FAILED",
                "publication_ready": False}
    for name, content in (("evaluation.json", data), ("evaluation_manifest.json", manifest)):
        (out / name).write_text(json.dumps(content, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, required=True)
    parser.add_argument("--setup-zip", type=Path)
    parser.add_argument("--repository-root", type=Path, default=ROOT)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    try:
        data = write_evaluation(args.run, output_dir=args.output, setup_zip=args.setup_zip,
                                repository_root=args.repository_root)
    except (OSError, ValueError, KeyError) as exc:
        parser.exit(2, f"Evaluation blocked: {exc}\n")
    print(json.dumps({"integrity": data["integrity"]["status"], "quality_metrics": "NOT_MEASURED"}))
    return 0 if data["integrity"]["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
