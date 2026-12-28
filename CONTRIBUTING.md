# Contributing and maintenance

## Working environment

Use Python 3.12 for current lightweight development. Install
`requirements-dev.txt`; see [setup](docs/SETUP.md) for separate full-pipeline and
embedding environments. Run commands from the repository root.

```powershell
.venv/Scripts/python.exe scripts/check_maintenance.py
.venv/Scripts/python.exe -m pytest -p no:cacheprovider
.venv/Scripts/python.exe -m pip check
```

`scripts/check_maintenance.py --format` applies Ruff's safe fixes and Black to
the explicit maintained-file list. `pyproject.toml` defines the shared settings.
This is an incremental style baseline, not a claim that all legacy code has
been reformatted or statically analyzed. Add new maintained modules to the list.

## Research files are immutable evidence

- Do not mass-format `src/eval/`, historical grounding modules, research code
  snapshots, raw outputs or demo snapshots. V5 checks the active study source
  against its pre-run checksum list.
- Preserve model outputs, failed generations, source SHAs and independent labels.
  Revised prompts/methods get a new study identity and fresh directories.
- Never update a checksum solely to make an integrity test pass.
- Keep software fixtures, assistant-proposed labels and real independent
  judgments distinguishable. Do not manufacture reviewer data.
- Usefulness, faithfulness and semantic support require independent evaluation;
  format, provenance and citation-ID resolution are operational checks.

V6's exact method bytes referenced by run_003 were saved under
`research/reliability_v6/methods/run_003/` before style cleanup. Formatting was
checked for Python AST equivalence to that recorded module. Historical files
remain the canonical source for reproducing their recorded method hashes.

## Tests and checks

Choose tests that verify meaningful behavior: invalid/missing citations, stale
source bytes, fixed study splits, absence of hidden substitutions, API contracts
and provenance boundaries. External-archive skips must stay explicit. Run
`--require-research-artifacts` only when the historical inputs are available or
when intentionally auditing their absence.

Prefer additive, separately versioned changes to already evaluated methods.
Keep replay read-only and validate untrusted paths before reading files. The
evidence UI renders source text as text, not HTML. Do not expose the local
operations server publicly or commit credentials.

## Documentation and packaging

Update the [documentation index](docs/README.md), setup/API docs and the relevant
study record when behavior changes. Root experiment reports are historical;
do not rewrite their original conclusions to reflect newer experiments.

```powershell
.venv/Scripts/python.exe scripts/package_research.py --output output/review_new.zip
.venv/Scripts/python.exe scripts/research_handoff.py verify-archive --archive output/review_new.zip --extracted tmp/review_new --output output/review_new_verification.json
```

The owner's research package contains private condition mappings. Use the
separate blinded reviewer packets for independent raters. Generated exports,
raw checkouts, caches and virtual environments stay out of Git. Owner approval
of authorship, licensing and submission is separate from passing software checks.
