"""Analysis extension for 34 clusters, separate from frozen generation code.

The original small-pilot analyzer caps exact enumeration at 20 clusters. For
larger studies use a seeded Monte Carlo sign-flip sensitivity test with the
finite-simulation correction. No ratings are generated here.
"""

import argparse
import json
import math
import random
import sys
from pathlib import Path
from statistics import mean

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.eval import human_analysis

SMALL_COMPARISON = human_analysis.clustered_comparison


def comparison(deltas, *, seed=20261121, samples=10000, permutations=100000):
    if len(deltas) <= 20:
        return SMALL_COMPARISON(deltas, seed=seed, samples=samples)
    effects = [mean(deltas[k]) for k in sorted(deltas)]
    observed = mean(effects)
    rng = random.Random(seed)
    extreme = sum(
        abs(sum(x * rng.choice((-1, 1)) for x in effects) / len(effects)) >= abs(observed) - 1e-12
        for _ in range(permutations)
    )
    p = (extreme + 1) / (permutations + 1)
    boot_rng = random.Random(seed + 1)
    bootstrap = [mean(boot_rng.choices(effects, k=len(effects))) for _ in range(samples)]
    return {
        "estimand": "equal_weight_repository_mean_difference",
        "effect": observed,
        "repository_clusters": len(effects),
        "paired_claims": sum(len(v) for v in deltas.values()),
        "two_sided_exact_cluster_signflip_p": None,
        "two_sided_monte_carlo_cluster_signflip_p": p,
        "permutations": permutations,
        "monte_carlo_p_standard_error": math.sqrt(p * (1 - p) / (permutations + 1)),
        "permutation_correction": "(extreme+1)/(draws+1)",
        "cluster_bootstrap_percentile_95_ci": [
            human_analysis._quantile(bootstrap, 0.025),
            human_analysis._quantile(bootstrap, 0.975),
        ],
        "bootstrap_samples": samples,
        "seed": seed,
        "repository_effects": dict(zip(sorted(deltas), effects)),
        "interpretation": "EXPLORATORY; purposive repositories; sign symmetry assumed under null; Monte Carlo sensitivity is not an exact test",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mapping", type=Path, required=True)
    parser.add_argument("--ratings", type=Path, nargs="+", required=True)
    parser.add_argument("--selection", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if len(args.ratings) < 3:
        parser.error("the held-out protocol requires three independent completed rating files")
    # Explicit analysis extension; the frozen generator/retriever are unchanged.
    human_analysis.clustered_comparison = comparison
    result = human_analysis.analyze(
        args.mapping, args.ratings, reference="MATCHED_EVIDENCE", treatment="EXPLICIT_GRAPH"
    )
    selection = json.loads(args.selection.read_text(encoding="utf-8"))
    path_cases = {s["case_id"] for s in selection if s["candidate_chain"]}
    for dimension in result["dimensions"].values():
        effects = dimension["repository_effects"]
        groups = {
            "path": {k: [v] for k, v in effects.items() if k in path_cases},
            "no_path": {k: [v] for k, v in effects.items() if k not in path_cases},
        }
        dimension["path_strata_descriptive_sensitivity"] = {
            name: (
                comparison(values)
                if len(values) > 1
                else {
                    "repository_effects": {k: v[0] for k, v in values.items()},
                    "status": "INSUFFICIENT_CLUSTERS_FOR_INTERVAL_OR_TEST",
                }
            )
            for name, values in groups.items()
        }
    result["analysis_extension"] = (
        "Post-generation computational extension; no outcomes observed or supplied during implementation; primary comparison remains unchanged"
    )
    with args.output.open("x", encoding="utf-8") as f:
        f.write(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    main()
