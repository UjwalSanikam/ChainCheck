import copy
import pytest

from src.eval.evidence_contract import evidence_id, packet, variants
from src.eval.retrieval_study import BM25, contexts
from src.eval.source_evidence import chunks, python_import_edges
from tests.test_retrieval_study import FixedSemantic
from tests.test_source_evidence import source


def selection():
    sources = [source("pkg/client.py", "from .transport import Transport\nclass Client:\n    def request(self): pass\n"),
               source("pkg/transport.py", "class Transport:\n    def send(self): pass\n")]
    evidence = chunks(sources)
    edges, _ = python_import_edges(sources)
    selected, chain, _ = contexts("Client request", BM25(evidence), FixedSemantic(evidence), {}, edges, case_id="TEST")
    return {"contexts": selected, "candidate_chain": chain}


def test_matched_context_and_stable_removal_citations():
    data = variants("Client request", selection())
    flat, graph, removed = (data[c] for c in ("MATCHED_EVIDENCE", "EXPLICIT_GRAPH", "REMOVE_IMPORTING_FILE"))
    assert flat["evidence"] == graph["evidence"]
    assert flat["relations"] == removed["relations"] == []
    assert len(graph["relations"]) == 2
    assert graph["relations"][0]["claim_support"] == "NOT_ESTABLISHED"
    assert all(e["path"] != "pkg/client.py" for e in removed["evidence"])
    assert {e["id"] for e in removed["evidence"]} <= {e["id"] for e in graph["evidence"]}


def test_reject_missing_or_fabricated_import_proof():
    s = selection()
    bad = copy.deepcopy(s["candidate_chain"])
    bad["import_edge"]["evidence"]["text"] = "fabricated"
    with pytest.raises(ValueError, match="missing"):
        packet("Client request", s["contexts"]["IMPORT_GRAPH"], bad)
    bad = copy.deepcopy(s["candidate_chain"])
    bad["import_edge"]["target_file"] = "other.py"
    with pytest.raises(ValueError, match="endpoints"):
        packet("Client request", s["contexts"]["IMPORT_GRAPH"], bad)


def test_no_path_is_identical_control_and_source_change_changes_id():
    s = selection()
    s["candidate_chain"] = None
    data = variants("Client request", s)
    assert len({str(p) for p in data.values()}) == 1
    span = s["contexts"]["IMPORT_GRAPH"][0]
    assert evidence_id(span) != evidence_id({**span, "source_sha256": "different"})
