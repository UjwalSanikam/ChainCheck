# Post-run execution-code inventory

This inventory was created after the run on 2026-11-22. It is not a pre-run
execution attestation. The original prepared/run directories are unchanged.

The parent prepared v3 archive's saved `expanded_study.py` is preserved inside
the v4 prepared directory. The locally executed runner differed in exactly one
line: citation extraction accepts `[E[A-Za-z0-9_-]+]` instead of `[E\d+]`, to
recognize the new content-derived evidence IDs. The adjacent copy records that
runner. Prompt construction and provider generation settings are unaffected by
this diagnostic-only change. The diff was inspected after the run.

The frozen `code/src/eval/evidence_contract.py` records the initial v4 method.
The current source subsequently expands future code snapshots and propagates
integrity failure through CLI exit status. Future preparations snapshot the
current runner and dependencies. Do not represent this post-run inventory as
having been frozen before generation.
