# Ready-to-use independent review handoff

The automated work can prepare evidence and check integrity, but it cannot supply
independent judgments. The reviewer packets remove the setup work from that step.

## Question reviewers

The three ZIPs under `output/reviewer_packets_20261122_final/` are individually
assigned materials. Give one `question_reviewer_XX.zip` to each reviewer after
the research owner confirms participation arrangements. No messages were sent.
Each ZIP contains:

- `START_HERE.html`: offline index of all 34 claim dossiers.
- `sources/`: full configured production-source and supporting-file scope, with
  exact pinned commit, source SHA-256, line numbers and original source links.
- `questions.csv`: that reviewer's randomized 68-item primary-comparison form.
- `RUBRIC.md`: the rating definitions, without the private condition mapping.
- `reviewer_information.csv`: blank identity, expertise and conflict fields.
- `LICENSES/`: copied root license notices from the public source projects.

The 1,380 original source files were byte-checked against the study's pinned
manifest before dossier construction. HTML escapes source text and disallows
active resources. Code is displayed, not executed. All reviewer judgment fields
remain blank. Private condition mappings are absent from these ZIPs. Questions
may still reveal evidence availability through their wording; anonymity is not
a guarantee of perfect blinding.

Ask reviewers to open START_HERE locally, inspect the same case dossier for both
questions about that claim, and return their completed CSV and reviewer metadata.
They should work independently. Do not send the full research ZIP or the private
mapping to question raters before review.

## Source and path reviewers

`source_and_path_review.zip` contains the same source dossiers plus the blank
34-claim support form and 33-path semantic-necessity form. Review these before
inspecting generated questions. A support label requires actual source evidence;
an import can be genuine yet irrelevant or unnecessary to the capability claim.
This packet does not include generated questions or the condition mapping.

The local research owner retains the original mappings under
`research/heldout_v5/human_evaluation_primary/researcher_only/`. Completed CSVs
can be analyzed using the commands in `research/heldout_v5/RESULTS.md`. The
tooling rejects missing/invalid primary ratings instead of silently dropping rows.

## Archive reproduction check

`scripts/research_handoff.py verify-archive` verifies each archive entry against
the package manifest, rejects path traversal, extracts to a new directory, and
runs frozen-method/run checks and 22 focused study/replay/reliability tests from that copy.
It uses an isolated Python invocation that cannot import project source from the
working checkout. The existing installed Python dependencies are reused. This
is an extracted-artifact check, not a fresh dependency installation or a clean
Git-clone test. The command records stdout, stderr and exit codes without
converting failed checks to passes.

```powershell
.venv/Scripts/python.exe scripts/research_handoff.py verify-archive --archive output/chaincheck_handoff_20261122.zip --extracted tmp/release_verification_001 --output output/release_verification_001.json
```

Choose new paths for future extractions; existing reports and directories are
never overwritten. The research ZIP includes private mappings for the owner;
the separate reviewer ZIPs deliberately exclude them. No files were published.
