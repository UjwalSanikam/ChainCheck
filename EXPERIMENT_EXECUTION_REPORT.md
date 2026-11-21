# Controlled ChainCheck Experiment Execution Report

## Objective

This was the locked generation-only comparison of E0, E1, E2, E3-v3, and E3-v4. No evaluation, metrics, ablations, statistical analysis, or human-usefulness analysis was performed.

## Model and execution environment

- Model: `qwen2.5-coder:latest`
- Ollama digest: `dae161e27b0e90dd1856c8bb3209201fd6736d8eb66298e75ed87571486f4364`
- Endpoint: `http://127.0.0.1:11434`
- Temperature: `0`
- Max tokens: `512`
- Questions per claim: `1`
- Retry policy: none; no retries were used
- Host: macOS arm64; Python 3.13.9
- Total elapsed generation time: 136.234 seconds
- Per-generation elapsed time: 0.654–3.961 seconds; mean 1.362 seconds

## Conditions and results

| Condition | Expected | Successful | Failed |
|---|---:|---:|---:|
| E0 | 20 | 20 | 0 |
| E1 | 20 | 20 | 0 |
| E2 | 20 | 20 | 0 |
| E3-v3 | 20 | 20 | 0 |
| E3-v4 | 20 | 20 | 0 |
| **Total** | **100** | **100** | **0** |

All responses passed the established question validation. No validation failures, model/API failures, infrastructure failures, or parsing failures occurred. No failure replacement or synthetic output was used.

## Prompt freeze

All 100 prompts were materialized before the first model call under `config/prompt_manifest.json` and `prompts/`. Each records the condition, case, claim, model, digest, configuration, and SHA-256 prompt hash. The frozen system prompt version is `experiment-neutral-v1`. There were 92 unique prompt hashes; repeated hashes are retained and are not deduplicated.

## Artifact validation

- Raw Ollama response bodies: **100/100 persisted**.
- Normalized responses: **100/100 persisted**.
- Prompts: **100/100 persisted**.
- Per-generation metadata and timing: **100/100 persisted** in `provenance/results.json`.
- Failures file: no failures were recorded; the failure artifact was not needed.
- Deterministic condition/case/claim naming: validated.
- No missing raw response was found.

## Isolation and integrity

The five conditions contain the same canonical 20 claim IDs in case/claim order. E0 contains claim text only; E1 adds repository evidence; E2 adds external evidence; E3-v3 uses the case-local frozen-v3 context; E3-v4 uses the case-local multilingual-v4 grounding context. v3 and v4 artifacts remain separate.

Prompt scans found no `human_validation`, `ground_truth`, `reviewer_rationale`, `evaluation_score`, or `expected_answer` fields. Ground-truth annotations were not loaded by the runner. No cross-case or cross-condition output reuse was performed.

## Repository and frozen implementation verification

All six repository HEADs matched the pinned manifest before generation, including Vault ending in `...15e4ec4`. The frozen v3 file remained unchanged:

`src/grounding/claim_to_code_grounding.py` SHA-256: `e0be6a06f3d1732f9c9dd9889dd47646e24c89df4dbf3a9bcf35e52fce81d56e`

The v4 implementation was not modified during generation. No Docker execution occurred.

## Deviations and infrastructure notes

An initial pre-generation launch stopped because the v4 artifact directory had been removed by a cleanup test. It made zero Ollama calls. The previously validated v4 artifacts were rebuilt, verified, and the controlled run then completed normally. No prompt, model, parameter, or condition was changed after generation began.

## Artifact location

Root: `experiments/controlled_experiment_v1/`

This directory contains the manifest, locked configuration, prompts, raw outputs, normalized outputs, provenance, and validation-ready metadata. Research evaluation is intentionally not included.

EXPERIMENT_EXECUTION_COMPLETE
