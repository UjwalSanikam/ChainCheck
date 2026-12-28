# ChainCheck

ChainCheck is a research prototype for evidence-grounded technical due-diligence questions. It connects capability claims to repository excerpts and graph relationships while preserving source provenance and uncertainty.

The project includes a legacy 14-stage pipeline, a presentation replay, separately recorded research studies, and Reliability v6 checks. It is not yet validated for autonomous investment, legal or security decisions.

## Run locally

From this repository directory:

~~~powershell
python web/server.py
~~~

| Page | Purpose | Requirements |
|---|---|---|
| [Presentation](http://127.0.0.1:8765/) | Read-only Halcyon replay | Included snapshot; no model |
| [Evidence review](http://127.0.0.1:8765/evidence) | v6 question review and automated checks of specific claims | Included v6 reports, plus a local Git checkout for claim checks |
| [Developer](http://127.0.0.1:8765/developer) | Execute and inspect the pipeline | Raw inputs, relevant dependencies and selected provider |

Python 3.12 is used for current research and reliability checks. The historical pipeline handover targeted Python 3.11. The standard-library web server does not require the full model stack. It binds to localhost; Developer endpoints can execute jobs and write runtime outputs.

The evidence page can verify a top-level Python function declaration, an exact project dependency entry, or a passing result recorded in a JUnit report. Each check reads a pinned Git commit. See the [claim verification API and CLI](docs/API.md#verify-a-structured-claim) for inputs and output statuses.

## Development checks

~~~powershell
python -m venv .venv
.venv/Scripts/python.exe -m pip install -r requirements-dev.txt
.venv/Scripts/python.exe -m pip check
.venv/Scripts/python.exe scripts/check_maintenance.py
.venv/Scripts/python.exe -m pytest -p no:cacheprovider
~~~

Use `scripts/check_maintenance.py --format` to format the maintained surface. Frozen study modules are excluded. Historical tests explicitly skip missing archives; `--require-research-artifacts` makes those omissions fail. A passing software suite does not establish research effectiveness.

## Recorded research

| Study | Scope | Operational result |
|---|---|---|
| Public pilot v2 | 6 claims, 3 projects, 3 conditions | 18/18 format/provenance checks passed |
| Transfer v3 | 12 claims, 3 additional projects, 6 conditions | 71/72 successful; strict audit fails |
| Evidence contracts v4 | Same 12 claims, 3 matched-context conditions | 36/36 successful; one unresolved citation |
| Repository-held-out v5 | 34 additional Python projects, 3 conditions | 68/68 primary outputs valid; 31/34 removal outputs valid |
| Reliability v6 | Retrospective v5 checks plus synthetic cases | 73 blocked, 15 evidence requests, 14 eligible for review |

These are operational observations, not usefulness, faithfulness or semantic multi-hop scores. V6 was developed after inspecting v5 outputs; it is not a new held-out effectiveness result. Seven synthetic cases expose two semantic misses. Independent quality judgments remain pending.

The current paper uses a fully automated evaluation of the implemented checks. The structured verifier matched all 36 authored Git cases and retained identical results in all 33 working-tree mutation checks. The evaluation also reports condition-level citation and gate counts for all 102 archived question records. [Reproduce the evaluation](docs/AUTOMATED_EVALUATION.md).

The original historical experiment ZIPs are unavailable. Do not reconstruct them under old names or substitute new studies for them.

## Code map

~~~text
pipeline.py                 Legacy 14-stage orchestrator
src/extractors/              Document, repository, patent and license extraction
src/graph/                  Graph construction and fusion
src/reasoning/              Path reasoning and contradiction detection
src/generation/             Legacy question generation
src/grounding/              Preserved historical grounding methods
src/eval/                   Study methods and evaluation utilities
src/reliability_v6.py        Citation/source checks, evidence requests, Git snapshots
web/                        Local server and three interfaces
scripts/                    Study, review, packaging and maintenance commands
research/                   Protocols, frozen sources, results and blank forms
tests/                      Offline and archive-dependent checks
paper/                      Development manuscript and bibliography
docs/                       Operating and research documentation
~~~

Start with the [documentation index](docs/README.md). See [setup](docs/SETUP.md), [architecture](docs/ARCHITECTURE.md), [API](docs/API.md), [Reliability v6](docs/RELIABILITY_V6.md), [held-out evaluation](docs/HELDOUT_EVALUATION.md), and [contributing](CONTRIBUTING.md).

Authorship, ownership, redistribution terms and venue decisions remain with the owner and supervisor. No project-wide license grant is implied. Public-source license notices accompany the evidence.
