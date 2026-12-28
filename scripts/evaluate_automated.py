"""Run Git-backed claim conformance checks and summarize preserved question outcomes."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

from src.claim_verification import verify

ROOT = Path(__file__).resolve().parents[1]
CASES = ROOT / "research/automated_evaluation/cases.json"
QUESTIONS = ROOT / "research/reliability_v6/run_003/validation_report.json"
EVALUATOR = Path(__file__).resolve()
VERIFIER = ROOT / "src/claim_verification.py"


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def fixture_path(root: Path, group: dict, case: dict) -> Path:
    return root / case["id"] / group["file"]


def make_fixture(root: Path, groups: list[dict]) -> str:
    env = {key: value for key, value in os.environ.items() if not key.upper().startswith("GIT_")}
    env.update(
        GIT_CONFIG_NOSYSTEM="1",
        GIT_CONFIG_GLOBAL=os.devnull,
        GIT_AUTHOR_DATE="2020-01-01T00:00:00Z",
        GIT_COMMITTER_DATE="2020-01-01T00:00:00Z",
    )

    def git(*args: str) -> str:
        return subprocess.run(
            ["git", "-C", str(root), *args],
            check=True,
            capture_output=True,
            text=True,
            timeout=30,
            env=env,
        ).stdout.strip()

    git("init", "--object-format=sha1", "--initial-branch=fixture", "--template=")
    (root / ".gitattributes").write_bytes(b"* -text\n")
    for group in groups:
        for case in group["cases"]:
            path = fixture_path(root, group, case)
            if "text" in case:
                path.parent.mkdir(parents=True)
                path.write_bytes(case["text"].encode("utf-8"))
            elif case.get("directory"):
                path.mkdir(parents=True)
                (path / "entry").write_bytes(b"Directory control\n")
    git("add", "--all")
    git(
        "-c",
        "user.name=ChainCheck Fixture",
        "-c",
        "user.email=fixture@example.invalid",
        "-c",
        "commit.gpgsign=false",
        "commit",
        "-m",
        "Automated evaluation fixtures",
    )
    return git("rev-parse", "HEAD")


def evaluate_claims(groups: list[dict]) -> dict:
    rows = []
    with TemporaryDirectory(prefix="chaincheck-evaluation-") as directory:
        root = Path(directory)
        commit = make_fixture(root, groups)
        for group in groups:
            for case in group["cases"]:
                path = fixture_path(root, group, case)
                claim = {
                    "type": group["type"],
                    "path": path.relative_to(root).as_posix(),
                    "target": group["target"],
                    "commit": commit,
                }
                result = verify(root, claim)
                text = case.get("text")
                baseline_terms = group["target"].split("::", 1)
                expected_evidence = None
                if text is not None:
                    expected_evidence = {
                        "sha256": digest(text.encode("utf-8")),
                        **case.get("observation", {}),
                    }
                if not path.is_dir():
                    path.parent.mkdir(exist_ok=True)
                    # Remove positive evidence and insert plausible positives for other cases.
                    replacement = "" if case["status"] == "VERIFIED" else group["working_tree_text"]
                    path.write_bytes(replacement.encode("utf-8"))
                    unchanged = verify(root, claim) == result
                else:
                    unchanged = None
                rows.append(
                    {
                        "id": case["id"],
                        "type": group["type"],
                        "expected_status": case["status"],
                        "expected_evidence": expected_evidence,
                        "result": result,
                        "status_matches": result["status"] == case["status"],
                        "evidence_matches": result["evidence"] == expected_evidence,
                        "working_tree_invariant": unchanged,
                        "literal_baseline_positive": text is not None
                        and all(term in text for term in baseline_terms),
                    }
                )

    by_type = {}
    for group in groups:
        items = [row for row in rows if row["type"] == group["type"]]
        by_type[group["type"]] = {
            "expected": dict(Counter(row["expected_status"] for row in items)),
            "observed": dict(Counter(row["result"]["status"] for row in items)),
            "status_matches": sum(row["status_matches"] for row in items),
            "evidence_matches": sum(row["evidence_matches"] for row in items),
            "working_tree_invariant": sum(row["working_tree_invariant"] is True for row in items),
            "working_tree_checked": sum(row["working_tree_invariant"] is not None for row in items),
            "literal_baseline_true_positives": sum(
                row["literal_baseline_positive"] and row["expected_status"] == "VERIFIED"
                for row in items
            ),
            "literal_baseline_false_positives": sum(
                row["literal_baseline_positive"] and row["expected_status"] == "UNRESOLVED"
                for row in items
            ),
        }
    return {
        "fixture_commit": commit,
        "conforms": all(
            row["status_matches"]
            and row["evidence_matches"]
            and row["working_tree_invariant"] is not False
            for row in rows
        ),
        "by_type": by_type,
        "rows": rows,
    }


def summarize_questions(report: dict) -> dict:
    rows = report["rows"]
    conditions = ("MATCHED_EVIDENCE", "EXPLICIT_GRAPH", "REMOVE_IMPORTING_FILE")
    groups = {
        condition: [row for row in rows if row["condition"] == condition]
        for condition in conditions
    }
    repositories = [{row["case_id"] for row in group} for group in groups.values()]
    if (
        len(rows) != 102
        or any(len(group) != 34 for group in groups.values())
        or any(len(ids) != 34 or ids != repositories[0] for ids in repositories)
    ):
        raise ValueError("Question report does not contain the complete 34-repository comparison.")
    return {
        condition: {
            "outputs": len(group),
            "generation_successes": sum(
                row["historical_generation_status"] == "SUCCESS" for row in group
            ),
            "gate": dict(Counter(row["validation"]["status"] for row in group)),
            "outputs_with_recognized_citation": sum(
                bool(row["validation"]["citations"]) for row in group
            ),
            "outputs_with_recognized_and_resolved_citations": sum(
                bool(row["validation"]["citations"]) and not row["validation"]["unknown_citations"]
                for row in group
            ),
        }
        for condition, group in groups.items()
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="Write a full JSON report to a new file.")
    args = parser.parse_args()
    inputs = {path: path.read_bytes() for path in (CASES, QUESTIONS, EVALUATOR, VERIFIER)}
    claims = evaluate_claims(json.loads(inputs[CASES])["groups"])
    questions = summarize_questions(json.loads(inputs[QUESTIONS]))
    report = {
        "design": "Authored Git conformance fixtures and a descriptive aggregation of recorded v6 checks.",
        "input_sha256": {
            path.relative_to(ROOT).as_posix(): digest(raw) for path, raw in inputs.items()
        },
        "claims": claims,
        "questions": questions,
    }
    if args.output:
        with args.output.open("x", encoding="utf-8", newline="\n") as output:
            json.dump(report, output, indent=2)
            output.write("\n")
    print(
        json.dumps(
            {"conforms": claims["conforms"], "claims": claims["by_type"], "questions": questions},
            indent=2,
        )
    )
    return 0 if claims["conforms"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
