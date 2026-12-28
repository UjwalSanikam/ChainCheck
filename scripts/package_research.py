"""Package reviewable project sources and compact pilot artifacts locally.

Never includes secrets, raw third-party repositories/documents, virtual
environments, .git, missing historical archives or synthetic research results.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FOLDERS = (
    "src",
    "eval",
    "tests",
    "demo",
    "web",
    "docs",
    "config",
    "paper",
    "research",
    "scripts",
    ".github",
)
FILES = (
    "README.md",
    "requirements.txt",
    "requirements-research.txt",
    "requirements-study.txt",
    "requirements-dev.txt",
    "pyproject.toml",
    "pytest.ini",
    ".gitattributes",
    ".gitignore",
    "pipeline.py",
    "dashboard.py",
)


def package(output: Path, root: Path = ROOT, *, manuscript_pdf: Path | None = None):
    root, output = Path(root).resolve(), Path(output).resolve()
    if output.exists() or output.with_suffix(".sha256").exists():
        raise FileExistsError("archive/checksum exists; choose a new package path")
    files = [root / name for name in FILES if (root / name).is_file()]
    files.extend(p for p in root.glob("*.md") if p not in files)
    for folder in FOLDERS:
        files.extend(
            p
            for p in (root / folder).rglob("*")
            if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc"
        )
    # Include only a PDF explicitly selected for this source revision. An older
    # output/pdf/main.pdf may not correspond to the current manuscript.
    if manuscript_pdf is not None:
        pdf = Path(manuscript_pdf).resolve()
        if not pdf.is_file() or pdf.suffix.lower() != ".pdf":
            raise ValueError("selected manuscript must be an existing PDF")
        files.append(pdf)
    for path in files:
        if path.is_symlink() or not path.resolve().is_relative_to(root):
            raise ValueError(f"archive input escapes project or is a symlink: {path.name}")
        if (
            path.name.lower().startswith(".env")
            or path.suffix.lower() in {".pem", ".key", ".p12", ".pfx"}
            or path.name.lower() in {"id_rsa", "id_ed25519"}
        ):
            raise ValueError(f"credential-like file must be reviewed before packaging: {path.name}")
    payload = {p.relative_to(root).as_posix(): p.read_bytes() for p in sorted(files)}
    manifest = {
        "schema_version": "research-review-package-v2",
        "submission_ready": False,
        "audience": "OWNER_AND_SUPERVISOR_REVIEW_ONLY",
        "blinded_review_warning": "Contains private condition mappings; use separate reviewer packets for blinded review",
        "historical_experiment_reproduced": False,
        "raw_public_sources": "See docs/HELDOUT_EVALUATION.md for exact-commit source reacquisition and docs/RESEARCH_WORKFLOW.md for pilot inputs",
        "files": {name: hashlib.sha256(data).hexdigest() for name, data in payload.items()},
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output, "x", compression=zipfile.ZIP_DEFLATED) as z:
        for name, data in payload.items():
            z.writestr(name, data)
        z.writestr("PACKAGE_MANIFEST.json", json.dumps(manifest, indent=2) + "\n")
    # Reopen and verify each packaged byte stream, not just the outer ZIP.
    with zipfile.ZipFile(output) as z:
        assert z.testzip() is None
        for name, digest in manifest["files"].items():
            if hashlib.sha256(z.read(name)).hexdigest() != digest:
                raise ValueError(f"packaged file checksum mismatch: {name}")
    digest = hashlib.sha256(output.read_bytes()).hexdigest()
    output.with_suffix(".sha256").write_text(f"{digest}  {output.name}\n", encoding="utf-8")
    return {
        "archive": str(output),
        "files": len(payload),
        "sha256": digest,
        "submission_ready": False,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--manuscript-pdf", type=Path)
    args = parser.parse_args()
    print(json.dumps(package(args.output, manuscript_pdf=args.manuscript_pdf), indent=2))


if __name__ == "__main__":
    main()
