"""Validate actual expert source labels; never create or infer expert answers."""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

from .artifact_integrity import read_json
from .source_evidence import make_span, read_repository, validate_span

ROOT = Path(__file__).resolve().parents[2]
CLAIM_FIELDS = ("case_id", "claim_id", "claim_text", "repository_url", "reviewer_name", "support_status", "source_spans_json", "rationale")
CHAIN_FIELDS = ("case_id", "claim_id", "claim_text", "seed_source_url", "target_source_url", "import_proof_url", "reviewer_name", "semantic_status", "intermediate_necessary", "rationale")


def make_guide_forms(prepared: Path, output: Path):
    prepared, output = Path(prepared), Path(output)
    benchmark = read_json(prepared / "config/benchmark.json")
    protocol = read_json(prepared / "config/protocol.json")
    selections = read_json(prepared / "retrieval/context_selection.json")
    repos = {r["case_id"]: r for r in protocol["repositories"]}
    claims = {(c["case_id"], c["claim_id"]): c for c in benchmark["claims"]}
    output.mkdir(parents=True, exist_ok=False)
    with (output / "claim_source_labels.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=CLAIM_FIELDS)
        w.writeheader()
        for c in benchmark["claims"]:
            repo = repos[c["case_id"]]
            w.writerow({"case_id": c["case_id"], "claim_id": c["claim_id"], "claim_text": c["claim_text"],
                        "repository_url": f"https://github.com/{repo['repository']}/tree/{repo['commit']}"})
    with (output / "reasoning_chain_labels.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=CHAIN_FIELDS)
        w.writeheader()
        for selection in selections:
            chain = selection["candidate_chain"]
            if not chain:
                continue
            claim = claims[(selection["case_id"], selection["claim_id"])]
            def link(span):
                return f"{span['source_url']}#L{span['line_start']}-L{span['line_end']}"
            w.writerow({"case_id": selection["case_id"], "claim_id": selection["claim_id"], "claim_text": claim["claim_text"],
                        "seed_source_url": link(chain["seed"]), "target_source_url": link(chain["target"]),
                        "import_proof_url": link(chain["import_edge"]["evidence"])})
    return output


def _rows(path):
    with Path(path).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def _complete_ids(rows, expected):
    ids = [(r.get("case_id"), r.get("claim_id")) for r in rows]
    if len(ids) != len(set(ids)) or set(ids) != expected:
        raise ValueError("labels have missing, duplicate or unknown case/claim identities")
    if any(not r.get("reviewer_name", "").strip() for r in rows):
        raise ValueError("actual reviewer name is required for every label")
    if any(not r.get("rationale", "").strip() for r in rows):
        raise ValueError("every expert judgment requires a rationale")


def validate_claim_labels(path: Path, prepared: Path, *, repository_root=ROOT):
    prepared = Path(prepared)
    protocol = read_json(prepared / "config/protocol.json")
    benchmark = read_json(prepared / "config/benchmark.json")
    expected = {(c["case_id"], c["claim_id"]) for c in benchmark["claims"]}
    rows = _rows(path)
    _complete_ids(rows, expected)
    sources = []
    for repo in protocol["repositories"]:
        sources += read_repository(Path(repository_root) / repo["checkout"], case_id=repo["case_id"], repository=repo["repository"],
                                   commit=repo["commit"], prefixes=repo["prefixes"])
    lookup = {(s["case_id"], s["path"]): s for s in sources}
    labeled = []
    for row in rows:
        status = row["support_status"].strip().upper()
        if status not in {"SUPPORTED", "CONTRADICTED", "INSUFFICIENT_EVIDENCE"}:
            raise ValueError("support_status must be SUPPORTED, CONTRADICTED or INSUFFICIENT_EVIDENCE")
        references = json.loads(row.get("source_spans_json") or "[]")
        if not isinstance(references, list) or (status != "INSUFFICIENT_EVIDENCE" and not references):
            raise ValueError("supported/contradicted labels require a nonempty source span list")
        spans = []
        for ref in references:
            source = lookup.get((row["case_id"], ref.get("path")))
            if source is None:
                raise ValueError("label cites a file outside its case's pinned production corpus")
            span = make_span(source, ref["line_start"], ref["line_end"])
            if validate_span(span, lookup)["structural_status"] != "VALID":
                raise ValueError("expert reference span integrity failed")
            spans.append(span)
        labeled.append({"case_id": row["case_id"], "claim_id": row["claim_id"], "support_status": status,
                        "source_spans": spans, "reviewer_name": row["reviewer_name"], "rationale": row["rationale"]})
    return {"status": "EXPERT_LABEL_FORMAT_AND_SOURCE_INTEGRITY_VALIDATED", "labels": labeled,
            "independence": "Reviewer identity/independence must be confirmed by the research supervisor",
            "consensus": "NOT_ESTABLISHED_BY_SINGLE_REVIEWER_FILE"}


def validate_chain_labels(path: Path, prepared: Path):
    selections = read_json(Path(prepared) / "retrieval/context_selection.json")
    expected = {(s["case_id"], s["claim_id"]) for s in selections if s["candidate_chain"] is not None}
    rows = _rows(path)
    _complete_ids(rows, expected)
    for row in rows:
        if row["semantic_status"].strip().upper() not in {"VALID", "INVALID", "UNCERTAIN"}:
            raise ValueError("semantic_status must be VALID, INVALID or UNCERTAIN")
        if row["intermediate_necessary"].strip().upper() not in {"YES", "NO", "UNCERTAIN"}:
            raise ValueError("intermediate_necessary must be YES, NO or UNCERTAIN")
    return {"status": "EXPERT_CHAIN_LABEL_FORMAT_VALIDATED", "labels": rows,
            "semantic_valid": sum(r["semantic_status"].strip().upper() == "VALID" for r in rows),
            "intermediate_necessary": sum(r["intermediate_necessary"].strip().upper() == "YES" for r in rows),
            "consensus": "NOT_ESTABLISHED_BY_SINGLE_REVIEWER_FILE"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("forms", "claims", "chains"))
    parser.add_argument("--prepared", type=Path, required=True)
    parser.add_argument("--input", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.command == "forms":
            make_guide_forms(args.prepared, args.output)
        else:
            if args.input is None:
                parser.error("--input is required for validating completed labels")
            result = (validate_claim_labels if args.command == "claims" else validate_chain_labels)(args.input, args.prepared)
            with args.output.open("x", encoding="utf-8") as f:
                f.write(json.dumps(result, indent=2, ensure_ascii=False) + "\n")
    except (OSError, ValueError, KeyError) as exc:
        parser.exit(2, f"Expert labeling blocked: {exc}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
