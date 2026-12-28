# Artifact inventory

## Canonical source and evidence

| Path | Role | Preservation rule |
|---|---|---|
| demo/snapshots/halcyon | Stored presentation replay | Preserve bytes and unavailable states |
| config/frozen_artifacts.json | Historical v3 method checksum | Do not change to bypass failures |
| config/repository_manifest.json | Historical repository identities | Keep separate from newer acquisition manifests |
| research/public_pilot_v2 | Six-claim public feasibility pilot | Preserve prompts, raw outputs and failures |
| research/study_v3 | Three-project exploratory transfer | Preserve 71/72 result and strict audit failure |
| research/evidence_contract_v4 | Matched-context follow-up | Preserve separate experiment identity |
| research/heldout_v5 | Frozen 34-project transfer evaluation | Preserve selection, code snapshots, 102 attempts and failures |
| research/reliability_v6 | Post-hoc gates, synthetic cases and changes | Distinguish development runs from final run_003 |
| research/reliability_v6/methods/run_003 | Exact pre-format method bytes | Matches the method hash recorded by run_003 |
| paper | Development manuscript and bibliography | Results must remain consistent with recorded evidence |

Historical grounding v4 is distinct from evidence-contract experiment v4. The v6 gate was developed after v5 results were inspected; its retrospective counts are not held-out effectiveness evidence.

## Missing historical inputs

The original `chaincheck_evaluation_v1.zip`, `chaincheck_experiment_setup_v1.zip`, historical pre-experiment archive, E3 v3/v4 outputs and controlled-experiment outputs are unavailable in this checkout. Root reports describe their earlier state; they are not reproducibility evidence here.

Do not reconstruct those archives under their original names. New experiments have separate identities. Historical tests explicitly skip unavailable inputs by default; strict mode fails.

## Local and generated files

- `data/raw/`: ignored PDFs, patent material and acquired repositories. Exact-commit v5 reacquisition is documented in HELDOUT_EVALUATION.md.
- `data/processed/`: ignored, mutable pipeline outputs.
- `output/pdf/main.pdf`: compiled development manuscript.
- `output/*.zip`, checksums and reviewer-packet directories: local exports, excluded from Git.
- `output/*verification*.json`: generated archive-verification reports.
- `tmp/`: disposable rendered pages and extracted verification copies.
- `.venv/`, caches and bytecode: local dependencies and generated files.

The main research ZIP includes private condition mappings for the owner. Separate question-reviewer ZIPs exclude those mappings. Root source-license notices are copied alongside the held-out evidence; these do not grant a license to the project itself.

Frozen outputs are never overwritten to refresh a deliverable. Select new package and run paths. Older exports remain local; use their checksum and date to identify them.
