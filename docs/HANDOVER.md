# Handover

## Start here

Read the root README and [documentation index](README.md). Start `python web/server.py` and open localhost port 8765:

- `/`: read-only Halcyon presentation replay.
- `/evidence`: recorded v6 validation, sources, benchmark and changes.
- `/developer`: operational controls that can execute the legacy pipeline.

Current lightweight development uses Python 3.12; the original full-pipeline handover targeted Python 3.11. See [setup](SETUP.md) before installing the full model stack.

## Preserve

Keep the historical grounding implementations, original replay, pinned commits, source hashes, frozen prompts and raw responses intact. V5's 34-project method and run are checksum-verified. V6's recorded pre-format module is preserved under `research/reliability_v6/methods/run_003/`.

Historical experiment archives are unavailable here. Root-level historical reports must not be treated as reproduced results. Consult [artifact inventory](ARTIFACTS.md).

## What is implemented

The legacy pipeline and replay coexist with independent study runners, reviewer tooling, archive checks and Reliability v6. V6 adds structural citation/source checks, evidence requests, a small synthetic negative benchmark, inspection UI and pinned-commit tracking. Semantic support is never automatically marked verified.

The development manuscript documents the operational studies. Independent source/path judgments, question ratings, authorship, ownership and venue review remain pending. Software checks do not replace those decisions.

## Sharing and release

Use [reviewer handoff](REVIEWER_HANDOFF.md) for blinded packets. Do not give independent question raters the owner's archive or private mapping. No messages or submissions are sent by the packaging tools.

Use the [release checklist](RELEASE_READINESS.md) and [contributing guide](../CONTRIBUTING.md) for changes. Keep generated exports, raw repositories and caches out of Git.

The root helpers `append_halcyon_gt.py` and `tag_vaultchain_gt.py` mutate historical ground-truth data; they are not application entry points. `dashboard.py` is a preserved legacy Streamlit interface and needs its optional environment. The current operational UI is `/developer`.
