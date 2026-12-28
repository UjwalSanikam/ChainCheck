"""Check local Markdown links in maintained documentation without network access."""

from __future__ import annotations

import re
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]


def check(root: Path = ROOT) -> list[str]:
    errors = []
    documents = [
        root / "README.md",
        root / "CONTRIBUTING.md",
        *sorted((root / "docs").glob("*.md")),
    ]
    for document in documents:
        fenced = None
        for number, line in enumerate(document.read_text(encoding="utf-8-sig").splitlines(), 1):
            marker = line.lstrip()[:3]
            if marker in {"```", "~~~"}:
                fenced = None if fenced == marker else marker
                continue
            if fenced:
                continue
            for target in re.findall(r"\[[^\]]*\]\(([^\s)]+)\)", line):
                parts = urlsplit(target.strip("<>"))
                if parts.scheme or parts.netloc or not parts.path:
                    continue
                destination = (document.parent / unquote(parts.path)).resolve()
                if not destination.is_relative_to(root.resolve()) or not destination.exists():
                    errors.append(
                        f"{document.relative_to(root)}:{number}: missing local target {target}"
                    )
    return errors


def main():
    errors = check()
    if errors:
        print("\n".join(errors))
        return 1
    print("Maintained documentation: all local Markdown links resolve")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
