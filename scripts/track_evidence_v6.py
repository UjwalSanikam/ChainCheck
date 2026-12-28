"""Compare pinned evidence files across two actual commits; no checkout change."""

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.reliability_v6 import snapshot, compare


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repository", type=Path, required=True)
    parser.add_argument("--before", required=True)
    parser.add_argument("--after", required=True)
    parser.add_argument(
        "--evidence-map",
        type=Path,
        required=True,
        help="JSON object mapping claim IDs to repository-relative evidence paths",
    )
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError("new comparison directory required")
    mapping = json.loads(args.evidence_map.read_text(encoding="utf-8"))
    if not isinstance(mapping, dict) or any(
        not isinstance(paths, list) or not all(isinstance(p, str) for p in paths)
        for paths in mapping.values()
    ):
        raise ValueError("claim evidence map must contain path lists")
    paths = sorted({p for group in mapping.values() for p in group})
    before, after = snapshot(args.repository, args.before, paths), snapshot(
        args.repository, args.after, paths
    )
    before["claims"] = after["claims"] = mapping
    report = compare(before, after)
    args.output.mkdir(parents=True)
    for name, data in [("before", before), ("after", after), ("changes", report)]:
        (args.output / (name + ".json")).write_text(
            json.dumps(data, indent=2) + "\n", encoding="utf-8"
        )
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
