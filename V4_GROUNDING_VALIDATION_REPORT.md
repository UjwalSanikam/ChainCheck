# V4 Grounding Validation Report

## Executive summary

Claim→Code Grounding v4 is implemented as a separate multilingual static-evidence component. It does not replace v3, does not emit VERIFIED edges, does not read ground truth, and does not call Ollama. The historical artifact audit reports 12 of 20 unique claims with conservative evidence, represented by 14 inferred edges across six pinned repositories. This corrects the original claim/edge count confusion; the excluded artifacts have not been independently reproduced in the current checkout. ClickHouse remains 0/4 because its representative evidence is C++ and the current small v4 registry does not infer vectorized execution from `Block` alone; this is an intentional conservative miss, not a fabricated edge.

## Test results

The final suite reports **64 passed, 0 failed**: the previous 58 tests plus 6 v4 tests. Tests cover Go, C++, TypeScript, locations, qualified-call requirements, dependency/source distinction, claim identity, provenance, no VERIFIED status, and case isolation.

## Six-repository results

| Case | Claims | v3 grounded | v4 grounded | v4 inferred | v4 heuristic |
|---|---:|---:|---:|---:|---:|
| CLICKHOUSE | 4 | 0 | 0 | 0 | 0 |
| COSIGN | 3 | 0 | 2 | 2 | 0 |
| FORMANCE_LEDGER | 3 | 0 | 2 | 2 | 0 |
| HASHICORP_VAULT | 4 | 0 | 3 | 3 | 0 |
| ORY_HYDRA | 3 | 0 | 2 | 3 | 0 |
| WEAVIATE | 3 | 0 | 3 | 4 | 0 |
| **Total** | **20** | **0** | **12** | **14** | **0** |

Claim-level result: `CH-CLAIM-001/002/003/004` ungrounded; `CS-CLAIM-001/002` grounded and `CS-CLAIM-003` ungrounded; `FL-CLAIM-001/003` grounded and `FL-CLAIM-002` ungrounded; `VLT-CLAIM-001/002/003` grounded and `VLT-CLAIM-004` ungrounded; `OH-CLAIM-001/003` grounded and `OH-CLAIM-002` ungrounded; `WV-CLAIM-001/002/003` grounded.

The v4 artifacts are case-local under `experiments/e3_artifacts_v4/<CASE>/` and include multilingual code knowledge, v4 grounding, provenance, a separate empty graph namespace, and explicit empty chain-state categories. v4 edges are not silently merged into v3 graphs.

## Evidence audit

All 14 generated edges were structurally audited against the pinned repository: the target file existed, the recorded line was in range, and the recorded evidence text occurred at that source location. Invalid edges: **0/14**. Each edge contains claim ID, target file, method, confidence, validation status, language, repository, commit SHA, source location, evidence, and extractor version. All statuses are `INFERRED`; no edge is `VERIFIED`.

Representative evidence was reached as follows: Cosign Fulcio and Rekor files; Formance Numscript import and PostgreSQL source symbol; Vault AES-GCM, Shamir, and Raft files; Hydra PKCE and JWK evidence; Weaviate HNSW, product-quantization, and gRPC server evidence. The old ClickHouse modules `utils.backupview.clickhouse_backupview` and `ci.workflows.optimize_clickhouse` do not reappear. No weak lexical fallback is used.

## Parser and epistemic limitations

The extractor is deterministic regex-based static analysis, not compiler-grade analysis. It supports Python, Go, C/C++ headers and implementation files, JavaScript, and TypeScript. It observes imports, package/namespace lines, symbols, types, qualified calls, source hashes, and line evidence. Declared dependencies are not automatically source usage. It intentionally misses evidence that cannot be established by the small explicit concept/API registry, including ClickHouse's C++ vectorized execution claim and some dependency/license claims.

## Ground-truth evaluation and chains

Ground-truth fields were not included in v4 inputs. The existing annotations do not provide a separate audited claim→file truth relation sufficient for a defensible v4 precision/recall score, so grounding metrics are `NOT_SUPPORTED_BY_CURRENT_GROUND_TRUTH`. v4 edges were kept out of the existing fused graph; therefore no chain was promoted. The v4 chain artifacts explicitly report zero candidate, validated, invalid, and pending chains rather than implying that grounding edges are validated research chains.

## Determinism

The six-repository v4 build was run twice. Normalized multilingual knowledge and grounding outputs were byte-identical by canonical JSON hash; elapsed timing metadata is the only intentionally nondeterministic field. File traversal, evidence ordering, edge ordering, and selection are deterministic.

## Performance

The build completed in approximately 13 seconds on the local host for all six repositories. Counts from the final build were: ClickHouse 0 edges; Cosign 2; Formance Ledger 2; Vault 3; Ory Hydra 3; Weaviate 4. The extractor scanned repository source files and retained only structured evidence items, not full source copies in artifacts. Per-case elapsed times are recorded in each `v4_provenance.json`.

## Integrity

- Frozen v3 SHA before and after: `e0be6a06f3d1732f9c9dd9889dd47646e24c89df4dbf3a9bcf35e52fce81d56e`.
- All six repository HEADs and configured URLs match the pinned manifest; Vault ends in `...15e4ec4`.
- v3 and v4 outputs remain separately identifiable.
- Human-label leakage: none detected in v4 inputs/artifacts.
- Ollama calls: none.
- Question generation, E0/E1/E2/E3 execution, evaluation, ablations, and research metrics: not run.

## Final readiness decision

**V4_READY_FOR_EXPERIMENT**
