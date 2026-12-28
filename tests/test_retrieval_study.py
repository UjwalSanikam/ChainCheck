import copy

from src.eval.expanded_study import prompt_for
from src.eval.retrieval_study import BM25, contexts
from src.eval.source_evidence import chunks, python_import_edges
from tests.test_source_evidence import source


class FixedSemantic:
    """Deterministic ranking fixture, never used in research generation."""
    def __init__(self, evidence):
        self.evidence = evidence
    def rank(self, query):
        return [(e, 0.) for e in self.evidence]


def test_graph_expansion_ablation_and_counterfactual_are_controlled():
    sources = [source("pkg/client.py", "from .transport import Transport\nclass Client:\n    def request(self): pass\n"),
               source("pkg/transport.py", "class Transport:\n    def send(self): pass\n")]
    evidence = chunks(sources)
    edges, _ = python_import_edges(sources)
    selected, chain, _ = contexts("Client request", BM25(evidence), FixedSemantic(evidence), {}, edges, case_id="TEST")
    assert chain
    assert selected["BM25"] == selected["NO_GRAPH"]
    assert prompt_for("Client request", selected["BM25"]) == prompt_for("Client request", selected["NO_GRAPH"])
    assert all(e["path"] != chain["seed"]["path"] for e in selected["REMOVE_BRIDGE"])
    assert selected["CLAIM_ONLY"] == []


def test_rankings_do_not_consume_reference_labels():
    evidence = chunks([source("client.py", "request timeout\n"), source("other.py", "unrelated accounting\n")])
    query = "request timeout"
    index = BM25(evidence)
    assert index.rank(query)[0][0]["path"] == "client.py"
    claim_a = {"claim_text": query, "silver_files": ["client.py"]}
    claim_b = {"claim_text": query, "silver_files": ["other.py"], "human_rating": 5}
    assert prompt_for(claim_a["claim_text"], evidence) == prompt_for(claim_b["claim_text"], evidence)
