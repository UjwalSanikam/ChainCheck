"""Blinded scoring and paired, repository-clustered human analysis.

Only completed independent annotations are accepted. Blank forms, unknown IDs,
duplicate ratings, partial condition coverage and non-integer Likert scores
raise errors rather than silently changing the research denominator.
"""
from __future__ import annotations

import argparse
import csv
import itertools
import json
import random
from collections import defaultdict
from pathlib import Path
from statistics import mean

from .artifact_integrity import audit_run, read_json

DIMENSIONS = ("faithfulness", "technical_relevance", "evidence_grounding", "usefulness", "specificity")


def build_package(run: Path, benchmark: Path, output: Path, *, annotators=3, seed=20261121):
    """Create new forms with equal review evidence across paired conditions.

    The benchmark is an independently prepared review dossier. It must never
    be fed into generation. Its evidence is shared across conditions for the
    same claim; condition-specific prompt context would confound the ratings.
    """
    spec = read_json(Path(benchmark))
    conditions = spec["conditions"]
    items = {(x["case_id"], x["claim_id"]): x for x in spec["claims"]}
    if len(items) != len(spec["claims"]):
        raise ValueError("duplicate benchmark claim identities")
    if annotators < 2:
        raise ValueError("at least two independent annotators are required")
    report = audit_run(Path(run), expected_units=items, conditions=conditions)
    if report["status"] != "PASS":
        raise ValueError("generation integrity failed: " + "; ".join(report["errors"]))
    rows = list(report["question_validation"])
    source_manifest_path = Path(run) / "config/source_manifest.json"
    source_index = {s["path"]: s for s in read_json(source_manifest_path)["files"]} if source_manifest_path.is_file() else {}
    random.Random(seed).shuffle(rows)
    mapping, blinded = [], []
    for index, row in enumerate(rows, 1):
        claim = items[(row["case_id"], row["claim_id"])]
        evidence = claim.get("review_evidence")
        if not evidence:
            raise ValueError("each claim requires an independently prepared review_evidence dossier")
        evidence = [{**entry, **({"source_url": source_index[entry["source_path"]]["source_url"],
                                  "source_sha256": source_index[entry["source_path"]]["sha256"]}
                                 if entry.get("source_path") in source_index else {})} for entry in evidence]
        heval_id = f"HEVAL-{index:05d}"
        mapping.append({"heval_id": heval_id, **{k: row[k] for k in ("condition", "case_id", "claim_id")}})
        blinded.append({"heval_id": heval_id, "claim_text": claim["claim_text"],
                        "review_evidence": json.dumps(evidence, ensure_ascii=False, sort_keys=True),
                        "generated_question": row["question"], **{d: "" for d in DIMENSIONS}, "notes": ""})
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)
    private = output / "researcher_only"
    private.mkdir()
    (private / "mapping.json").write_text(json.dumps(mapping, indent=2) + "\n", encoding="utf-8")
    for i in range(annotators):
        ordered = list(blinded)
        random.Random(seed + i + 1).shuffle(ordered)
        with (output / f"annotator_{i+1:02d}.csv").open("w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(blinded[0]))
            writer.writeheader()
            writer.writerows(ordered)
    (output / "package_manifest.json").write_text(json.dumps({
        "schema_version": "human-evaluation-v2", "status": "AWAITING_INDEPENDENT_RATINGS",
        "items": len(blinded), "annotators": annotators, "seed": seed,
        "dimensions": DIMENSIONS, "equal_review_evidence_within_claim": True,
        "conditions": conditions, "quality_scores_generated": False}, indent=2) + "\n", encoding="utf-8")
    return output


def _quantile(values, q):
    ordered = sorted(values)
    index = (len(ordered) - 1) * q
    low = int(index)
    high = min(low + 1, len(ordered) - 1)
    return ordered[low] + (ordered[high] - ordered[low]) * (index - low)


def ordinal_reliability(unit_scores: list[list[int]]) -> dict:
    """Chance-corrected ordinal alpha, undefined rather than fabricated at zero variance."""
    import krippendorff
    import numpy as np
    if len(unit_scores) < 2:
        return {"ordinal_krippendorff_alpha": None, "status": "INSUFFICIENT_ITEMS"}
    if len({score for row in unit_scores for score in row}) < 2:
        return {"ordinal_krippendorff_alpha": None, "status": "UNDEFINED_NO_SCORE_VARIATION"}
    data = np.asarray(unit_scores, dtype=float).T
    alpha = float(krippendorff.alpha(reliability_data=data, value_domain=[1, 2, 3, 4, 5], level_of_measurement="ordinal"))
    return {"ordinal_krippendorff_alpha": alpha, "status": "COMPUTED", "items": len(unit_scores),
            "implementation": "krippendorff", "level_of_measurement": "ordinal"}


def clustered_comparison(deltas: dict[str, list[float]], *, seed=20261121, samples=10000):
    """Equal-weight repository means, exact cluster sign flips and bootstrap CI.

    This estimates the average repository effect. It is exploratory for six
    purposively sampled repositories. It does not treat 100 outputs as 100
    independent observations or estimate annotation-independent uncertainty.
    """
    effects = [mean(deltas[case]) for case in sorted(deltas)]
    n = len(effects)
    if n < 2:
        raise ValueError("at least two repository clusters are required")
    if n > 20:
        raise ValueError("exact sign-flip analysis supports at most 20 clusters")
    observed = mean(effects)
    extreme = sum(abs(mean(s * x for s, x in zip(signs, effects))) >= abs(observed) - 1e-12
                  for signs in itertools.product((-1, 1), repeat=n))
    rng = random.Random(seed)
    bootstrap = [mean(rng.choices(effects, k=n)) for _ in range(samples)]
    return {"estimand": "equal_weight_repository_mean_difference", "effect": observed,
            "repository_clusters": n, "paired_claims": sum(len(x) for x in deltas.values()),
            "two_sided_exact_cluster_signflip_p": extreme / (2 ** n),
            "cluster_bootstrap_percentile_95_ci": [_quantile(bootstrap, .025), _quantile(bootstrap, .975)],
            "bootstrap_samples": samples, "seed": seed, "repository_effects": dict(zip(sorted(deltas), effects)),
            "interpretation": "EXPLORATORY; purposive repositories; sign symmetry assumed under null"}


def analyze(mapping_path: Path, ratings_paths: list[Path], *, reference="E2", treatment="E3_v4"):
    mapping = read_json(Path(mapping_path))
    by_id = {r["heval_id"]: r for r in mapping}
    if not mapping or len(by_id) != len(mapping):
        raise ValueError("mapping must contain unique nonempty IDs")
    units = {(r["condition"], r["case_id"], r["claim_id"]) for r in mapping}
    if len(units) != len(mapping):
        raise ValueError("mapping contains duplicate condition/case/claim units")
    if len(ratings_paths) < 2 or len({Path(p).resolve() for p in ratings_paths}) != len(ratings_paths):
        raise ValueError("supply distinct completed files from at least two independent annotators")
    ratings = defaultdict(lambda: defaultdict(list))
    for path in ratings_paths:
        with Path(path).open(encoding="utf-8-sig", newline="") as f:
            rows = list(csv.DictReader(f))
        ids = [r.get("heval_id") for r in rows]
        if len(ids) != len(set(ids)) or set(ids) != set(by_id):
            raise ValueError(f"missing, duplicate or unknown annotation IDs in {path}")
        for row in rows:
            for dimension in DIMENSIONS:
                text = row.get(dimension, "").strip()
                if text not in {"1", "2", "3", "4", "5"}:
                    raise ValueError(f"{path}: {row['heval_id']} needs a 1-5 integer {dimension} rating")
                ratings[row["heval_id"]][dimension].append(int(text))
    grouped = defaultdict(dict)
    for hid, item in by_id.items():
        grouped[(item["case_id"], item["claim_id"])][item["condition"]] = hid
    if any(reference not in pair or treatment not in pair for pair in grouped.values()):
        raise ValueError("every claim must have both reference and treatment conditions")
    analysis = {}
    for dimension in DIMENSIONS:
        deltas = defaultdict(list)
        for (case, _), pair in grouped.items():
            deltas[case].append(mean(ratings[pair[treatment]][dimension]) - mean(ratings[pair[reference]][dimension]))
        agreement = [a == b for scores in ratings.values()
                     for a, b in itertools.combinations(scores[dimension], 2)]
        analysis[dimension] = {**clustered_comparison(deltas),
                               "pairwise_exact_rater_agreement": sum(agreement) / len(agreement),
                               "rater_reliability": ordinal_reliability([ratings[hid][dimension] for hid in by_id]),
                               "rater_reliability_by_condition": {
                                   condition: ordinal_reliability([ratings[hid][dimension] for hid, row in by_id.items()
                                                                   if row["condition"] == condition])
                                   for condition in sorted({r["condition"] for r in mapping})}}
    return {"status": "EXPLORATORY_COMPLETED_HUMAN_ANALYSIS", "reference": reference, "treatment": treatment,
            "annotators": len(ratings_paths), "primary_outcome": "usefulness",
            "secondary_outcomes": "descriptive only; no multiplicity-adjusted confirmatory claims",
            "dimensions": analysis, "agreement_limit": "Ordinal alpha is reported separately; small samples and repeated conditions limit interpretation",
            "publication_ready": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    make = sub.add_parser("package")
    make.add_argument("--run", type=Path, required=True)
    make.add_argument("--benchmark", type=Path, required=True)
    make.add_argument("--output", type=Path, required=True)
    score = sub.add_parser("analyze")
    score.add_argument("--mapping", type=Path, required=True)
    score.add_argument("--ratings", type=Path, nargs="+", required=True)
    score.add_argument("--reference", default="E2")
    score.add_argument("--treatment", default="E3_v4")
    score.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.command == "package":
            build_package(args.run, args.benchmark, args.output)
        else:
            data = analyze(args.mapping, args.ratings, reference=args.reference, treatment=args.treatment)
            with args.output.open("x", encoding="utf-8") as f:
                f.write(json.dumps(data, indent=2) + "\n")
    except (OSError, ValueError, KeyError) as exc:
        parser.exit(2, f"Human evaluation blocked: {exc}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
