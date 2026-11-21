# ChainCheck handover

The default handover entry point is `/`, the read-only Presentation Mode. It replays the Halcyon snapshot and does not run the pipeline.

Open `/developer` directly for Developer / Operations Mode. It is not linked from Presentation Mode. Developer Mode preserves runtime diagnostics, input paths, stage controls, thresholds, provider/model settings, dry-run, job monitoring, logs, exit status, and the artifact browser. It may execute the pipeline and write `data/processed/`.

Preserve the frozen v3 grounding implementation and its configured SHA-256. Do not modify E3 v3, E3 v4, controlled-experiment outputs, the original Halcyon snapshot, or pinned repository SHAs without reopening the research protocol.

Raw documents, raw repository checkouts, and ignored processed outputs are external/local inputs. Use `config/repository_manifest.json` to obtain the pinned repository commits.

Research artifact generations remain separate: E3 v3, E3 v4, controlled
experiment v1, the evaluation ZIP, the experiment setup ZIP, and the
pre-experiment ZIP are preserved through an external immutable archive. Obtain
them from the approved archive location and verify the accompanying SHA-256
manifest before evaluation work. No archive URL is embedded here until one is
approved.

`append_halcyon_gt.py` rewrites `eval/ground_truth.json` after appending
entries. `tag_vaultchain_gt.py` rewrites every `startup_id` in that file. Use a
backup or disposable copy; neither helper is needed for replay.

`dashboard.py` is the preserved Streamlit dashboard for inspecting processed
pipeline outputs. `/developer` is the current local operational dashboard;
these interfaces should not be conflated.
