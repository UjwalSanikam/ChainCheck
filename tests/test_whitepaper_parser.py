"""Test extraction logic without requiring external PDFs or NLP models."""
import json
from pathlib import Path

import src.extractors.whitepaper_parser as parser


def test_claim_pages_and_serialization_survive_document_parsing(monkeypatch, tmp_path):
    pages = [(1, "Our system uses military-grade encryption to protect stored data."),
             (3, "Our architecture supports distributed storage across multiple nodes.")]
    monkeypatch.setattr(parser, "_read_pdf", lambda *a, **k: (pages, {"title": "TEST_ONLY"}, "TEST_ONLY"))
    result = parser.WhitepaperParser(Path("fixture.pdf")).parse()
    assert result.technical_claims
    assert {c.page for c in result.technical_claims} == {1, 3}
    assert len({c.claim_id for c in result.technical_claims}) == len(result.technical_claims)
    output = parser.write_output(result, tmp_path)
    data = json.loads(output.read_text(encoding="utf-8"))
    assert data["statistics"]["technical_claims_extracted"] == len(data["technical_claims"])
    assert data["extraction_method"] == "TEST_ONLY"

