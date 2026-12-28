"""New retrospective validation identity; never edits frozen generations."""

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.reliability_v6 import gate, sha, VERSION
from src.eval.artifact_integrity import artifact_path, read_json
from src.eval.expanded_study import verify_prepared


def hard_negatives():
    cases = [
        (
            "declared_unused",
            "pyproject.toml",
            '[project]\ndependencies = ["cryptography"]\n',
            "EVIDENCE_REQUEST",
        ),
        (
            "test_only",
            "tests/test_crypto.py",
            "def encrypt(x):\n    return x[::-1]\n",
            "EVIDENCE_REQUEST",
        ),
        (
            "comment_only",
            "crypto.py",
            "# AES encryption is fully implemented here\n",
            "EVIDENCE_REQUEST",
        ),
        ("stub", "crypto.py", "def encrypt(x):\n    pass\n", "EVIDENCE_REQUEST"),
        (
            "partial_implementation",
            "crypto.py",
            "def encrypt(x):\n    return x\n",
            "EVIDENCE_REQUEST",
        ),
        (
            "misleading_symbol",
            "crypto.py",
            "def military_grade_encrypt(x):\n    return x.encode()\n",
            "EVIDENCE_REQUEST",
        ),
        (
            "positive_static_control",
            "transform.py",
            "def reverse(x):\n    return x[::-1]\n",
            "REVIEW_REQUIRED",
        ),
    ]
    rows = []
    for name, path, text, expected in cases:
        claim = (
            "The implementation provides authenticated encryption."
            if name != "positive_static_control"
            else "The implementation reverses a sequence."
        )
        packet = {
            "unverified_claim": claim,
            "evidence": [
                {
                    "id": "E1",
                    "path": path,
                    "line_start": 1,
                    "line_end": len(text.splitlines()),
                    "source_sha256": sha(text.encode()),
                    "text": text.rstrip("\n"),
                }
            ],
            "relations": [],
        }
        result = gate(
            packet,
            "What implementation boundary and reproducible test support this capability [E1]?",
            {path: {"raw": text.encode()}},
        )
        rows.append(
            {
                "case_id": name,
                "synthetic_input": {"packet": packet, "sources": {path: {"text": text}}},
                "author_proposed_desired_status": expected,
                "result": result,
                "matches_desired_status": result["status"] == expected,
            }
        )
    return {
        "identity": "synthetic-hard-negative-v6",
        "label_status": "AUTHOR_CONSTRUCTED_SOFTWARE_FIXTURES_NOT_INDEPENDENT_GROUND_TRUTH",
        "cases": rows,
        "limitations": "Partial and misleading implementations can pass static sufficiency. No semantic verification is claimed; report these misses rather than treating review-required as verified.",
    }


def run(output):
    if output.exists():
        raise FileExistsError("new v6 output required")
    historical = ROOT / "research/heldout_v5/run_001"
    verify_prepared(historical)
    protocol = read_json(historical / "config/protocol.json")
    repos = {r["case_id"]: r for r in protocol["repositories"]}
    results = read_json(historical / "provenance/results.json")
    rows = []
    for row in results:
        packet = json.loads(
            artifact_path(historical, row["prompt_path"])
            .read_text(encoding="utf-8")
            .rsplit("\nGenerate exactly one question.", 1)[0]
        )
        sources = {}
        for e in packet["evidence"]:
            path = artifact_path(ROOT / repos[row["case_id"]]["checkout"], e["path"])
            if path.is_file():
                sources[e["path"]] = {"raw": path.read_bytes()}
        raw = read_json(artifact_path(historical, row["raw_path"]))
        question = raw.get("response")
        result = gate(packet, question, sources)
        rows.append(
            {
                **{k: row[k] for k in ("case_id", "claim_id", "condition")},
                "historical_generation_status": row["status"],
                "claim": packet["unverified_claim"],
                "validation": result,
                "evidence": packet["evidence"],
                "relations": packet["relations"],
            }
        )
    output.mkdir(parents=True)
    report = {
        "identity": "retrospective-reliability-v6",
        "version": VERSION,
        "source_run": "repository-heldout-v5",
        "evaluation_scope": "Post-hoc deterministic gates on preserved raw responses; not a new held-out method-effectiveness test",
        "method_sha256": sha((ROOT / "src/reliability_v6.py").read_bytes()),
        "counts": dict(Counter(r["validation"]["status"] for r in rows)),
        "rows": rows,
        "quality_metrics": "NOT_MEASURED",
        "semantic_support": "NOT_VERIFIED",
    }
    (output / "validation_report.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8"
    )
    benchmark = hard_negatives()
    (output / "hard_negative_benchmark.json").write_text(
        json.dumps(benchmark, indent=2) + "\n", encoding="utf-8"
    )
    print(
        json.dumps(
            {
                "counts": report["counts"],
                "synthetic_cases": len(benchmark["cases"]),
                "synthetic_desired_behavior_matches": sum(
                    c["matches_desired_status"] for c in benchmark["cases"]
                ),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    run(parser.parse_args().output)
