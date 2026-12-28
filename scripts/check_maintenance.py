"""Format/lint the maintained surface without rewriting frozen study code."""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TARGETS = [
    "src/claim_verification.py",
    "src/reliability_v6.py",
    "web/server.py",
    "scripts/check_maintenance.py",
    "scripts/check_documentation.py",
    "scripts/evaluate_automated.py",
    "scripts/analyze_heldout_ratings.py",
    "scripts/heldout_planning_power.py",
    "scripts/package_heldout_review.py",
    "scripts/package_research.py",
    "scripts/reacquire_heldout_sources.py",
    "scripts/reliability_v6_study.py",
    "scripts/research_handoff.py",
    "scripts/track_evidence_v6.py",
    "tests/test_reliability_v6.py",
    "tests/test_reliability_routes.py",
    "tests/test_claim_verification.py",
    "tests/test_research_handoff.py",
    "tests/test_heldout_analysis.py",
    "tests/test_heldout_review_package.py",
]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--format", action="store_true", help="Apply safe lint fixes and formatting"
    )
    args = parser.parse_args()
    lint = [sys.executable, "-m", "ruff", "check"]
    if args.format:
        lint.append("--fix")
    subprocess.run(lint + TARGETS, cwd=ROOT, check=True)
    # A single worker also works in restricted Windows process environments.
    formatting = [sys.executable, "-m", "black", "--workers", "1"]
    if not args.format:
        formatting.append("--check")
    # Black starts a process pool for multiple input files even with one worker.
    for target in TARGETS:
        subprocess.run(formatting + [target], cwd=ROOT, check=True)


if __name__ == "__main__":
    main()
