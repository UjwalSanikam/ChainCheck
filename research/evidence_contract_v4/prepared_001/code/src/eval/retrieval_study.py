"""Fixed retrieval baselines and graph-context ablations for study v3.

The retrievers consume claim text and production source spans only. Reference
files, review annotations and constructed-negative labels never enter ranking.
"""
from __future__ import annotations

import json
import math
import re
from collections import Counter

from .source_evidence import make_span


def tokens(text: str) -> list[str]:
    text = re.sub(r"([a-z])([A-Z])", r"\1 \2", text)
    return re.findall(r"[a-z0-9]+", text.lower())


class BM25:
    def __init__(self, evidence: list[dict], k1=1.2, b=.75):
        self.evidence, self.k1, self.b = evidence, k1, b
        self.counts = [Counter(tokens(e["path"] + " " + e["text"])) for e in evidence]
        self.lengths = [sum(c.values()) for c in self.counts]
        self.average = sum(self.lengths) / len(self.lengths) if self.lengths else 1
        self.df = Counter(t for c in self.counts for t in c)

    def rank(self, query: str) -> list[tuple[dict, float]]:
        scored = []
        for evidence, counts, length in zip(self.evidence, self.counts, self.lengths):
            score = 0.
            for token in set(tokens(query)):
                frequency = counts[token]
                if frequency:
                    idf = math.log(1 + (len(self.counts) - self.df[token] + .5) / (self.df[token] + .5))
                    score += idf * frequency * (self.k1+1) / (frequency + self.k1*(1-self.b+self.b*length/self.average))
            scored.append((evidence, score))
        return sorted(scored, key=lambda pair: (-pair[1], pair[0]["evidence_id"]))


class MiniLM:
    def __init__(self, evidence: list[dict], model, embeddings=None):
        import faiss
        self.evidence, self.model = evidence, model
        self.embeddings = embeddings if embeddings is not None else model.encode(
            [e["path"] + "\n" + e["text"] for e in evidence], normalize_embeddings=True, show_progress_bar=False)
        self.index = faiss.IndexFlatIP(self.embeddings.shape[1])
        self.index.add(self.embeddings.astype("float32"))

    def rank(self, query: str) -> list[tuple[dict, float]]:
        vector = self.model.encode([query], normalize_embeddings=True, show_progress_bar=False)
        distances, indices = self.index.search(vector.astype("float32"), len(self.evidence))
        return sorted(((self.evidence[i], float(d)) for i, d in zip(indices[0], distances[0]) if i >= 0),
                      key=lambda pair: (-pair[1], pair[0]["evidence_id"]))


def _context_size(evidence):
    return len(json.dumps(evidence, ensure_ascii=False, sort_keys=True))


def bounded(evidence: list[dict], *, max_items=4, max_characters=6000):
    chosen, seen = [], set()
    for item in evidence:
        key = (item["path"], item["line_start"], item["line_end"])
        if key in seen:
            continue
        if len(chosen) >= max_items:
            break
        if _context_size(chosen + [item]) > max_characters:
            continue
        seen.add(key)
        chosen.append(item)
    return chosen


def contexts(query: str, lexical, semantic, sources: dict, import_edges: list[dict], *, case_id: str,
             max_items=4, max_characters=6000, seed_candidates=2):
    bm = lexical.rank(query)
    dense = semantic.rank(query)
    flat = bounded([x for x, _ in bm], max_items=max_items, max_characters=max_characters)
    semantic_context = bounded([x for x, _ in dense], max_items=max_items, max_characters=max_characters)
    edge_by_source = {}
    for edge in import_edges:
        if edge["case_id"] == case_id:
            edge_by_source.setdefault(edge["source_file"], []).append(edge)
    trace, graph = None, flat
    for seed, _ in bm[:seed_candidates]:
        candidates = []
        for edge in edge_by_source.get(seed["path"], []):
            target_pair = next(((item, score) for item, score in bm if item["path"] == edge["target_file"]), None)
            if target_pair:
                candidates.append((target_pair[1], edge, target_pair[0]))
        if not candidates:
            continue
        _, edge, target = sorted(candidates, key=lambda x: (-x[0], x[1]["edge_id"]))[0]
        bridge = {"evidence_id": edge["edge_id"], **edge["evidence"]}
        essential = bounded([seed, bridge, target], max_items=max_items, max_characters=max_characters)
        # Do not claim a path was supplied if its import proof/target was dropped.
        keys = {(x["path"], x["line_start"], x["line_end"]) for x in essential}
        required = {(x["path"], x["line_start"], x["line_end"]) for x in (seed, bridge, target)}
        if not required.issubset(keys):
            continue
        graph = bounded(essential + [x for x, _ in bm], max_items=max_items, max_characters=max_characters)
        trace = {"case_id": case_id, "seed": seed, "target": target, "import_edge": edge}
        break
    removed = [x for x in graph if trace is None or x["path"] != trace["seed"]["path"]]
    return {"CLAIM_ONLY": [], "BM25": flat, "MINILM": semantic_context, "IMPORT_GRAPH": graph,
            "NO_GRAPH": flat, "REMOVE_BRIDGE": removed}, trace, {"BM25": bm, "MINILM": dense}


def retrieval_reference_metrics(rankings: dict, claims: list[dict]):
    """Descriptive source-file retrieval against explicitly silver references."""
    rows = []
    for claim in claims:
        expected = set(claim.get("silver_files", []))
        if not expected:
            continue  # Unsupported cases require human judgment, not a made-up target.
        for method, ranking in rankings[(claim["case_id"], claim["claim_id"])].items():
            files = list(dict.fromkeys(item["path"] for item, _ in ranking))
            first = next((i+1 for i, name in enumerate(files) if name in expected), None)
            rows.append({"case_id": claim["case_id"], "claim_id": claim["claim_id"], "method": method,
                         "first_reference_file_rank": first, "reciprocal_rank": 1/first if first else 0,
                         **{f"hit_at_{k}": bool(expected.intersection(files[:k])) for k in (1, 3, 5)}})
    return {"label_status": "ASSISTANT_PROPOSED_SILVER_NOT_INDEPENDENT_GROUND_TRUTH", "rows": rows,
            "unit": "unique source file rank, deduplicated across spans",
            "quality_inference": "NOT_SUPPORTED; file hit is not semantic grounding precision"}
