import copy
import hashlib

import pytest

from src.eval.source_evidence import chunks, make_span, python_import_edges, validate_chain, validate_span


def source(path, text, case="TEST"):
    return {"case_id": case, "path": path, "text": text, "sha256": hashlib.sha256(text.encode()).hexdigest(),
            "commit": "a"*40, "source_url": "https://example.org/TEST_ONLY"}


@pytest.fixture
def source_graph():
    sources = [source("src/pkg/__init__.py", "from .client import Client\n"),
               source("src/pkg/client.py", "from .transport import Transport\nclass Client:\n    pass\n"),
               source("src/pkg/transport.py", "class Transport:\n    pass\n")]
    edges, failures = python_import_edges(sources)
    assert not failures
    return sources, {(s["case_id"], s["path"]): s for s in sources}, {e["edge_id"]: e for e in edges}


def test_relative_imports_resolve_without_executing_sources(source_graph):
    sources, _, edges = source_graph
    assert len(edges) == 2
    assert any(e["source_file"] == "src/pkg/client.py" and e["target_file"] == "src/pkg/transport.py" for e in edges.values())


def test_chunks_are_exact_bounded_source_spans(source_graph):
    sources, lookup, _ = source_graph
    evidence = chunks(sources, lines_per_chunk=2, max_chars=80)
    assert evidence
    assert all(len(e["text"]) <= 80 and validate_span(e, lookup)["structural_status"] == "VALID" for e in evidence)


@pytest.mark.parametrize("field,value", [("text", "fabricated source"), ("source_sha256", "wrong"),
                                          ("commit", "b"*40), ("line_start", 0), ("line_end", True)])
def test_source_span_tamper_cannot_pass(source_graph, field, value):
    sources, lookup, _ = source_graph
    span = make_span(sources[0], 1, 1)
    span[field] = value
    assert validate_span(span, lookup)["structural_status"] == "INVALID"


def test_structural_chain_never_becomes_semantically_verified(source_graph):
    sources, lookup, edges = source_graph
    edge = next(e for e in edges.values() if e["source_file"] == "src/pkg/client.py")
    chain = {"case_id": "TEST", "seed": make_span(sources[1], 2, 3), "target": make_span(sources[2], 1, 2), "import_edge": edge}
    result = validate_chain(chain, lookup, edges)
    assert result["structural_status"] == "VALID"
    assert result["semantic_status"] == "HUMAN_VALIDATION_REQUIRED"
    tampered = copy.deepcopy(chain)
    tampered["target"]["case_id"] = "OTHER_CASE"
    assert validate_chain(tampered, lookup, edges)["structural_status"] == "INVALID"


def test_comments_external_imports_and_go_membership_are_not_edges():
    sources = [source("pkg/a.py", "# from .b import Thing\nimport nonexistent_external\n"),
               source("pkg/b.py", "class Thing: pass\n"), source("a.go", "package same\n"), source("b.go", "package same\n")]
    assert python_import_edges(sources)[0] == []
