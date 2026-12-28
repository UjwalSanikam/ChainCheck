# Architecture

## Local interfaces

The standard-library server in `web/server.py` serves three interfaces.

| Route | Data | Side effects |
|---|---|---|
| / | demo/snapshots/halcyon through demo/artifact_adapter.py | Read-only replay |
| /evidence | Recorded Reliability v6 reports | Read-only inspection |
| /developer | Runtime diagnostics and data/processed | Can launch pipeline jobs |

Presentation never calls execution endpoints. Evidence review displays a gate's question and exposes the original under an audit disclosure, with source lines and relationships. It does not regenerate questions or establish semantic truth.

## Legacy pipeline

`pipeline.py` orchestrates 14 stages across extractors, graph fusion, entity resolution, path reasoning, contradiction detection, risk scoring, generation, auditing and evaluation. Runtime outputs are under `data/processed/`.

Optional model and document dependencies belong to this path. Its fallback behavior differs from study runners. Exit code zero is not evidence of accurate investment, legal or security conclusions.

## Research execution

`src/eval/` contains preparation, generation, integrity and annotation tooling. Each experiment has a separate identity:

1. Freeze selection, method, source scope and generation settings.
2. Acquire immutable sources and record commits and hashes.
3. Retrieve spans without truth labels or oracle target-file hints.
4. Freeze all prompts before generation.
5. Preserve raw responses, failures, normalization, timestamps and prompt hashes.
6. Audit operational integrity and collect independent judgments separately.

V5 checks active study files against its snapshot. These files are excluded from general formatting. Historical grounding v3/v4 in `src/grounding/` are separate from later evidence-contract studies.

## Reliability v6

The additive `src/reliability_v6.py` module follows this flow:

~~~text
Question + packet + source bytes
  -> format, citation, exact-span and graph-reference checks
  -> conservative Python implementation observation
  -> BLOCKED | EVIDENCE_REQUEST | REVIEW_REQUIRED
  -> original retained + separately labeled display question
~~~

REVIEW_REQUIRED is not semantic verification. The AST rule cannot establish that a function fulfills a claim. Retrospective v6 checks on v5 responses do not constitute held-out effectiveness evidence for v6.

Pinned Git snapshots track explicitly configured evidence files and claims. Comparisons flag changes for renewed review without changing checkouts or executing downloaded code.

## Storage boundaries

- `research/`: protocols, frozen methods, recorded outputs and blank forms.
- `data/raw/`: ignored local inputs and acquired repositories.
- `data/processed/`: ignored mutable pipeline outputs.
- `output/`: generated PDFs, archives and review packets.
- `tmp/`: disposable renders and extracted verification copies.

The owner's research ZIP includes private mappings; separate reviewer ZIPs exclude them. See [API](API.md), [artifact inventory](ARTIFACTS.md) and [contributing](../CONTRIBUTING.md).
