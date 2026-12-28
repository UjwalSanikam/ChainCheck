"""Read-only evidence inventory. An integrity pass is not publication approval."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from .artifact_integrity import audit_run, read_json

ROOT = Path(__file__).resolve().parents[2]


def study_inventory(root: Path, relative: str):
    directory = root / relative
    result = {"path": relative, "available": directory.is_dir(), "quality_validated": False}
    try:
        spec = read_json(directory / "config/benchmark.json")
        rows = read_json(directory / "provenance/results.json")
        audit = audit_run(directory, [(c["case_id"], c["claim_id"]) for c in spec["claims"]], spec["conditions"])
        result.update(planned=len(spec["claims"])*len(spec["conditions"]), recorded=len(rows),
                      successful=sum(r.get("status") == "SUCCESS" for r in rows), integrity=audit["status"],
                      errors=audit["errors"])
    except (OSError, ValueError, KeyError, TypeError) as exc:
        result.update(integrity="UNAVAILABLE_OR_INVALID", errors=[str(exc)])
    return result


def assess(root: Path = ROOT):
    root = Path(root).resolve()
    frozen = read_json(root / "config/frozen_artifacts.json")["claim_to_code_grounding_v3"]
    actual = hashlib.sha256((root / frozen["path"]).read_bytes()).hexdigest()
    historical = ["chaincheck_experiment_setup_v1.zip", "experiments/e3_artifacts/e3_manifest.json",
                  "experiments/e3_artifacts_v4/v4_manifest.json", "experiments/controlled_experiment_v1/provenance/results.json"]
    present = {p: (root / p).is_file() for p in historical}
    pilot_root = root / "research/public_pilot_v2"
    try:
        benchmark = read_json(pilot_root / "benchmark.json")
        pilot = audit_run(pilot_root / "run_001", expected_units=[(c["case_id"], c["claim_id"]) for c in benchmark["claims"]],
                          conditions=benchmark["conditions"])
    except (OSError, ValueError, KeyError) as exc:
        pilot = {"status": "UNAVAILABLE_OR_INVALID", "errors": [str(exc)]}
    blockers = [
        "Independent completed human ratings and chance-corrected reliability results are not yet verified (analysis tooling exists).",
        "Claim-to-code truth labels and semantic multi-hop chain validation are not yet verified.",
        "Confirmatory held-out evaluation remains outstanding; exploratory retrieval and graph studies do not establish generalization.",
        "Manuscript, author agreement, asset permissions and supervisor/venue review remain outstanding.",
    ]
    historical_limitations = [] if all(present.values()) else [
        "Historical experiment cannot be reproduced: external archives/artifacts are missing. "
        "A new study may be submitted separately if historical results are excluded from effectiveness claims."]
    if actual != frozen["sha256"]:
        blockers.insert(0, "Frozen v3 implementation checksum does not match the handover.")
    if pilot["status"] != "PASS":
        blockers.append("The new public feasibility pilot has not passed artifact integrity checks.")
    return {"schema_version": "submission-readiness-v2", "submission_ready": False,
            "status": "RESEARCH_VALIDATION_REQUIRED", "frozen_v3_sha256_matches": actual == frozen["sha256"],
            "historical_artifact_presence": present, "public_pilot": pilot,
            "historical_limitations": historical_limitations,
            "exploratory_studies": [study_inventory(root, p) for p in (
                "research/study_v3/run_001", "research/evidence_contract_v4/run_001")],
            "blockers": blockers,
            "scope": "Automated inventory only; missing scientific and author reviews cannot be auto-approved."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--check-pilot", action="store_true", help="Check file integrity only, not publication readiness")
    args = parser.parse_args()
    data = assess(args.root)
    if args.output:
        with args.output.open("x", encoding="utf-8") as f:
            f.write(json.dumps(data, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps({"submission_ready": data["submission_ready"], "pilot_integrity": data["public_pilot"]["status"],
                      "frozen_v3_sha256_matches": data["frozen_v3_sha256_matches"], "blockers": data["blockers"]}, indent=2))
    if args.check_pilot:
        return 0 if data["public_pilot"]["status"] == "PASS" and data["frozen_v3_sha256_matches"] else 1
    return 0 if data["submission_ready"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
