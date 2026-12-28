"""
claim_to_code_grounding.py — Claim → Code Grounding Layer
===========================================================

This module addresses one specific, previously-missing evidence layer in the
ChainCheck pipeline: linking a pitch-deck / whitepaper CLAIM to a concrete
REPOSITORY MODULE with *graded, auditable* evidence, before the existing
`IMPORTS` / `LICENCED_UNDER` static-analysis edges take over for the rest of
the chain.

It does NOT replace or duplicate the lexical/heuristic bridge that already
lives in `graph/knowledge_fusion.py` (`_lexical_claim_module_bridge`,
`_heuristic_claim_dependency_bridge`). Those still run as part of Stage 5.
This module is a separate, additive pass that:

  1. Re-implements the anchor/module matching with explicit token-boundary
     safety and a stronger evidence hierarchy (import/API evidence is new —
     it did not exist anywhere in the pipeline before).
  2. Never upgrades anything to VERIFIED. Claim text is natural-language
     marketing prose; nothing in this module treats a claim↔code pairing as
     an established fact, no matter how strong the anchor/import evidence
     is. That stays true to the project's existing epistemics (see
     MULTIHOP_REPORT.md, CLAIM_IMPLEMENTATION_MAPPING.md).
  3. Records a DECLARED_BUT_NOT_OBSERVED_IN_STATIC_IMPORTS finding for any
     declared dependency that static import analysis never actually
     touches, without calling it "unused" (dynamic imports, plugins,
     generated code, etc. may exist and this pipeline cannot see them).

Grounding hierarchy. Levels 1/2, 3, and the symbol-match route are
independent, alternative evidence-discovery routes — none requires another
to have matched first. Only Level 4 (semantic) and Level 5 (lexical) are
true fallbacks, tried only when none of the anchor-based routes found
anything at all:

  Level 1/2  explicit_technical_anchor   — token-boundary technical term
                                            detected in the claim, resolved
                                            to a repository module whose
                                            path/name contains that same
                                            anchor token
  Level 3a   api_call_evidence           — the STRONGEST repository-wide,
                                            independent route: every
                                            eligible production module is
                                            scanned for a real, qualified
                                            callable-API usage tied to the
                                            anchor (e.g. `hashlib.sha256(`,
                                            `hmac.new(`) — this shows the
                                            specific primitive is actually
                                            invoked, not merely importable.
                                            Only defined for anchors with a
                                            known, low-false-positive call
                                            signature (ANCHOR_API_CALL_PATTERNS);
                                            other anchors simply have no
                                            hits here and fall through to
                                            Level 3b below.
  Level 3b   import_api_evidence         — INDEPENDENT of Level 1/2's path
                                            matching, and weaker than
                                            api_call_evidence: every eligible
                                            production module in the
                                            repository is scanned for a
                                            real `import X` / `from X
                                            import ...` line tied to the
                                            anchor's known package family,
                                            regardless of whether that
                                            module's own path/name mentions
                                            the anchor at all (e.g. a claim
                                            about ECDSA can be grounded to
                                            `src/security/signing.py` via
                                            `from ecdsa import SigningKey`
                                            even though "ecdsa" never
                                            appears in that module's path).
                                            A bare import line only proves
                                            the module has access to the
                                            package, not that it calls the
                                            claimed primitive — hence lower
                                            confidence than api_call_evidence.
  Level 3c   symbol_match                — a distinct, weaker route: a
                                            class/function *name* (not an
                                            import or a call) containing the
                                            anchor token, found via the same
                                            repository-wide scan. This is
                                            never called "import/API
                                            evidence" — it is a separate
                                            grounding_method
                                            (IMPLEMENTED_BY_SYMBOL).
  Level 4    semantic_similarity         — embedding cosine similarity
                                            (backend explicitly recorded;
                                            hashing fallback is never
                                            claimed to be equivalent to a
                                            real model). Only tried if
                                            Levels 1/2/3a/3b/3c found nothing.
  Level 5    weak_lexical_overlap        — keyword overlap only; always
                                            HEURISTIC, never promoted. Only
                                            tried if nothing else matched.

Across the anchor-based routes, evidence strength (and therefore which
edges win when several routes match the same module, or when more
candidates exist than `top_k`) is ranked deterministically:

    api_call_evidence    (confidence 0.90)
  > import_api_evidence  (confidence 0.85)
  > explicit_technical_anchor path match (confidence 0.75)
  > symbol_match (confidence 0.65)

Ties within a route are broken by sorting candidate module ids
lexicographically, so re-running this module against the same repository
always produces the same edges in the same order.

Usage:
    python src/grounding/claim_to_code_grounding.py
    python src/grounding/claim_to_code_grounding.py --whitepaper data/processed/vaultchain_pitch_parsed.json
"""

from __future__ import annotations

import argparse
import json
import logging
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from shared.schema import EDGE_TYPES  # noqa: E402

