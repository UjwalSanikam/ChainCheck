# E3 Grounding Debug/Fix Report

## Scope and result

This pass diagnosed and corrected the E3 adapter boundary without running Ollama, generating questions, evaluating outputs, or changing the benchmark, frozen grounding implementation, or methodology. All six pinned repository artifacts were rebuilt in isolated case directories.

## Root cause

The adapter passed the frozen Claim→Code Grounding v3 a Python-oriented module index produced by the existing parser. The benchmark claims primarily point to C++, Go, and JavaScript source files, which that parser does not index. For ClickHouse, v3's conservative weak lexical fallback consequently matched the word “ClickHouse” in unrelated Python tooling modules (`utils.backupview.clickhouse_backupview` and `ci.workflows.optimize_clickhouse`). The other cases produced no grounding because their relevant evidence was not represented in the parser's Python import graph and their terms did not activate v3's recognized anchors.

## Fix

`src/eval/e3_adapter.py` now preserves the complete parser output as `codebase_knowledge_full.json`, then gives v3 a clearly marked production grounding view that excludes CI, test, script, and utility namespaces. It also persists authoritative benchmark repository evidence separately in `benchmark_repository_evidence.json`. No grounding edge is injected, no human label is copied, and the frozen v3 code is unchanged.

The adapter continues to build each case under its own artifact directory and passes that directory to the native pipeline, preventing cross-case state reuse. The redundant post-grounding GraphML regeneration remains disabled at the adapter call boundary because the frozen dependency can fail on `None` GraphML attributes; this does not alter v3 source or its grounding result.

## Verification

- ClickHouse contaminated modules: absent from the v3 grounding artifact.
- Current grounding result: ClickHouse 0/4 claims grounded; Weaviate 0/3; Cosign 0/3; Formance Ledger 0/3; Ory Hydra 0/3; HashiCorp Vault 0/4.
- Multi-hop reasoning traces: none were fabricated; current artifact traces are empty because no qualifying grounding paths were produced.
- The representative repository evidence for ClickHouse, Weaviate, Ory Hydra, and Vault is present in the case-local evidence artifacts and resolves to files in the pinned repositories.
- Human validation fields are absent from generated artifacts.
- Frozen `src/grounding/claim_to_code_grounding.py` SHA-256 before/after: `e0be6a06f3d1732f9c9dd9889dd47646e24c89df4dbf3a9bcf35e52fce81d56e`.
- Production question generator was not modified by this pass.

## Files changed in this pass

- `src/eval/e3_adapter.py`
- `tests/test_e3_adapter.py`
- `E3_GROUNDING_DEBUG_FIX_REPORT.md`

## Test result

`pytest -q`: **56 passed, 0 failed**.

The added E3 regression coverage verifies contamination absence, case isolation, authoritative claim IDs, current-case provenance/evidence, repository evidence reachability, and absence of human labels.

## Final status

E3 artifacts are rebuilt and structurally validated for all six pinned cases. The false-positive ClickHouse contamination is removed without weakening the frozen grounding implementation. Genuine experiment execution remains out of scope for this pass and was not run; Ollama was not contacted.
