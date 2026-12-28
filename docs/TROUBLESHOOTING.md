# Troubleshooting

## Python or dependency errors

Check `python --version` and use the explicit environment executable. Current
research/reliability checks use Python 3.12; the original full-pipeline handover
targeted 3.11. `requirements-dev.txt` includes the lightweight research stack and
formatters, not the full model/document stack. Run `python -m pip check` in the
same environment used to execute commands. Do not install every environment's
requirements together to resolve a model-specific conflict.

## The local page does not open

Start `python web/server.py` from the repository root and use
`http://127.0.0.1:8765/`. Keep the terminal open. If the port is occupied, stop
the previously started instance with Ctrl+C or use that existing instance.
Development verification may have used port 8766; the documented default is
8765. Reload after changing static files. Restart the server after Python changes.

## Evidence UI is empty

The page reads `research/reliability_v6/run_003/validation_report.json` and its
companion benchmark. Check that the reports are included in the checkout or
review archive. Viewing them requires no raw source checkouts. Rebuilding them
does require the exact pinned sources. Follow `RELIABILITY_V6.md` and choose a
fresh output directory. Do not copy a report from a different study into run_003.

## Most questions are blocked

Read each question's reasons and preserved original. Missing citations,
unresolved identifiers, exact-span mismatches and format failures are deliberate
blocks. The rule is conservative. REVIEW_REQUIRED does not mean verified, and
high blocking rates do not establish improved usefulness. Correct the source
acquisition or revise the method in a separately identified experiment; never
silently repair frozen raw outputs.

## A study reports FAIL although the model responded

Request completion, valid question format and artifact provenance are separate.
V5 has three evidence-removal responses with doubled question marks; its strict
full audit correctly fails. All 68 primary-comparison outputs still have valid
format/provenance. A resolved citation can also contain an unsupported premise.
See the preserved failure records and study results before interpreting a score.

## Tests skip or strict checks fail

Default skips identify missing historical archives and repositories. They are
not passed research checks. `--require-research-artifacts` turns their absence
into failures. New local studies do not reconstruct missing historical evidence.
The publication-readiness command also intentionally exits nonzero while
independent labels, ratings and owner decisions remain pending.

## Ollama or embedding model unavailable

Confirm the daemon is reachable and the exact selected model is installed.
Study runners check the recorded model digest and do not substitute another
model. MiniLM preparation requires the declared embedding revision. Downloads
and source acquisition require network access. Plain replay, recorded evidence
inspection and archive-integrity checks do not need live model access.

## Frozen hash mismatch

Do not update the recorded checksum to make the check pass. Compare the active
file to its study snapshot and restore the correct method or create a new study
identity. Formatting is restricted to the maintenance allowlist for this reason.
The exact pre-format v6 method is preserved under
`research/reliability_v6/methods/run_003/reliability_v6.py`.

## Output directory already exists

This protects prior results. Select a new run, acquisition, reviewer-packet,
archive or extraction path. Existing output is not automatically overwritten.
Generated exports are ignored by Git but remain local until deliberately removed.

## Reviewer CSV is rejected

Use the original anonymous IDs and complete every requested dimension with an
integer 1-5. Do not remove difficult items, duplicate rows, or fill scores with
model judgments. Each reviewer must submit their own completed file. Review
source/path labels independently using the pinned source dossiers.
