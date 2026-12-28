"""Blinded primary-comparison forms; secondary failures remain in full results.

The primary comparison was fixed before acquisition. This does not select claims
by success or remove failed primary questions: any failed primary item blocks
the package. The full three-condition audit is retained alongside this package.
"""

import argparse
import csv
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.eval.artifact_integrity import audit_run, read_json
from src.eval.human_analysis import DIMENSIONS

PRIMARY = ("MATCHED_EVIDENCE", "EXPLICIT_GRAPH")


def package(run, output):
    spec = read_json(run / "config/benchmark.json")
    claims = {(c["case_id"], c["claim_id"]): c for c in spec["claims"]}
    audit = audit_run(run, claims, spec["conditions"])
    primary = [r for r in audit["question_validation"] if r["condition"] in PRIMARY]
    expected = {(case, claim, condition) for case, claim in claims for condition in PRIMARY}
    observed = [(r["case_id"], r["claim_id"], r["condition"]) for r in primary]
    if len(observed) != len(set(observed)) or set(observed) != expected:
        raise ValueError("primary coverage incomplete or duplicated; no exclusions allowed")
    if any(not r["provenance_verified"] for r in primary):
        raise ValueError("primary artifact failure; no complete-case substitution allowed")
    output.mkdir(parents=True, exist_ok=False)
    private = output / "researcher_only"
    private.mkdir()
    random.Random(20261122).shuffle(primary)
    mapping, forms = [], []
    for i, row in enumerate(primary, 1):
        claim = claims[(row["case_id"], row["claim_id"])]
        hid = f"HEVAL-{i:05d}"
        mapping.append(
            {"heval_id": hid, **{k: row[k] for k in ("case_id", "claim_id", "condition")}}
        )
        forms.append(
            {
                "heval_id": hid,
                "claim_text": claim["claim_text"],
                "review_evidence": json.dumps(
                    claim["review_evidence"], ensure_ascii=False, sort_keys=True
                ),
                "generated_question": row["question"],
                **{d: "" for d in DIMENSIONS},
                "notes": "",
            }
        )
    (private / "mapping.json").write_text(json.dumps(mapping, indent=2) + "\n", encoding="utf-8")
    for i in range(3):
        ordered = list(forms)
        random.Random(20261123 + i).shuffle(ordered)
        with (output / f"annotator_{i+1:02d}.csv").open("w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(forms[0]))
            writer.writeheader()
            writer.writerows(ordered)
    manifest = {
        "status": "AWAITING_REAL_INDEPENDENT_RATINGS",
        "items": len(forms),
        "repositories": len(claims),
        "conditions": PRIMARY,
        "annotators": 3,
        "comparison_scope": "Predeclared primary comparison; every selected repository included",
        "full_three_condition_artifact_status": audit["status"],
        "secondary_failures_hidden": False,
        "full_audit_errors": audit["errors"],
        "quality_scores_generated": False,
    }
    (output / "package_manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
    )
    return manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(package(args.run, args.output), indent=2))
