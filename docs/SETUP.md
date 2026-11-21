# Setup and operation

ChainCheck is supported on Python 3.11 for the current handover. Python 3.9 is
not supported by all transferred annotations and dependencies.

## Replay-only setup

Presentation replay requires Python standard-library support plus these repository paths:

- `web/server.py`
- `web/static/`
- `demo/`
- `demo/snapshots/halcyon/`

Raw PDFs, patents, repository checkouts, processed outputs, Ollama, and Anthropic credentials are not required for replay.

The server binds to `127.0.0.1` by default. Developer endpoints are
unauthenticated and should not be exposed publicly.

Start it with:

```bash
python web/server.py
```

Then open `http://localhost:8765/`.

## Developer / Operations setup

Developer Mode is at `http://localhost:8765/developer`. It may execute the pipeline and requires the relevant raw inputs under `data/raw/`, installed dependencies from `requirements.txt`, and the selected model provider when Stage 11 is enabled.

Ollama requires a reachable local daemon and an explicitly installed model. Anthropic requires credentials supplied through the environment; credential values must not be committed or printed.

## Tests

```bash
PYTHONDONTWRITEBYTECODE=1 python -m pytest -p no:cacheprovider
```

Pipeline execution writes runtime outputs and is not a read-only test.

The full pipeline also requires raw pitch-deck, repository, and patent inputs
under `data/raw/`, plus Ollama or Anthropic configuration when the selected
stage uses a model provider.
