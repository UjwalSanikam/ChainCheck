"""Reacquire the exact recorded commits, without executing downloaded code."""

import argparse
import concurrent.futures
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.eval.artifact_integrity import artifact_path, read_json
from src.eval.source_evidence import sha256

ROOT = Path(__file__).resolve().parents[1]


def reacquire(manifest_path, sources_path, output):
    acquisition = read_json(manifest_path)
    sources = read_json(sources_path)["files"]
    output = output.resolve()
    output.relative_to(ROOT)  # Checkout locations in the protocol are workspace-relative.
    rows = acquisition["repositories"]
    if acquisition["status"] != "COMPLETE":
        raise ValueError("recorded acquisition is incomplete")
    for row in rows:
        if (
            not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", row["repository"])
            or not re.fullmatch(r"[A-Z0-9_]+", row["case_id"])
            or not re.fullmatch(r"[a-f0-9]{40}", row["commit"])
        ):
            raise ValueError("invalid pinned repository identity")
    output.mkdir(parents=True, exist_ok=False)

    def fetch(row):
        checkout = output / row["case_id"]
        for command in (
            ["git", "init", str(checkout)],
            [
                "git",
                "-C",
                str(checkout),
                "remote",
                "add",
                "origin",
                "https://github.com/" + row["repository"] + ".git",
            ],
            ["git", "-C", str(checkout), "fetch", "--depth", "1", "origin", row["commit"]],
            ["git", "-C", str(checkout), "checkout", "--detach", "FETCH_HEAD"],
        ):
            subprocess.run(command, capture_output=True, text=True, timeout=300, check=True)
        head = subprocess.check_output(
            ["git", "-C", str(checkout), "rev-parse", "HEAD"], text=True
        ).strip()
        if head != row["commit"]:
            raise ValueError("commit mismatch")
        selected = [s for s in sources if s["case_id"] == row["case_id"]]
        if not selected:
            raise ValueError("recorded source scope is empty")
        for source in selected:
            if sha256(artifact_path(checkout, source["path"]).read_bytes()) != source["sha256"]:
                raise ValueError(
                    "reacquired source bytes differ: " + row["case_id"] + "/" + source["path"]
                )
        return {**row, "checkout": checkout.relative_to(ROOT).as_posix()}

    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        acquired = list(pool.map(fetch, rows))
    (output / "acquisition_manifest.json").write_text(
        json.dumps(
            {
                **acquisition,
                "repositories": acquired,
                "reacquisition": "EXACT_RECORDED_COMMITS_AND_SOURCE_SHA256_VERIFIED",
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    return {"repositories": len(acquired), "source_files_verified": len(sources)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--source-manifest", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(reacquire(args.manifest, args.source_manifest, args.output), indent=2))
