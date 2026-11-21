# ChainCheck architecture

ChainCheck has a 14-stage research pipeline in `pipeline.py`. The stages parse pitch claims, repository dependencies/imports, patents, and licenses; fuse them into graphs; resolve entities; reason over paths; detect contradictions; score risk; generate questions; build an audit trail; and evaluate outputs.

The web layer has two intentionally separate interfaces:

- `/` — Presentation Mode. Read-only replay of `demo/snapshots/halcyon/` through `/api/demo`, `/api/demo/completeness`, and `/api/demo/artifact`.
- `/developer` — Developer / Operations Mode. Uses the existing operational endpoints and may execute `pipeline.py` through `/api/run`.

Presentation Mode does not invoke pipeline execution endpoints. Developer Mode can write runtime outputs under `data/processed/`.

Frozen v3 grounding is implemented in `src/grounding/claim_to_code_grounding.py`. v4 grounding is separate and is used by the E3 v4 research artifacts.
