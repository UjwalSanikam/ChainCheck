# Artifact inventory

## Replay

`demo/snapshots/halcyon/` is the deterministic Presentation Mode snapshot. The manifest references 13 JSON artifacts plus the manifest itself. The replay reports grounding and multi-hop reasoning as unavailable where the stored artifacts do not provide them.

## Research artifacts

- `experiments/e3_artifacts/`: distinct E3/v3 artifacts across six pinned repositories.
- `experiments/e3_artifacts_v4/`: distinct v4 grounding artifacts across six pinned repositories.
- `experiments/controlled_experiment_v1/`: controlled generation, evaluation, provenance, failures, and human-evaluation package.

The generations must remain separate. Do not silently substitute v4 outputs for frozen v3 results.

## Archives and manifests

- `chaincheck_evaluation_v1.zip`: frozen evaluation/source package.
- `chaincheck_experiment_setup_v1.zip`: controlled experiment inputs.
- `chaincheck_pre_experiment_final.zip`: historical/pre-experiment package.
- `config/frozen_artifacts.json`: frozen v3 checksum.
- `config/repository_manifest.json`: pinned repository URLs and SHAs.

Raw PDFs, patent text, repository checkouts, and `data/processed/` are ignored runtime/input data and require separate handling.
