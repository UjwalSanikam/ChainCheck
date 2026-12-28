# Setup and operation

Run commands from the repository root, `MULTI_HOP_VC`. Examples use PowerShell. On Linux/macOS replace `.venv/Scripts/python.exe` with `.venv/bin/python`; activation is optional.

## Choose an environment

| Use | Python | Dependencies | External inputs |
|---|---|---|---|
| Replay and recorded evidence UI | 3.12 recommended | Standard library | Included snapshot/reports |
| Offline research checks | 3.12 | requirements-research.txt | Historical checks skip missing archives |
| Formatting and lint | 3.12 | requirements-dev.txt | None |
| MiniLM retrieval study | 3.12 | requirements-study.txt | Pinned model and source checkouts |
| Legacy full pipeline | Handover target: 3.11 | requirements.txt and selected models | Pitch, repository and patent inputs |

Research files pin direct dependencies, not a universal platform lockfile. Per-study Windows environment records are under `research/`. Use a separate environment for the legacy full model stack if dependencies conflict.

## Local application

~~~powershell
python web/server.py
~~~

Open `http://127.0.0.1:8765/`, `/evidence`, or `/developer`. Replay and evidence inspection do not invoke models or execute the pipeline. The v6 UI reads `research/reliability_v6/run_003` and its recorded change comparison.

Raw source checkouts are not needed to inspect recorded excerpts. They are needed to revalidate source bytes or build offline reviewer dossiers. Stop the server with Ctrl+C. Keep the localhost bind: operational endpoints are unauthenticated.

## Development and tests

~~~powershell
python -m venv .venv
.venv/Scripts/python.exe -m pip install -r requirements-dev.txt
.venv/Scripts/python.exe -m pip check
.venv/Scripts/python.exe scripts/check_maintenance.py
.venv/Scripts/python.exe -m pytest -p no:cacheprovider
~~~

Use `scripts/check_maintenance.py --format` for safe lint fixes and formatting. Historical source snapshots and study methods are deliberately excluded.

~~~powershell
.venv/Scripts/python.exe -m pytest --require-research-artifacts -p no:cacheprovider
~~~

Strict historical verification is expected to fail while its named archives/checkouts are absent. It does not fetch or fabricate them. Software tests do not make new model requests.

## Full pipeline

Install `requirements.txt` in the selected full-pipeline environment. Supply actual paths; example raw paths can be absent because inputs are ignored.

~~~powershell
python pipeline.py --pitch path/to/pitch.pdf --repo path/to/repository --patents path/to/patents --dry-run
~~~

For Ollama generation, replace `--dry-run` with `--provider ollama --model <installed-model-tag>`. The daemon and selected model must already be available. Anthropic credentials belong in the environment as `ANTHROPIC_API_KEY`, never in source or logs.

Default runtime outputs go to `data/processed/`. Pipeline fallbacks are separate from fixed-model study rules; a successful smoke run does not establish study effectiveness.

See [research workflow](RESEARCH_WORKFLOW.md), [held-out evaluation](HELDOUT_EVALUATION.md), [Reliability v6](RELIABILITY_V6.md), and [troubleshooting](TROUBLESHOOTING.md) for the respective commands.