try:
    # Reuse the project's existing deterministic fallback encoder instead of
    # inventing a second one. Per project convention, this is NEVER claimed
    # to be equivalent to a real sentence-transformer model.
    from graph.knowledge_fusion import _HashingTextEncoder  # noqa: E402
except Exception:  # pragma: no cover - defensive import guard
    _HashingTextEncoder = None

try:
    from sentence_transformers import SentenceTransformer  # noqa: E402
except ImportError:
    SentenceTransformer = None

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

_MODEL_NAME = "all-MiniLM-L6-v2"

# ── Validation status / relationship vocabulary ─────────────────────────────

VERIFIED  = "VERIFIED"
INFERRED  = "INFERRED"
HEURISTIC = "HEURISTIC"

# Edge type names. Registered centrally in shared/schema.py so no consumer
# has to guess a string literal.
EDGE_IMPLEMENTED_BY_ANCHOR   = EDGE_TYPES["IMPLEMENTED_BY_ANCHOR"]
EDGE_IMPLEMENTED_BY_API_CALL = EDGE_TYPES["IMPLEMENTED_BY_API_CALL"]
EDGE_IMPLEMENTED_BY_IMPORT   = EDGE_TYPES["IMPLEMENTED_BY_IMPORT_EVIDENCE"]
EDGE_IMPLEMENTED_BY_SYMBOL   = EDGE_TYPES["IMPLEMENTED_BY_SYMBOL"]
EDGE_IMPLEMENTED_BY_SEMANTIC = EDGE_TYPES["IMPLEMENTED_BY_SEMANTIC"]
EDGE_IMPLEMENTED_BY_HEURISTIC_LEXICAL = EDGE_TYPES["IMPLEMENTED_BY_HEURISTIC"]

# Deterministic confidence-by-route ranking. Used to pick winners when more
# than one route matches the same module, and to sort/cap candidates before
# applying top_k. A real callable-API usage (e.g. `hashlib.sha256(...)`,
# `hmac.new(...)`) is stronger evidence than a bare `import` line — the
# import line only proves the module *has access to* the package, not that
# it actually calls into the specific primitive the claim describes.
_ROUTE_PRIORITY = {
    "api_call_evidence": (0, 0.90),
    "import_api_evidence": (1, 0.85),
    "explicit_technical_anchor": (2, 0.75),
    "symbol_match": (3, 0.65),
}

# Known callable APIs for anchors where a specific, low-false-positive call
# pattern exists. Deliberately conservative and small: only qualified,
# unambiguous call sites (e.g. `hashlib.sha256(`, `hmac.new(`) are matched —
# a bare `sha256(` after `from hashlib import sha256` is NOT matched here,
# to avoid guessing at unqualified names that could belong to anything.
# Missing a valid call site here just means we fall back to the weaker
# import-line route; it never fabricates evidence.
ANCHOR_API_CALL_PATTERNS: dict[str, list[re.Pattern]] = {
    "SHA256":  [re.compile(r"\bhashlib\.sha256\s*\(")],
    "SHA512":  [re.compile(r"\bhashlib\.sha512\s*\(")],
    "PBKDF2":  [re.compile(r"\bhashlib\.pbkdf2_hmac\s*\(")],
    "HMAC":    [re.compile(r"\bhmac\.new\s*\(")],
    "ECDSA":   [re.compile(r"\bSigningKey\.generate\s*\("), re.compile(r"\becdsa\.SigningKey\s*\(")],
    "RSA":     [re.compile(r"\bRSA\.(?:generate|import_key)\s*\(")],
    "AES":     [re.compile(r"\bAES\.new\s*\("), re.compile(r"\bCipher\s*\(")],
    "FAISS":   [re.compile(r"\bfaiss\.IndexFlat\w*\s*\("), re.compile(r"\bfaiss\.index_factory\s*\(")],
    "REDIS":   [re.compile(r"\bredis\.Redis\s*\(")],
    "KAFKA":   [re.compile(r"\bKafkaProducer\s*\("), re.compile(r"\bKafkaConsumer\s*\(")],
}

# ── Level 1: explicit technical anchors ─────────────────────────────────────
# Word/token-boundary regexes. `\b` around each term prevents the classic
# substring bug (e.g. "rag" must never match inside "ranking" or "storage";
# "ecdsa" must never match inside a longer identifier like "notecdsafoo").

