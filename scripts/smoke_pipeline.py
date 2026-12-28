"""Run the production orchestrator on isolated, explicitly synthetic inputs.

This is a software integration check, not the public pilot or a research
accuracy evaluation. The original data/processed directory is never used.
Requires the optional PDF dependencies. --live permits local Ollama calls.
"""
from __future__ import annotations

import argparse
import contextlib
import json
import logging
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def smoke(output: Path, *, live=False, model="qwen2.5:14b"):
    import pymupdf
    sys.path.insert(0, str(ROOT))
    import pipeline

    output = Path(output).resolve()
    output.mkdir(parents=True, exist_ok=False)
    repo = output / "inputs/repository"
    repo.mkdir(parents=True)
    (repo / "requirements.txt").write_text("cryptography>=42.0\npycryptodome>=3.20\n", encoding="utf-8")
    (repo / "crypto_auth.py").write_text(
        '# SYNTHETIC STATIC-ANALYSIS FIXTURE; never execute this source.\n'
        'from cryptography.hazmat.primitives import hashes\n'
        'from Crypto.Cipher import AES\n'
        'def encrypt(data):\n    return AES.new(data, AES.MODE_GCM)\n', encoding="utf-8")
    pitch = output / "inputs/synthetic_pitch.pdf"
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text((60, 70),
        "SYNTHETIC SOFTWARE SMOKE TEST - NOT A REAL STARTUP\n\n"
        "Our proprietary military-grade encryption is implemented entirely in-house.\n"
        "Our security architecture uses AES-256 encryption to protect stored data.\n"
        "Our system provides cryptographic hashing for authentication of data.", fontsize=11)
    doc.save(pitch)
    doc.close()
    original_dir, original_processed = pipeline.DATA_DIR, pipeline.PROCESSED
    original_argv = list(sys.argv)
    sys.argv = ["pipeline.py", "--pitch", str(pitch), "--repo", str(repo),
                "--patents", str(output / "inputs/no_patent_corpus"),
                "--ground-truth", str(output / "inputs/no_ground_truth.json"),
                "--provider", "ollama", "--model", model, "--max-questions", "3"]
    if not live:
        sys.argv.append("--dry-run")
    pipeline.DATA_DIR, pipeline.PROCESSED = output / "data", output / "data/processed"
    handler = logging.FileHandler(output / "pipeline.log", encoding="utf-8")
    logging.getLogger().addHandler(handler)
    try:
        with (output / "stdout.log").open("w", encoding="utf-8") as stream, contextlib.redirect_stdout(stream):
            code = pipeline.main()
        questions_path = pipeline.PROCESSED / "questions.json"
        questions_data = json.loads(questions_path.read_text(encoding="utf-8")) if questions_path.is_file() else {}
        questions = questions_data.get("questions", [])
        report = {"schema_version": "synthetic-pipeline-smoke-v2", "synthetic_inputs": True,
                  "research_accuracy_evidence": False, "mode": "live_ollama" if live else "dry_run",
                  "pipeline_exit_code": code, "questions": len(questions),
                  "ollama_questions": sum(str(q.get("provider_used", "")).startswith("ollama/") for q in questions),
                  "patent_corpus": "ABSENT_TESTS_EMPTY_INPUT_BEHAVIOR", "ground_truth": "NONE",
                  "original_processed_directory_used": False}
        (output / "smoke_report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        return report
    finally:
        pipeline.DATA_DIR, pipeline.PROCESSED = original_dir, original_processed
        sys.argv = original_argv
        logging.getLogger().removeHandler(handler)
        handler.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--model", default="qwen2.5:14b")
    args = parser.parse_args()
    report = smoke(args.output, live=args.live, model=args.model)
    print(json.dumps(report, indent=2))
    return report["pipeline_exit_code"]


if __name__ == "__main__":
    raise SystemExit(main())
