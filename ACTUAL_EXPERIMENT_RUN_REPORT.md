# ChainCheck Actual Experiment Run Report

## Status

**FAILED / NOT_RUN** — execution stopped during mandatory preflight. No E0,
E1, E2, or E3 research generation was started.

## Configuration

- Provider: Ollama
- Model tag: `qwen2.5-coder:latest`
- Model ID: `dae161e27b0e`
- Temperature: `0`
- Maximum generation tokens: `512`
- Question unit: one question per canonical claim
- Benchmark: 20 claims across 6 cases
- Template: `experiment-neutral-v1`

## Frozen grounding

- File: `src/grounding/claim_to_code_grounding.py`
- Expected SHA-256: `e0be6a06f3d1732f9c9dd9889dd47646e24c89df4dbf3a9bcf35e52fce81d56e`
- Actual SHA-256: `e0be6a06f3d1732f9c9dd9889dd47646e24c89df4dbf3a9bcf35e52fce81d56e`
- Verification: **PASSED**

## Preflight blockers

1. Ollama is installed at `/opt/homebrew/bin/ollama`, but the daemon is not
   reachable at `127.0.0.1:11434`. The non-generating `ollama list` probe
   failed with a connection/operation-not-permitted error. No model request
   was sent.
2. The six pinned repositories are not restored under
   `data/raw/repositories/`. The current directory contains unrelated
   repositories (`open-webui` and `cryptosecure_startup`), not the six pinned
   benchmark repositories. The setup manifest supplies commit SHAs but no
   repository URLs, so no URL was guessed and no substitute checkout was used.
3. Existing `data/processed` outputs are from the prior single-startup
   pipeline and are not genuine six-case E3 artifacts. They were not reused.

## Execution results

- Repository restoration: **NOT_RUN / BLOCKED**
- Genuine E3 artifact generation: **NOT_RUN / BLOCKED**
- E0 generation: **NOT_RUN**
- E1 generation: **NOT_RUN**
- E2 generation: **NOT_RUN**
- E3 generation: **NOT_RUN**
- Evaluation: **NOT_RUN**
- Ablations: **NOT_RUN**
- Research questions generated: **0**
- Research metrics generated: **0**

## Validation

- Test suite: **47/47 passed**
- Frozen grounding hash: **passed**
- Ground-truth or cross-condition leakage checks: **not exercised in a real run**
- Mock dry-run: previously verified E0/E1/E2 at 20 units each with identical
  ordering; E3 blocked. Those mock artifacts are not research outputs.

## Required unblock actions

- Restore each of the six repositories at the exact pinned SHA, with verified
  source URLs and checkout manifests.
- Make the Ollama daemon reachable and verify the exact model tag/ID without
  sending an experiment prompt.
- Re-run preflight, then generate and validate genuine E3 artifacts before any
  E0–E3 generation.

## Artifact location

No `chaincheck_actual_experiment_v1.zip` was created because the execution
protocol requires successful genuine execution before packaging actual-run
artifacts. No fabricated or partial research archive was produced.

## Repository-restoration pass

This pass restored and verified five pinned repositories using filtered,
depth-1 exact-commit fetches:

- CLICKHOUSE — expected/actual `93ef7aa65ae2b9ecacff6f55c5e0ae9e155baafd` — VERIFIED
- WEAVIATE — expected/actual `e3f4df7ba89fddc6a6c03fd54102fcc7fed63b7f` — VERIFIED
- COSIGN — expected/actual `907c3d899c0e5e8ea1c5ce78c23db6d9a9d40247` — VERIFIED
- FORMANCE_LEDGER — expected/actual `14405878fc8c200ddd64f8b9784ff772f462d332` — VERIFIED
- ORY_HYDRA — expected/actual `4174065ffb052799890f7480f5360a877a67ffc1` — VERIFIED

HASHICORP_VAULT could not be restored. The remote rejected the exact commit
with `upload-pack: not our ref ae269540b773f0f81fc8c34c36c75d15515e4ec6`.
No substitute commit was used and the incomplete checkout was removed.
Details are recorded in `config/repository_manifest.json`.

Repository-only preflight: **BLOCKED**. Test suite after restoration: **47/47
passed**. Frozen grounding SHA remains verified. No Ollama call or experiment
was made.

## Corrected Vault restoration pass

The authoritative setup archive and Vault case metadata both specify
`ae269540b773f0f81fc8c34c36c75d15515e4ec4`. The earlier `...ec6` value was an
erroneous transcription and was removed from the repository manifest.

All six repositories are now restored at exact clean working trees and exact
remotes; `config/repository_manifest.json` records the verified results. The
frozen v3 hash remains verified and the test suite remains **47/47 passed**.

The non-generating Ollama availability check still fails in this execution
environment with a connection/operation-not-permitted error for
`127.0.0.1:11434`. Therefore the final preflight is still **NOT READY** and no
E0/E1/E2/E3 generation, E3 artifact construction, evaluation, or ablation was
started.
