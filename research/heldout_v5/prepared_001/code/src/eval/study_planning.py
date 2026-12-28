"""Sample-size sensitivity under explicit, unmeasured planning assumptions."""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from statistics import NormalDist


def sensitivity(*, alpha=.05, power=.8, effects=(.25, .5, .75), repository_sds=(.5, 1., 1.5)):
    if not 0 < alpha < 1 or not 0 < power < 1:
        raise ValueError("alpha and power must be between zero and one")
    z = NormalDist().inv_cdf(1-alpha/2) + NormalDist().inv_cdf(power)
    rows = []
    for effect in effects:
        for sd in repository_sds:
            if effect <= 0 or sd <= 0:
                raise ValueError("effects and standard deviations must be positive")
            rows.append({"minimum_useful_repository_mean_difference": effect, "assumed_sd_of_repository_differences": sd,
                         "approximate_independent_repositories": math.ceil((z*sd/effect)**2)})
    return {"status": "SENSITIVITY_ONLY_NOT_A_POWERED_STUDY_CLAIM", "alpha_two_sided": alpha,
            "target_power": power, "method": "normal approximation for paired repository-level differences",
            "assumptions": "Independent representative repository effects; planning SDs and effects are assumptions, not observed human data; small-sample t/randomization requirements can be larger",
            "rows": rows, "three_repository_smallest_two_sided_exact_signflip_p": 2/(2**3),
            "required_next_step": "Guide agrees minimum useful effect; estimate paired repository variance from genuine pilot ratings before fixing the main-study sample size"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    with args.output.open("x", encoding="utf-8") as f:
        f.write(json.dumps(sensitivity(), indent=2) + "\n")


if __name__ == "__main__":
    main()
