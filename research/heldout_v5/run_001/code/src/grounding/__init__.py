"""Compatibility boundary for the byte-frozen v3 grounding module.

The supplied v3 source expects edge names introduced by its reference
schema.  Registering those names here leaves the frozen module untouched.
"""
from shared.schema import EDGE_TYPES

EDGE_TYPES.setdefault("IMPLEMENTED_BY_ANCHOR", "IMPLEMENTED_BY_ANCHOR")
EDGE_TYPES.setdefault("IMPLEMENTED_BY_API_CALL", "IMPLEMENTED_BY_API_CALL")
EDGE_TYPES.setdefault("IMPLEMENTED_BY_IMPORT_EVIDENCE", "IMPLEMENTED_BY_IMPORT_EVIDENCE")
EDGE_TYPES.setdefault("IMPLEMENTED_BY_SYMBOL", "IMPLEMENTED_BY_SYMBOL")
EDGE_TYPES.setdefault("IMPLEMENTED_BY_SEMANTIC", "IMPLEMENTED_BY_SEMANTIC")
EDGE_TYPES.setdefault("IMPLEMENTED_BY_HEURISTIC", "IMPLEMENTED_BY_HEURISTIC")