TECHNICAL_ANCHORS: dict[str, str] = {
    "ECDSA":        r"\bECDSA\b",
    "AES":          r"\bAES(?:-?256|-?128|-?192)?\b",
    "RSA":          r"\bRSA(?:-?\d{3,4})?\b",
    "JWT":          r"\bJWT\b",
    "OAUTH":        r"\bOAuth(?:2|2\.0)?\b",
    "HMAC":         r"\bHMAC(?:-SHA\d+)?\b",
    "PBKDF2":       r"\bPBKDF2\b",
    "FAISS":        r"\bFAISS\b",
    "RAG":          r"\bRAG\b",
    "POSTGRESQL":   r"\bPostgre(?:SQL)?\b",
    "REDIS":        r"\bRedis\b",
    "KAFKA":        r"\bKafka\b",
    "KUBERNETES":   r"\bKubernetes\b|\bK8s\b",
    "SHA256":       r"\bSHA[- ]?256\b",
    "SHA512":       r"\bSHA[- ]?512\b",
    "TOTP":         r"\bTOTP\b",
    "MFA":          r"\bMFA\b",
    "ELLIPTIC_CURVE": r"\belliptic curve\b",
}
_ANCHOR_REGEX = {k: re.compile(v, re.IGNORECASE) for k, v in TECHNICAL_ANCHORS.items()}

# Level 3 evidence: which real package families would plausibly implement a
# given anchor, used only to look for a literal import/API statement. This
# is deliberately conservative (missing a valid mapping just means we fall
# back to a weaker level — it never fabricates evidence).
ANCHOR_PACKAGE_HINTS: dict[str, set[str]] = {
    "ECDSA":          {"ecdsa", "cryptography", "coincurve"},
    "AES":            {"cryptography", "pycryptodome", "crypto", "aes"},
    "RSA":            {"cryptography", "pycryptodome", "crypto", "rsa"},
    "JWT":            {"jwt", "pyjwt", "authlib"},
    "OAUTH":          {"oauthlib", "authlib", "requests_oauthlib"},
    "HMAC":           {"hmac", "hashlib", "cryptography"},
    "PBKDF2":         {"cryptography", "passlib", "hashlib"},
    "FAISS":          {"faiss"},
    "RAG":            {"faiss", "langchain", "sentence_transformers"},
    "POSTGRESQL":     {"psycopg2", "asyncpg", "sqlalchemy"},
    "REDIS":          {"redis"},
    "KAFKA":          {"kafka", "confluent_kafka"},
    "KUBERNETES":     {"kubernetes"},
    "SHA256":         {"hashlib", "cryptography", "pycryptodome"},
    "SHA512":         {"hashlib", "cryptography", "pycryptodome"},
    "TOTP":           {"pyotp"},
    "MFA":            {"pyotp"},
    "ELLIPTIC_CURVE": {"ecdsa", "cryptography"},
}

_NONPRODUCTION_PARTS = {"test", "tests", "testing", "example", "examples", "fixture", "fixtures"}


