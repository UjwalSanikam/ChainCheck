"""Build private-free reviewer packets and verify a research ZIP in isolation.

No model requests, generated ratings, source execution or external messages.
"""

from __future__ import annotations
import argparse
import hashlib
import html
import json
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.eval.artifact_integrity import artifact_path, read_json
from src.eval.heldout_study import verify_freeze
from src.eval.expanded_study import verify_prepared


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def page(title, body):
    return (
        '<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width">'
        "<meta http-equiv=\"Content-Security-Policy\" content=\"default-src 'none'; style-src 'unsafe-inline'\">"
        "<title>"
        + html.escape(title)
        + "</title><style>body{max-width:1100px;margin:40px auto;padding:0 24px;"
        "font:16px/1.6 system-ui;color:#182334}a{color:#125ba0}pre{overflow:auto;background:#f3f5f7;padding:16px;"
        "font:13px/1.6 monospace}summary{cursor:pointer;font-weight:600}details{margin:16px 0}"
        ".line{display:block;white-space:pre}.num{color:#667;display:inline-block;width:5em;user-select:none}</style>"
        "<h1>" + html.escape(title) + "</h1>" + body
    )


def build_review(output):
    study = ROOT / "research/heldout_v5"
    verify_freeze(study / "frozen_001")
    verify_prepared(study / "run_001")
    protocol = read_json(study / "prepared_001/config/protocol.json")
    benchmark = read_json(study / "prepared_001/config/benchmark.json")
    sources = read_json(study / "prepared_001/config/source_manifest.json")["files"]
    repos = {r["case_id"]: r for r in protocol["repositories"]}
    claims = {c["case_id"]: c for c in benchmark["claims"]}
    output.mkdir(parents=True, exist_ok=False)
    shared = output / "shared"
    (shared / "sources").mkdir(parents=True)
    checksums = {}
    for case, repo in repos.items():
        sections = []
        for source in [s for s in sources if s["case_id"] == case]:
            raw = artifact_path(ROOT / repo["checkout"], source["path"]).read_bytes()
            if digest(raw) != source["sha256"]:
                raise ValueError("source bytes changed: " + case + "/" + source["path"])
            fid = "F" + digest(source["path"].encode())[:12]
            lines = "".join(
                '<span class="line" id="'
                + fid
                + "-L"
                + str(i)
                + '"><span class="num">'
                + str(i)
                + "</span>"
                + html.escape(line)
                + "</span>"
                for i, line in enumerate(raw.decode("utf-8").splitlines(), 1)
            )
            sections.append(
                "<details><summary>"
                + html.escape(source["path"])
                + "</summary><p>SHA-256: "
                + source["sha256"]
                + '</p><p><a href="'
                + html.escape(source["source_url"], quote=True)
                + '">Pinned original</a></p><pre>'
                + lines
                + "</pre></details>"
            )
        body = (
            "<p><strong>Unverified hypothesis:</strong> "
            + html.escape(claims[case]["claim_text"])
            + "</p><p>Commit: "
            + repo["commit"]
            + "</p><p>This is the complete configured production-source and supporting-file scope, not independently verified claim evidence. "
            "Open a file to inspect its numbered lines. Downloaded code is displayed as escaped text and is not executed.</p>"
        )
        target = shared / "sources" / f"{case}.html"
        target.write_text(
            page(case + " source dossier", body + "".join(sections)), encoding="utf-8"
        )
        checksums[case] = {
            "source_files": sum(s["case_id"] == case for s in sources),
            "dossier_sha256": digest(target.read_bytes()),
        }
    links = "".join(
        '<li><a href="sources/'
        + case
        + '.html">'
        + case
        + "</a>: "
        + html.escape(claims[case]["claim_text"])
        + "</li>"
        for case in repos
    )
    instructions = (
        "<p>Use your assigned CSV to record your own judgments. All ratings and reviewer names are intentionally blank. "
        "Inspect the same dossier for both questions about a claim. Do not discuss ratings before submission. "
        "A static import does not prove runtime use or broad claim truth. Citation IDs can be wrong; assess their support independently.</p>"
    )
    (shared / "START_HERE.html").write_text(
        page("ChainCheck independent review", instructions + "<ol>" + links + "</ol>"),
        encoding="utf-8",
    )
    protocol_text = (ROOT / "docs/RESEARCH_PROTOCOL.md").read_text(encoding="utf-8")
    rubric = protocol_text.split("Score each dimension", 1)[1].split("The tooling rejects", 1)[0]
    (shared / "RUBRIC.md").write_text(
        "# Independent question rating rubric\n\nScore each dimension" + rubric, encoding="utf-8"
    )
    shutil.copytree(study / "licenses", shared / "LICENSES")
    (shared / "reviewer_information.csv").write_text(
        "name,technical_expertise,conflicts_of_interest,review_date,participation_terms_confirmed\n,,,,\n",
        encoding="utf-8",
    )
    question_forms = study / "human_evaluation_primary"
    for i in range(1, 4):
        with zipfile.ZipFile(
            output / f"question_reviewer_{i:02d}.zip", "x", compression=zipfile.ZIP_DEFLATED
        ) as archive:
            for path in shared.rglob("*"):
                if path.is_file():
                    archive.write(path, path.relative_to(shared).as_posix())
            archive.write(question_forms / f"annotator_{i:02d}.csv", "questions.csv")
    with zipfile.ZipFile(
        output / "source_and_path_review.zip", "x", compression=zipfile.ZIP_DEFLATED
    ) as archive:
        for path in shared.rglob("*"):
            if path.is_file():
                archive.write(path, path.relative_to(shared).as_posix())
        for path in (study / "source_chain_review").glob("*.csv"):
            archive.write(path, path.name)
    for archive_path in output.glob("*.zip"):
        with zipfile.ZipFile(archive_path) as archive:
            if archive.testzip() or any(
                "researcher_only" in n or "mapping.json" in n for n in archive.namelist()
            ):
                raise ValueError("corrupt or unblinded reviewer package")
    result = {
        "source_files_byte_verified": len(sources),
        "repositories": len(repos),
        "dossiers": checksums,
        "rating_forms": "THREE_BLANK_INDEPENDENT_FORMS",
        "human_judgments_generated": False,
        "private_mapping_in_reviewer_zips": False,
        "archives": {p.name: digest(p.read_bytes()) for p in output.glob("*.zip")},
    }
    (output / "review_packet_manifest.json").write_text(
        json.dumps(result, indent=2) + "\n", encoding="utf-8"
    )
    return {k: v for k, v in result.items() if k != "dossiers"}


