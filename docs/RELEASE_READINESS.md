# Release checklist

Use this checklist for a new local handoff. It is not automatic publication approval.

## Software and documentation

~~~powershell
.venv/Scripts/python.exe scripts/check_maintenance.py
.venv/Scripts/python.exe scripts/check_documentation.py
.venv/Scripts/python.exe -m pip check
.venv/Scripts/python.exe -m pytest -p no:cacheprovider
.venv/Scripts/python.exe -m scripts.evaluate_automated
git -c core.whitespace=cr-at-eol diff --check
~~~

Confirm:

- Presentation is read-only; Developer operations and v6 evidence mode remain distinct.
- API/status documentation matches server behavior.
- Maintained code passes scoped formatting/lint and documentation links resolve.
- Frozen v3 bytes, v5 method/run hashes and original snapshots remain unchanged.
- Historical-archive skips are reported explicitly.
- Raw inputs, model caches, environment files, private credentials and generated exports are not staged.
- The selected archive has a checksum and passes extracted-copy verification.

## Package and verify

~~~powershell
.venv/Scripts/python.exe scripts/package_research.py --output output/release_new.zip
.venv/Scripts/python.exe scripts/research_handoff.py verify-archive --archive output/release_new.zip --extracted tmp/release_new --output output/release_new_verification.json
~~~

Use fresh paths. This verifies manifest entries, frozen study files and focused tests using the existing Python environment. It does not claim a clean Git revision or fresh dependency installation. A clean-clone check should be run after the owner selects an actual handover commit.

Archives are owner/supervisor review candidates and contain private condition
mappings. Give blinded reviewers their separate packets. The packager includes
development requirements and formatting configuration, but does not automatically
include a potentially stale `output/pdf/main.pdf`. After compiling and visually
checking the current manuscript, explicitly select it with
`--manuscript-pdf output/pdf/publication_20261129/main.pdf` (or the new run's path).

For a fresh dependency check, create a separate virtual environment under `tmp/`,
install `requirements-dev.txt`, and run the commands above with that interpreter.
Before offline tests, set `CHAINCHECK_USE_TRANSFORMER=0`, `HF_HUB_OFFLINE=1` and
`TRANSFORMERS_OFFLINE=1`. Windows release verification is not evidence that the
Linux CI job has run. Record the resolved environment with `python -m pip freeze`.

## Before scientific submission

The current manuscript reports implementation conformance and operational question outcomes using the [automated evaluation](AUTOMATED_EVALUATION.md). For a venue submission, confirm authorship, affiliations, ownership, source/data/model terms, and the venue's format, anonymity and artifact rules. Claims about question usefulness or semantic correctness would need a separate evaluation.

Report operational counts with their denominators and retain failures. See the [historical research protocol](RESEARCH_PROTOCOL.md), [limitations](KNOWN_LIMITATIONS.md) and [reviewer handoff](REVIEWER_HANDOFF.md) for the separate planned evaluation.

The preserved readiness module predates v5/v6 and still emits a general
confirmatory-evaluation blocker. Consult the v5 results and v6 limitations for
the actual distinction: v5 generation is complete; independent quality analysis
is pending, and v6 requires fresh inputs for a held-out effectiveness claim.
The module remains byte-identical to the v5 frozen source inventory.
Actual authorship, permission and review steps are in
[publication owner actions](PUBLICATION_OWNER_ACTIONS.md).
