# E3 Grounding Diagnostic Report

## 1. Executive conclusion

The 0/20 result is **not an accidental E3 case-directory, claim-ID, serialization, repository, or stale-artifact failure**. It is reproducible with the frozen v3 entry point against the current adapter-produced inputs. More precisely, the benchmark repository evidence exists and reaches the case-local evidence artifact, but it is not transformed into the Python module representation consumed by frozen v3. Consequently the relevant C++, Go, and gRPC evidence cannot satisfy v3's existing matching rules. The result is therefore a reproducible limitation of the frozen v3 grounding implementation as integrated with its existing parser representation, not evidence that v3 recognized and rejected the source evidence.

## 2. Six representative traces

| Case | Claim | Evidence present | Reaches v3 | Eligible v3 rule | Grounded | Reason |
|---|---|---|---|---|---|---|
| ClickHouse | `CH-CLAIM-001` | Yes: `src/Core/Block.h`, exists at pinned SHA | Claim text reaches `startup_parsed.json`; `codebase_knowledge.json` has Python nodes only | None: `vectorized`, `column blocks`, and SIMD are not frozen technical anchors; Block.h is not a v3 module | No | C++ symbol/file evidence is retained in benchmark evidence but absent from v3's module index |
| Cosign | `CS-CLAIM-002` | Yes: `pkg/cosign/tlog.go`, exists at pinned SHA | Yes; v3 input has zero Python modules | None: Rekor/transparency-log Go evidence is not an existing anchor/API/import rule | No | Go source is not represented by the parser output |
| Formance Ledger | `FL-CLAIM-001` | Yes: `internal/controller/ledger/numscript_parser.go`, exists at pinned SHA | Yes; v3 input has zero Python modules | None: Numscript is not a frozen anchor/package rule | No | Go import and symbol evidence is outside the v3 input schema |
| Vault | `VLT-CLAIM-001` | Yes: `vault/barrier_aes_gcm.go`, exists at pinned SHA | Yes; v3 input has zero Python modules | `AES` is a frozen anchor, but no eligible module contains the anchor/API/import evidence | No | The AES-GCM Go implementation never reaches the module list consumed by v3 |
| Ory Hydra | `OH-CLAIM-003` | Yes: `jwk/handler.go`, exists at pinned SHA | Yes; v3 input contains only parser-supported nodes | No eligible RSA/JWT/API/import evidence in the supplied module representation | No | Go JWK/RS256 evidence is not represented as v3 modules |
| Weaviate | `WV-CLAIM-003` | Yes: `adapters/handlers/grpc/server.go` and `grpc.NewServer` evidence, exists at pinned SHA | Yes; v3 input has Python nodes only | No gRPC anchor/API rule in frozen v3 | No | Go gRPC API evidence is absent from the module index |

“Present” was checked in `processed/benchmark_repository_evidence.json` and against the corresponding pinned repository, not by substituting a new search result. “Reaches v3” was checked through the actual `run_grounding(startup_parsed.json, codebase_knowledge.json, repository)` call and claim IDs/text in the v3 input.

## 3. ClickHouse contamination

The old false positives came from weak lexical overlap: the claim contained “ClickHouse”, and unrelated Python tooling module IDs contained the same token. The adapter now gives v3 a production grounding view excluding CI, test, script, and utility namespaces. The two old IDs, `utils.backupview.clickhouse_backupview` and `ci.workflows.optimize_clickhouse`, are absent from the current grounding artifact.

The legitimate `src/Core/Block.h` evidence is different: it exists at the pinned repository commit and is present in the case-local benchmark evidence artifact, but the native parser walks Python files and emits Python import/module structures. `Block.h` is not in that representation, and “vectorized query”, “column blocks”, and SIMD do not match any frozen technical-anchor/API/import mechanism. Thus contamination is fixed, legitimate evidence exists, legitimate evidence reaches the adapter and pre-grounding evidence artifact, but it does not reach v3 as a consumable code module and cannot produce an edge.

## 4. Parser/language limitation

The actual parser documentation and implementation state that its import-graph mode walks Python source files and extracts Python `import` / `from ... import ...` statements using Python AST parsing. Its dependency mode recognizes selected manifest formats (`requirements*.txt`, `package.json`, and `pyproject.toml`), but that is dependency metadata, not source-level Go/C++/JavaScript symbol or API extraction.

The six representative source languages are: ClickHouse C++; Cosign Go; Formance Ledger Go; Vault Go; Ory Hydra Go; Weaviate Go. The current v3 module representation therefore establishes:

```text
repository evidence exists
  ≠ parser extracted source evidence
  ≠ v3 consumed that source evidence as a module
  ≠ a frozen v3 rule recognized it
  ≠ a grounding edge exists
```

## 5. Data-flow proof

For every representative claim, the diagnostic verified:

1. The authoritative claim ID and text are preserved in `processed/startup_parsed.json`.
2. The expected repository file and description are preserved in `processed/benchmark_repository_evidence.json`.
3. The repository file exists under the case-local pinned repository at the manifest SHA.
4. The adapter writes the complete native parser result to `codebase_knowledge_full.json` and the filtered production view to `codebase_knowledge.json`.
5. The adapter invokes frozen v3 with `startup_parsed.json`, `codebase_knowledge.json`, and the case-local repository root.
6. The actual v3 call reproduces zero edges for all six representatives; the stored artifacts contain zero edges for all 20 claims.

No wrong case directory, stale SHA, missing claim text, serialization loss, shared repository state, or human-label field was found.

## 6. Tests

- Previous suite: 56 tests passed.
- Diagnostic tests added: 2.
- Final suite: **58 passed, 0 failed**.
- The diagnostic tests verify evidence presence before grounding, claim reachability, reproducible frozen-v3 zero results, ClickHouse contamination absence, case isolation, and human-label isolation.

## 7. Integrity

- Frozen v3 SHA before: `e0be6a06f3d1732f9c9dd9889dd47646e24c89df4dbf3a9bcf35e52fce81d56e`.
- Frozen v3 SHA after: `e0be6a06f3d1732f9c9dd9889dd47646e24c89df4dbf3a9bcf35e52fce81d56e`.
- All six repository HEAD SHAs exactly match their configured pins; Vault ends in `...15e4ec4`.
- Repository remotes match the intended GitHub URLs.
- Human-label leakage: not detected in E3 artifacts.
- Ollama calls: none.
- Experiments, question generation, evaluation, ablations, and metrics: not run.

## 8. Experiment readiness

The diagnostic gate is complete, but the current infrastructure has no grounding edges for the 20 benchmark claims. No architectural or frozen-v3 change was authorized in this pass.

**NOT_READY_FOR_EXPERIMENT**