def verify_archive(archive_path, extracted, report):
    if extracted.exists() or report.exists():
        raise FileExistsError("fresh extraction and report paths required")
    extracted.mkdir(parents=True)
    with zipfile.ZipFile(archive_path) as archive:
        if archive.testzip():
            raise ValueError("corrupt ZIP")
        manifest = json.loads(archive.read("PACKAGE_MANIFEST.json"))
        if set(archive.namelist()) != set(manifest["files"]) | {"PACKAGE_MANIFEST.json"}:
            raise ValueError("archive inventory differs from manifest")
        for name, checksum in manifest["files"].items():
            destination = artifact_path(extracted, name)
            raw = archive.read(name)
            if digest(raw) != checksum:
                raise ValueError("checksum mismatch: " + name)
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(raw)
    # Use the existing interpreter/dependencies, but no checkout source or raw data.
    code = 'from src.eval.heldout_study import verify_freeze; from src.eval.expanded_study import verify_prepared; from pathlib import Path; s=Path("research/heldout_v5"); verify_freeze(s/"frozen_001"); verify_prepared(s/"run_001"); print("Frozen method and run verified")'
    frozen = subprocess.run(
        [sys.executable, "-I", "-c", 'import sys;sys.path.insert(0,".");' + code],
        cwd=extracted,
        capture_output=True,
        text=True,
    )
    tests = subprocess.run(
        [
            sys.executable,
            "-I",
            "-c",
            'import sys;sys.path.insert(0,".");import pytest;raise SystemExit(pytest.main(["tests/test_heldout_study.py","tests/test_evidence_contract.py","tests/test_heldout_analysis.py","tests/test_heldout_review_package.py","tests/test_demo_replay.py","tests/test_reliability_v6.py","tests/test_reliability_routes.py","-q","-p","no:cacheprovider"]))',
        ],
        cwd=extracted,
        capture_output=True,
        text=True,
        timeout=120,
    )
    result = {
        "archive_sha256": digest(archive_path.read_bytes()),
        "verified_files": len(manifest["files"]),
        "source": "EXTRACTED_REVIEW_ZIP_WITHOUT_GIT_OR_RAW_REPOSITORIES",
        "dependency_scope": "Existing local Python environment; not a fresh dependency installation or clean Git-clone verification",
        "frozen_checks": {
            "exit_code": frozen.returncode,
            "stdout": frozen.stdout,
            "stderr": frozen.stderr,
        },
        "tests": {"exit_code": tests.returncode, "stdout": tests.stdout, "stderr": tests.stderr},
        "status": "PASS" if frozen.returncode == tests.returncode == 0 else "FAIL",
    }
    report.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("reviewers", "verify-archive"))
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--archive", type=Path)
    parser.add_argument("--extracted", type=Path)
    args = parser.parse_args()
    if args.command == "reviewers":
        result = build_review(args.output)
    else:
        if args.archive is None or args.extracted is None:
            parser.error("archive verification needs --archive and --extracted")
        result = verify_archive(args.archive, args.extracted, args.output)
    print(json.dumps(result, indent=2))
    return 0 if result.get("status", "PASS") == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