def _normalize_token(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", str(text or "").lower())


def _is_nonproduction_module(node_id: str) -> bool:
    text = str(node_id or "").lower().replace("\\", "/")
    parts = set(re.split(r"[./:_-]+", text))
    return bool(parts & _NONPRODUCTION_PARTS)


@dataclass
class GroundingEdge:
    claim_id: str
    module_id: str
    edge_type: str
    relationship: str            # "inferred" | "heuristic"
    confidence: float
    provenance: dict
    evidence_source: str
    grounding_method: str
    validation_status: str       # INFERRED | HEURISTIC (never VERIFIED here)


# ── Data loading ─────────────────────────────────────────────────────────────

def load_claims(whitepaper_path: Path) -> list[dict]:
    """Load {claim_id, text} pairs from a parsed whitepaper JSON."""
    if not whitepaper_path.exists():
        logger.warning("Whitepaper file not found: %s", whitepaper_path)
        return []
    data = json.loads(whitepaper_path.read_text(encoding="utf-8"))
    claims_raw = data.get("technical_claims", data.get("claims", []))
    claims = []
    for i, c in enumerate(claims_raw, start=1):
        cid = c.get("claim_id") or c.get("id") or f"claim_{i:04d}"
        text = (
            c.get("sentence") or c.get("text") or c.get("claim_text")
            or c.get("full_text") or c.get("content") or c.get("statement") or ""
        )
        claims.append({"claim_id": cid, "text": text})
    return claims


def load_repository_index(codebase_knowledge_path: Path) -> dict:
    """Load module nodes, import edges, and declared dependencies."""
    if not codebase_knowledge_path.exists():
        logger.warning("codebase_knowledge.json not found: %s", codebase_knowledge_path)
        return {"modules": [], "import_edges": [], "declared_dependencies": []}

    data = json.loads(codebase_knowledge_path.read_text(encoding="utf-8"))
    ig = data.get("import_graph_structure", {})
    dm = data.get("dependency_map", {})
    modules = [
        n for n in ig.get("nodes", [])
        if n.get("type") == "internal" and not _is_nonproduction_module(n.get("id", ""))
    ]
    return {
        "modules": modules,
        "import_edges": ig.get("edges", []),
        "declared_dependencies": [d.get("name") for d in dm.get("all_dependencies", [])],
    }


# ── Level 1 ──────────────────────────────────────────────────────────────────

def detect_anchors(text: str) -> set[str]:
    """Return the set of canonical anchor names explicitly present in text."""
    found = set()
    for anchor, regex in _ANCHOR_REGEX.items():
        if regex.search(text or ""):
            found.add(anchor)
    return found


# ── Level 2 ──────────────────────────────────────────────────────────────────

def symbol_module_matches(anchor: str, modules: list[dict]) -> list[dict]:
    """
    Find repository modules whose id/filepath contains the anchor as a
    genuine token (split on path/identifier separators), not as a raw
    substring. This is what stops "rag" from matching "storage" or "ranking"
    and stops "aes" from matching "phrases" or "images".
    """
    anchor_norm = _normalize_token(anchor)
    if len(anchor_norm) < 2:
        return []
    matches = []
    for m in modules:
        if not m.get("filepath"):
            # No real file path to cite as provenance (a data quirk upstream,
            # e.g. a bare package node with no recorded file) — skip rather
            # than emit an edge we cannot audit back to a specific file.
            continue
        mid = str(m.get("id", ""))
        filepath = str(m.get("filepath", ""))
        tokens = set(
            _normalize_token(t)
            for t in re.split(r"[./\\_\-\s]+", f"{mid} {filepath}")
            if t
        )
        if anchor_norm in tokens:
            matches.append(m)
    return matches


# ── Level 3 ──────────────────────────────────────────────────────────────────

_IMPORT_LINE_RE = re.compile(r"^\s*(?:import\s+([\w\.]+)|from\s+([\w\.]+)\s+import\b)")
_DEF_LINE_RE = re.compile(r"^\s*(?:class|def)\s+(\w+)")


def _resolve_module_path(module: dict, repo_root: Path) -> Optional[Path]:
    filepath = module.get("filepath")
    if not filepath:
        return None
    path = repo_root / filepath
    if path.exists():
        return path
    path = Path(filepath)
    return path if path.exists() else None


def _read_lines(path: Path) -> Optional[list[str]]:
    try:
        return path.read_text(encoding="utf-8", errors="ignore").splitlines()
    except OSError:
        return None


def _find_import_line_evidence(path: Path, hints: set[str]) -> Optional[dict]:
    """Literal `import X` / `from X import ...` evidence only — never a
    class/def name. This is the one thing this module is willing to call
    'import/API evidence'."""
    lines = _read_lines(path)
    if lines is None:
        return None
    for lineno, line in enumerate(lines, start=1):
        m = _IMPORT_LINE_RE.match(line)
        if not m:
            continue
        target = (m.group(1) or m.group(2) or "").split(".")[0].lower()
        if target in hints:
            return {"line": lineno, "snippet": line.strip()[:200], "matched_import": target}
    return None


def _find_symbol_definition_evidence(path: Path, anchor_norm: str) -> Optional[dict]:
    """A class/function *name* containing the anchor token. Deliberately
    kept separate from import evidence — a name is not an observation of
    usage."""
    if not anchor_norm:
        return None
    lines = _read_lines(path)
    if lines is None:
        return None
    for lineno, line in enumerate(lines, start=1):
        m = _DEF_LINE_RE.match(line)
        if not m:
            continue
        if anchor_norm in _normalize_token(m.group(1)):
            return {"line": lineno, "snippet": line.strip()[:200], "matched_symbol": m.group(1)}
    return None


def _find_api_call_evidence(path: Path, anchor: str) -> Optional[dict]:
    """
    A real, qualified callable-API usage tied to the anchor (e.g.
    `hashlib.sha256(`, `hmac.new(`). Stronger than a bare import line
    because it shows the specific primitive is actually invoked, not just
    that the module has access to the containing package. Still never
    treated as VERIFIED — see module docstring.
    """
    patterns = ANCHOR_API_CALL_PATTERNS.get(anchor)
    if not patterns:
        return None
    lines = _read_lines(path)
    if lines is None:
        return None
    for lineno, line in enumerate(lines, start=1):
        for pattern in patterns:
            m = pattern.search(line)
            if m:
                return {"line": lineno, "snippet": line.strip()[:200], "matched_api_call": m.group(0).rstrip("(").strip()}
    return None


def scan_repository_for_api_call_evidence(anchor: str, modules: list[dict], repo_root: Path) -> list[dict]:
    """
    Strongest route: independent, repository-wide scan for a real callable-
    API usage tied to the anchor (see ANCHOR_API_CALL_PATTERNS). Only
    defined for anchors with a known, low-false-positive call signature;
    for anchors without one, this simply returns no hits and Level 3
    (import-line evidence) or the weaker fallbacks still apply.
    """
    if anchor not in ANCHOR_API_CALL_PATTERNS:
        return []
    hits = []
    for m in modules:
        path = _resolve_module_path(m, repo_root)
        if path is None:
            continue
        evidence = _find_api_call_evidence(path, anchor)
        if evidence:
            hits.append({"module": m, "evidence": evidence})
    hits.sort(key=lambda h: str(h["module"].get("id", "")))
    return hits


def scan_repository_for_import_evidence(anchor: str, modules: list[dict], repo_root: Path) -> list[dict]:
    """
    Level 3 — independent of any path/name match. Scans every eligible
    production module's own source file for a real import statement tied to
    the anchor's known package family, regardless of whether that module's
    path/name mentions the anchor at all.

    Returns hits sorted deterministically by module id. All hits are
    returned (not truncated here); truncation to `top_k` happens once, in
    `ground_claim`, after all routes for the claim have been merged — so
    with N genuinely importing production modules, more than one can be
    retained in the final edge list together, up to that shared cap.
    """
    hints = ANCHOR_PACKAGE_HINTS.get(anchor)
    if not hints:
        return []
    hits = []
    for m in modules:
        path = _resolve_module_path(m, repo_root)
        if path is None:
            continue
        evidence = _find_import_line_evidence(path, hints)
        if evidence:
            hits.append({"module": m, "evidence": evidence})
    hits.sort(key=lambda h: str(h["module"].get("id", "")))
    return hits


def scan_repository_for_symbol_matches(anchor: str, modules: list[dict], repo_root: Path) -> list[dict]:
    """
    Level 3b — a distinct, weaker, independent route: a class/def whose name
    contains the anchor token, found anywhere in the repository (not
    restricted to path-matched modules). Never labeled import/API evidence.
    """
    anchor_norm = _normalize_token(anchor)
    hits = []
    for m in modules:
        path = _resolve_module_path(m, repo_root)
        if path is None:
            continue
        evidence = _find_symbol_definition_evidence(path, anchor_norm)
        if evidence:
            hits.append({"module": m, "evidence": evidence})
    hits.sort(key=lambda h: str(h["module"].get("id", "")))
    return hits


# ── Level 4 ──────────────────────────────────────────────────────────────────

class SemanticGrounder:
    """Wraps whichever embedding backend is available and records which one."""

    def __init__(self):
        self.backend_name = "unavailable"
        self._model = None
        if SentenceTransformer is not None:
            try:
                self._model = SentenceTransformer(_MODEL_NAME)
                self.backend_name = _MODEL_NAME
            except Exception as e:  # pragma: no cover - network/model issues
                logger.warning("Could not load %s (%s); using hashing fallback.", _MODEL_NAME, e)
        if self._model is None and _HashingTextEncoder is not None:
            self._model = _HashingTextEncoder()
            self.backend_name = "deterministic_hashing_fallback"

    @property
    def available(self) -> bool:
        return self._model is not None

    def similarity(self, text_a: str, text_b: str) -> float:
        if not self.available:
            return 0.0
        import numpy as np
        vecs = self._model.encode([text_a, text_b])
        a, b = np.asarray(vecs[0], dtype="float64"), np.asarray(vecs[1], dtype="float64")
        na, nb = np.linalg.norm(a), np.linalg.norm(b)
        if na == 0 or nb == 0:
            return 0.0
        return float(np.dot(a, b) / (na * nb))


# ── Level 5 ──────────────────────────────────────────────────────────────────

_STOPWORDS = {
    "the", "a", "an", "our", "is", "are", "of", "to", "and", "for", "with",
    "on", "in", "that", "this", "not", "does", "any", "or", "by", "at", "as",
}


def weak_lexical_overlap(claim_text: str, module_id: str) -> float:
    claim_tokens = {
        t for t in re.findall(r"[a-z0-9]+", claim_text.lower()) if t not in _STOPWORDS and len(t) >= 3
    }
    module_tokens = {
        t for t in re.findall(r"[a-z0-9]+", module_id.lower()) if t not in _STOPWORDS and len(t) >= 3
    }
    if not claim_tokens or not module_tokens:
        return 0.0
    overlap = claim_tokens & module_tokens
    if not overlap:
        return 0.0
    return round(len(overlap) / len(module_tokens), 3)


# ── Per-claim grounding ──────────────────────────────────────────────────────

def ground_claim(
    claim: dict,
    modules: list[dict],
    repo_root: Path,
    semantic: Optional[SemanticGrounder] = None,
    top_k: int = 2,
) -> list[GroundingEdge]:
    """
    Produce at most `top_k` grounding edges for one claim.

    Levels 1/2 (path/name match), 3 (repository-wide import evidence), and
    3b (repository-wide symbol-name match) are independent routes: each is
    tried for every detected anchor regardless of whether the others found
    anything. When multiple routes (or multiple anchors) point at the same
    module, the strongest route wins (import evidence > path match > symbol
    match); ties are broken by module id for determinism. Only if none of
    these anchor-based routes produce anything at all do we fall back to
    Level 4 (semantic) and then Level 5 (weak lexical, always HEURISTIC).
    """
    claim_id, text = claim["claim_id"], claim.get("text", "")
    anchors = detect_anchors(text)

    # module_id -> best (priority_tuple, GroundingEdge) seen so far
    best_by_module: dict[str, tuple] = {}

    def _consider(mid: str, edge: GroundingEdge, route: str):
        priority = _ROUTE_PRIORITY[route][0]
        key = (priority, mid)
        current = best_by_module.get(mid)
        if current is None or priority < current[0][0]:
            best_by_module[mid] = (key, edge)

    for anchor in sorted(anchors):
        # Level 3 (strongest): independent repository-wide scan for a real
        # callable-API usage (e.g. `hashlib.sha256(`, `hmac.new(`).
        for hit in scan_repository_for_api_call_evidence(anchor, modules, repo_root):
            m, ev = hit["module"], hit["evidence"]
            mid = m.get("id")
            _consider(mid, GroundingEdge(
                claim_id=claim_id, module_id=mid,
                edge_type=EDGE_IMPLEMENTED_BY_API_CALL,
                relationship="inferred",
                confidence=_ROUTE_PRIORITY["api_call_evidence"][1],
                provenance={
                    "repo_path": m.get("filepath"),
                    "file": m.get("filepath"),
                    "line": ev["line"],
                    "snippet": ev.get("snippet"),
                    "matched_technical_anchor": anchor,
                    "matched_api_call": ev.get("matched_api_call"),
                },
                evidence_source="repository_static_scan",
                grounding_method="api_call_evidence",
                validation_status=INFERRED,
            ), "api_call_evidence")

        # Level 3 (weaker): independent repository-wide import evidence scan
        for hit in scan_repository_for_import_evidence(anchor, modules, repo_root):
            m, ev = hit["module"], hit["evidence"]
            mid = m.get("id")
            _consider(mid, GroundingEdge(
                claim_id=claim_id, module_id=mid,
                edge_type=EDGE_IMPLEMENTED_BY_IMPORT,
                relationship="inferred",
                confidence=_ROUTE_PRIORITY["import_api_evidence"][1],
                provenance={
                    "repo_path": m.get("filepath"),
                    "file": m.get("filepath"),
                    "line": ev["line"],
                    "snippet": ev.get("snippet"),
                    "matched_technical_anchor": anchor,
                    "matched_import": ev.get("matched_import"),
                },
                evidence_source="repository_static_scan",
                grounding_method="import_api_evidence",
                validation_status=INFERRED,
            ), "import_api_evidence")

        # Level 1/2: anchor also appears as a path/module token
        for m in symbol_module_matches(anchor, modules):
            mid = m.get("id")
            _consider(mid, GroundingEdge(
                claim_id=claim_id, module_id=mid,
                edge_type=EDGE_IMPLEMENTED_BY_ANCHOR,
                relationship="inferred",
                confidence=_ROUTE_PRIORITY["explicit_technical_anchor"][1],
                provenance={
                    "repo_path": m.get("filepath"),
                    "matched_technical_anchor": anchor,
                    "matched_module_token": _normalize_token(anchor),
                },
                evidence_source="repository_module_path",
                grounding_method="explicit_technical_anchor",
                validation_status=INFERRED,
            ), "explicit_technical_anchor")

        # Level 3b: independent repository-wide symbol-name scan (never
        # called import/API evidence — a name is not an observed usage)
        for hit in scan_repository_for_symbol_matches(anchor, modules, repo_root):
            m, ev = hit["module"], hit["evidence"]
            mid = m.get("id")
            _consider(mid, GroundingEdge(
                claim_id=claim_id, module_id=mid,
                edge_type=EDGE_IMPLEMENTED_BY_SYMBOL,
                relationship="inferred",
                confidence=_ROUTE_PRIORITY["symbol_match"][1],
                provenance={
                    "repo_path": m.get("filepath"),
                    "file": m.get("filepath"),
                    "line": ev["line"],
                    "snippet": ev.get("snippet"),
                    "matched_technical_anchor": anchor,
                    "matched_symbol": ev.get("matched_symbol"),
                },
                evidence_source="repository_static_scan",
                grounding_method="symbol_match",
                validation_status=INFERRED,
            ), "symbol_match")

    if best_by_module:
        ranked = sorted(best_by_module.values(), key=lambda kv: kv[0])
        return [edge for _, edge in ranked[:top_k]]

    edges: list[GroundingEdge] = []

    # Level 4: semantic fallback, only if no anchor-based candidate exists
    if semantic is not None and semantic.available:
        scored = []
        for m in modules:
            mid = m.get("id", "")
            sim = semantic.similarity(text, mid.replace(".", " "))
            if sim > 0.0:
                scored.append((sim, m))
        scored.sort(key=lambda x: -x[0])
        # Conservative bar: only report the strongest semantic candidate(s),
        # and only above a floor that rules out noise-level cosine scores.
        semantic_floor = 0.55 if semantic.backend_name == _MODEL_NAME else 0.90
        for sim, m in scored[:top_k]:
            if sim < semantic_floor:
                continue
            edges.append(GroundingEdge(
                claim_id=claim_id, module_id=m.get("id"),
                edge_type=EDGE_IMPLEMENTED_BY_SEMANTIC,
                relationship="inferred",
                confidence=round(min(sim, 0.80), 3),
                provenance={
                    "repo_path": m.get("filepath"),
                    "embedding_backend": semantic.backend_name,
                    "similarity_score": round(sim, 4),
                },
                evidence_source="semantic_embedding",
                grounding_method="semantic_similarity",
                validation_status=INFERRED,
            ))
        if edges:
            return edges[:top_k]

    # Level 5: weak lexical fallback, always HEURISTIC
    scored = []
    for m in modules:
        score = weak_lexical_overlap(text, str(m.get("id", "")))
        if score > 0:
            scored.append((score, m))
    scored.sort(key=lambda x: -x[0])
    for score, m in scored[:top_k]:
        edges.append(GroundingEdge(
            claim_id=claim_id, module_id=m.get("id"),
            edge_type=EDGE_IMPLEMENTED_BY_HEURISTIC_LEXICAL,
            relationship="heuristic",
            confidence=round(min(score, 0.35), 3),
            provenance={
                "repo_path": m.get("filepath"),
                "overlap_ratio": score,
            },
            evidence_source="lexical_keyword_overlap",
            grounding_method="weak_lexical_overlap",
            validation_status=HEURISTIC,
        ))

    return edges[:top_k]


# ── Dependency declaration vs. observed usage ───────────────────────────────

def declared_but_not_observed(repo_index: dict) -> list[dict]:
    """
    Flag declared dependencies that static import analysis never touches.
    Deliberately NOT called "unused" — dynamic imports, plugins, config-driven
    loading, or generated code can all exist outside what this scan can see.
    """
    observed = {
        str(e.get("target", "")).split(".")[0].lower()
        for e in repo_index["import_edges"]
        if e.get("classification") == "third_party"
    }
    findings = []
    for dep in repo_index["declared_dependencies"]:
        if str(dep).lower() not in observed:
            findings.append({
                "dependency": dep,
                "finding": "DECLARED_BUT_NOT_OBSERVED_IN_STATIC_IMPORTS",
                "explanation": (
                    "This dependency is declared in the repository's manifest "
                    "but no static import statement referencing it was found "
                    "anywhere in the scanned source tree. This does not "
                    "establish anything about whether or how it is invoked at "
                    "runtime — dynamic imports, optional plugins, "
                    "configuration-driven loading, or generated code can all "
                    "reference it in ways static analysis cannot observe."
                ),
            })
    return findings


# ── Graph integration ────────────────────────────────────────────────────────

def integrate_into_fused_graph(fused_graph_path: Path, grounding_edges: list[GroundingEdge]) -> dict:
    """
    Merge grounding edges into fused_knowledge_graph.json in place.

    If an edge already exists between the same (claim, module) pair (e.g.
    from the Stage-5 lexical/heuristic bridge), this UPGRADES that edge's
    metadata in place rather than adding a second, silently-conflicting
    parallel edge — the graph format here is a simple directed graph (one
    edge per ordered pair), so two edges for the same pair would just have
    the second silently overwrite the first once reloaded into a DiGraph.
    """
    if not fused_graph_path.exists():
        logger.warning("Fused graph not found at %s — nothing to integrate.", fused_graph_path)
        return {"edges_added": 0, "edges_upgraded": 0}

    data = json.loads(fused_graph_path.read_text(encoding="utf-8"))
    edges = data.get("edges", [])
    index = {(e.get("source"), e.get("target")): e for e in edges}

    added, upgraded = 0, 0
    for ge in grounding_edges:
        key = (ge.claim_id, ge.module_id)
        record = {
            "source": ge.claim_id,
            "target": ge.module_id,
            "edge_type": ge.edge_type,
            "relationship": ge.relationship,
            "confidence": ge.confidence,
            "weight": ge.confidence,
            "provenance": ge.provenance,
            "evidence_source": ge.evidence_source,
            "grounding_method": ge.grounding_method,
            "validation_status": ge.validation_status,
        }
        if key in index:
            index[key].update(record)
            upgraded += 1
        else:
            edges.append(record)
            index[key] = record
            added += 1

    data["edges"] = edges
    # Keep "links" (alias consumed by mhqg_engine/contradiction_detector) in sync.
    data["links"] = edges
    if "metadata" in data:
        data["metadata"]["total_edges"] = len(edges)
        data["metadata"]["claim_grounding_edges_added"] = added
        data["metadata"]["claim_grounding_edges_upgraded"] = upgraded

    fused_graph_path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    logger.info("Fused graph updated: %d edges added, %d upgraded → %s", added, upgraded, fused_graph_path)
    return {"edges_added": added, "edges_upgraded": upgraded}


# ── Top-level run + report ──────────────────────────────────────────────────

def regenerate_graphml(fused_graph_path: Path) -> bool:
    """
    Re-export fused_knowledge_graph.graphml from the (now claim-grounding-
    updated) JSON, so GraphML never goes stale relative to the edges this
    module just added. Called automatically at the end of `run_grounding`
    (grounding must run — and this must regenerate — AFTER Stage 5 fusion
    and BEFORE anything downstream reads the GraphML for visualization).
    """
    if not fused_graph_path.exists():
        return False
    try:
        import networkx as nx
    except ImportError:
        logger.warning("networkx not available — skipping GraphML regeneration.")
        return False

    data = json.loads(fused_graph_path.read_text(encoding="utf-8"))
    G = nx.DiGraph()
    for n in data.get("nodes", []):
        nid = n["id"]
        attrs = {k: v for k, v in n.items() if k != "id" and isinstance(v, (str, int, float, bool, type(None)))}
        G.add_node(nid, **attrs)
    for e in data.get("edges", []):
        attrs = {}
        for k, v in e.items():
            if k in ("source", "target"):
                continue
            if isinstance(v, dict):
                attrs[k] = json.dumps(v)
            elif isinstance(v, (str, int, float, bool)):
                attrs[k] = v
            elif v is None:
                attrs[k] = ""
        G.add_edge(e["source"], e["target"], **attrs)

    graphml_path = fused_graph_path.with_suffix(".graphml")
    nx.write_graphml(G, str(graphml_path))
    logger.info("Regenerated GraphML (post-grounding) → %s (%d nodes, %d edges)",
                graphml_path, G.number_of_nodes(), G.number_of_edges())
    return True


def run_grounding(
    whitepaper_path: Path,
    codebase_knowledge_path: Path,
    repo_root: Path,
    fused_graph_path: Optional[Path] = None,
    use_semantic: bool = True,
    regenerate_graphml_after: bool = True,
) -> dict:
    claims = load_claims(whitepaper_path)
    repo_index = load_repository_index(codebase_knowledge_path)
    modules = repo_index["modules"]

    semantic = SemanticGrounder() if use_semantic else None

    all_edges: list[GroundingEdge] = []
    per_claim: dict[str, list[GroundingEdge]] = {}
    for claim in claims:
        edges = ground_claim(claim, modules, repo_root, semantic=semantic)
        per_claim[claim["claim_id"]] = edges
        all_edges.extend(edges)

    dep_findings = declared_but_not_observed(repo_index)

    counts = {
        "num_claims": len(claims),
        "num_claims_grounded": sum(1 for c in per_claim.values() if c),
        "num_claim_module_edges": len(all_edges),
        "num_verified": sum(1 for e in all_edges if e.validation_status == VERIFIED),
        "num_inferred": sum(1 for e in all_edges if e.validation_status == INFERRED),
        "num_heuristic": sum(1 for e in all_edges if e.validation_status == HEURISTIC),
        "num_no_grounding": sum(1 for c in per_claim.values() if not c),
        "grounding_method_breakdown": {},
        "embedding_backend": semantic.backend_name if semantic else "disabled",
        "declared_but_not_observed_in_static_imports": dep_findings,
    }
    for e in all_edges:
        counts["grounding_method_breakdown"][e.grounding_method] = (
            counts["grounding_method_breakdown"].get(e.grounding_method, 0) + 1
        )

    integration = {"edges_added": 0, "edges_upgraded": 0}
    if fused_graph_path is not None:
        integration = integrate_into_fused_graph(fused_graph_path, all_edges)
        if regenerate_graphml_after:
            regenerate_graphml(fused_graph_path)

    report = {
        "counts": counts,
        "integration": integration,
        "edges": [
            {
                "claim_id": e.claim_id,
                "module_id": e.module_id,
                "edge_type": e.edge_type,
                "relationship": e.relationship,
                "confidence": e.confidence,
                "provenance": e.provenance,
                "evidence_source": e.evidence_source,
                "grounding_method": e.grounding_method,
                "validation_status": e.validation_status,
            }
            for e in all_edges
        ],
    }
    return report


def main():
    parser = argparse.ArgumentParser(description="Claim → Code Grounding Layer")
    parser.add_argument("--whitepaper", default="data/processed/vaultchain_pitch_parsed.json")
    parser.add_argument("--codebase", default="data/processed/codebase_knowledge.json")
    parser.add_argument("--repo-root", default=".")
    parser.add_argument("--fused-graph", default="data/processed/fused_knowledge_graph.json")
    parser.add_argument("--output", default="data/processed/claim_code_grounding.json")
    parser.add_argument("--no-semantic", action="store_true")
    parser.add_argument("--no-integrate", action="store_true")
    parser.add_argument("--no-graphml", action="store_true")
    args = parser.parse_args()

    report = run_grounding(
        whitepaper_path=Path(args.whitepaper),
        codebase_knowledge_path=Path(args.codebase),
        repo_root=Path(args.repo_root),
        fused_graph_path=None if args.no_integrate else Path(args.fused_graph),
        use_semantic=not args.no_semantic,
        regenerate_graphml_after=not args.no_graphml,
    )

    Path(args.output).write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(report["counts"], indent=2, ensure_ascii=False))
    logger.info("Report written to %s", args.output)


if __name__ == "__main__":
    main()
