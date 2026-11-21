# ChainCheck Adapter Review v2

## 1. Actual repository structure

The checkout is a Python ChainCheck application with:

- `pipeline.py`: 14-stage production orchestrator
- `src/extractors/`: whitepaper, repository, patent, and license extraction
- `src/graph/`: knowledge fusion and KG construction
- `src/reasoning/`: multi-hop/path reasoning and contradiction detection
- `src/generation/question_gen.py`: production question generator
- `src/audit/`: provenance/audit output
- `eval/`: existing legacy evaluation harness and ground truth
- `tests/`: current repository tests
- `data/`: raw and processed application data
- `chaincheck_experiment_setup_v1.zip`: experiment inputs/reference package
- `chaincheck_evaluation_v1.zip`: supplied evaluation reference package

The frozen v3 grounding implementation is not present as a source file in the
checkout. It is present only inside the supplied evaluation ZIP at
`src/grounding/claim_to_code_grounding.py`.

## 2. Files changed and added

Added/changed for this adapter work:

- `src/eval/experiment_adapter.py`
- `src/eval/experiment_runner.py`
- `tests/test_experiment_adapter.py`
- `EXPERIMENT_ADAPTER_README.md`
- `CODEX_IMPLEMENTATION_REPORT.md`

The repository already contained unrelated working-tree modifications; they are
preserved in this review archive.

## 3. Adapter architecture

The adapter reads condition inputs from a configurable setup ZIP, validates
that evaluation/ground-truth fields are absent, and exposes a condition-scoped
model context. It also provides a representation-only translation into the
existing generator's structured-evidence record shape. It does not call the
generator or an LLM.

The runner defaults to preparation-only manifest output. `--execute` is
explicitly rejected.

## 4. E0/E1/E2/E3 data flow

- E0: `case_id`, `claim_id`, and `claim_text` only.
- E1: E0 fields plus the claim's `repository_evidence`.
- E2: E1 fields plus case-level `external_evidence` (dependency, license, and
  patent-search data).
- E3: populated E3 claims would carry repository, external, grounding, graph,
  reasoning, and provenance artifacts. The supplied E3 file is schema-only.

For schema-only E3, E0 claims are used only to enumerate the 20 benchmark
claims. Each item is marked `enumeration_only=True`, and conversion to a
generator-facing record raises an error. Therefore E3 cannot run using E0
inputs.

## 5. Question-generator integration status

The actual generator accepts either `structured_evidence.json` records or
`hop_chains.json`, then builds prompts internally. The adapter now constructs a
structured-evidence-shaped record for populated E0/E1/E2 inputs without
modifying `src/generation/question_gen.py`. E3 translation remains blocked
until real E3 ChainCheck artifacts exist. No generation was performed.

## 6. Frozen-v3 integrity

Frozen v3 files changed: **NO**. No frozen-v3 source file exists in the current
checkout, so there was no local file to modify or hash before/after. The
reference archive contains `src/grounding/claim_to_code_grounding.py` with
SHA-256:

`e0be6a06f3d1732f9c9dd9889dd47646e24c89df4dbf3a9bcf35e52fce81d56e`

This is an archive verification, not a claim that the frozen implementation is
installed in the current source tree.

## 7. Test results

- Existing tests: **33/33 passed**
- New adapter tests: **5/5 passed**
- Total repository suite: **38/38 passed**

## 8. Remaining blockers before real experiments

- Install or otherwise explicitly provision the frozen v3 implementation into
  the runtime repository without changing it.
- Populate E3 artifacts by running the pinned production grounding/KG/reasoning
  stages under the approved experimental protocol.
- Decide and record currently `NOT_SET` model, embedding, threshold, and
  evaluation configuration values.
- Implement the later execution layer and raw prompt/output artifact writer;
  this review only validates preparation and boundaries.

## 9. Experiment execution confirmation

No Ollama or Anthropic calls were made. No research questions, final metrics,
or experiment results were generated.

## Final infrastructure update

The separate generation layer is now implemented in
`src/eval/experiment_generation.py`. It uses one neutral system prompt for all
conditions, condition-specific factual contexts, structural leakage checks,
exact prompt persistence, normalized results, an offline mock provider, and
explicit `FAILED` results without template fallback.

`src/eval/experiment_runner.py` now exposes `prepare`, `validate`, `dry-run`,
and disabled `execute` subcommands. The mock end-to-end test processed 20 units
for each of E0, E1, and E2, with identical canonical claim ordering. E3 was
blocked as expected.

Final test results:

- Existing tests: **33/33 passed**
- New adapter/generation tests: **10/10 passed**
- Total: **43/43 passed**

Production-file integrity note: `src/generation/question_gen.py` was not
modified by this implementation. It already had an unrelated pre-existing
working-tree diff before this task; its current SHA-256 is
`f9a09e1c108556789596f966f9a85272e56f277d8d783aad29592b76a25396e6`, while
the HEAD version is different. The new code does not import its generation
functions for experimental generation.

## Final safety cleanup

- Removed the misleading `ExperimentItem.generator_record()` method; E0/E1/E2
  are never converted into fake ChainCheck records.
- Question validation now requires exactly one question mark, rejects empty and
  list output, and allows no more than three sentences with common abbreviation
  protection (`e.g.`, `i.e.`, `etc.`, and similar forms).
- Removed the unused generation retry parameter; no retry policy was added.
- Mock dry-run verification: E0 **20**, E1 **20**, E2 **20** successful units;
  canonical claim ordering was identical across all three. E3 remained blocked.

Final status:

- Existing tests: **33/33 passed**
- New experiment tests: **10/10 passed**
- Total: **43/43 passed**
- Real LLM experiments run: **NO**
- Production question generator modified: **NO**
- E3 artifacts available: **NO**
- Experiment generation infrastructure status: **READY FOR FINAL CONFIGURATION REVIEW**

## Frozen v3 provisioning and final configuration

- Frozen v3 provisioned: **YES** at `src/grounding/claim_to_code_grounding.py`.
- SHA verified: **YES**.
- Expected and actual SHA-256:
  `e0be6a06f3d1732f9c9dd9889dd47646e24c89df4dbf3a9bcf35e52fce81d56e`.
- A compatibility boundary in `src/grounding/__init__.py` registers edge-name
  aliases expected by the byte-frozen module; the frozen file itself is
  unchanged.
- Configuration is locked to Ollama, `qwen2.5-coder:latest`, model ID
  `dae161e27b0e`, temperature `0`, max tokens `512`, 20 claims, and one
  question per claim. The request payload builder explicitly maps temperature
  and `num_predict` without sending a request.
- The active graph default is deterministic local hashing embeddings with
  dimension 384; sentence-transformers `all-MiniLM-L6-v2` is opt-in. Recorded
  thresholds are knowledge-fusion `0.40` and path-reasoner chain `0.45`;
  maximum reasoning hops is `3`.
- Real LLM experiments run: **NO**.
- E3 artifacts generated: **NO**.
- Research metrics generated: **NO**.
