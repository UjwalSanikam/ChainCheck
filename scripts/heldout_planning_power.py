"""Conditional paired-normal power, not an estimate from uncollected ratings."""

import argparse
import json
import math
from pathlib import Path

import scipy
from scipy.stats import nct, t


def planning_power(n, difference, sd, alpha=0.05):
    critical = t.ppf(1 - alpha / 2, n - 1)
    delta = difference / sd * math.sqrt(n)
    return float(nct.cdf(-critical, n - 1, delta) + nct.sf(critical, n - 1, delta))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--protocol", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    spec = json.loads(args.protocol.read_text(encoding="utf-8"))
    plan = spec["sample_size"]
    n, effect, sd, alpha = (
        plan[k]
        for k in (
            "repositories",
            "planning_mean_difference",
            "assumed_sd_paired_repository_difference",
            "alpha",
        )
    )
    result = {
        "status": "ASSUMPTION_CONDITIONAL_PLANNING_NOT_MEASURED_HUMAN_POWER",
        "repository_pairs": n,
        "planned_difference": effect,
        "assumed_paired_sd": sd,
        "two_sided_alpha": alpha,
        "conditional_paired_normal_t_power": planning_power(n, effect, sd, alpha),
        "test": "paired t under independent normally distributed repository differences; this is a planning model, not an assertion that future ordinal ratings satisfy it",
        "applicability": "Primary all-selected-repositories comparison; not separately powered for path-only or other subgroups",
        "sensitivity": [
            {"assumed_paired_sd": s, "conditional_power": planning_power(n, effect, s, alpha)}
            for s in (0.5, 1.0, 1.5)
        ],
        "limitations": [
            "No independent ratings used to estimate variance",
            "Purposive public Python projects, not a random startup sample",
            "Cross-project dependencies can correlate outcomes",
            "Observed usefulness and actual power remain unestablished",
        ],
        "scipy_version": scipy.__version__,
        "references": [
            "https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.nct.html",
            "https://www.statsmodels.org/stable/generated/statsmodels.stats.power.TTestPower.solve_power.html",
        ],
    }
    with args.output.open("x", encoding="utf-8") as f:
        f.write(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
