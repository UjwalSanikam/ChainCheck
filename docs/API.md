# Local API reference

Base URL: `http://127.0.0.1:8765`. Start with `python web/server.py`.
The API is unauthenticated and intended for trusted local use. JSON endpoints
return JSON; pages and static assets return HTML/CSS/JavaScript.

## Read-only routes

| Method and path | Response |
|---|---|
| GET / | Presentation replay page |
| GET /developer | Pipeline operations page |
| GET /evidence | Reliability v6 inspection and structured claim verification page |
| GET /api/demo | Stored Halcyon presentation payload |
| GET /api/demo/completeness | Snapshot availability checks |
| GET /api/demo/artifact?name=KEY | Allowlisted replay artifact; unknown key returns 404 |
| GET /api/project | Runtime, default input paths and processed-artifact summary |
| GET /api/job | Legacy pipeline job state and recent logs |
| GET /api/live/status | Explicit live job state, result or error |
| GET /api/artifact?name=KEY | Allowlisted processed artifact; unknown key returns 404 |
| GET /api/questions | Current processed questions, fallback questions and risks |
| GET /api/reliability | Recorded v6 validation report |
| GET /api/reliability/benchmark | Recorded synthetic cases and desired/observed statuses |
| GET /api/reliability/changes | Recorded pinned-commit comparison |

The v6 GET routes read `research/reliability_v6/run_003` and `change_tracking`.
Missing benchmark/change files yield an empty object; the evidence UI shows
unavailable states. No GET route starts a model request. Static paths outside
`web/static` are rejected.

## Validate a question

`POST /api/reliability/validate` accepts:

```json
{
  "packet": {"unverified_claim": "A capability to investigate", "evidence": [], "relations": []},
  "question": "What evidence supports this claim?",
  "sources": {}
}
```

For each evidence item supply `id`, `path`, `line_start`, `line_end`,
`source_sha256` and the exact `text` excerpt. Optional `source_url` is used by
inspection clients. `sources` maps repository-relative paths to `{ "text":
"full source text" }`. Hashes apply to that text encoded as UTF-8, including
its original newline bytes. Preserve original line endings when constructing
requests. Relations refer to evidence IDs using `from`, `to`, and optional
`proof`; `CLAIM` is the permitted claim-node identifier.

Example from PowerShell:

```powershell
$request = @{packet=@{evidence=@()}; question='What evidence supports this claim?'; sources=@{}} | ConvertTo-Json -Depth 5
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8765/api/reliability/validate -ContentType application/json -Body $request
```

Valid requests return HTTP 200, including these gate outcomes:

| Status | Meaning |
|---|---|
| BLOCKED | Format, citation, source-span or graph-reference checks failed |
| EVIDENCE_REQUEST | No cited production implementation qualifies under the static rule |
| REVIEW_REQUIRED | Structural checks permit review; semantic support remains unverified |

The response includes `original_question`, `display_question`, `errors`,
`unknown_citations`, `observations`, and `semantic_support: NOT_VERIFIED`.
Blocked/insufficient output gets a separately labeled deterministic evidence
request. The original is retained. No model is called and no file is written.
Malformed validation input returns 400. The caller must establish provenance
of supplied source bytes; matching self-supplied hashes is not an authenticity
guarantee. The gate does not prove semantic entailment or detect every false premise.

## Verify a structured claim

Use the form on `/evidence`, or send `POST /api/claims/verify` with this shape:

```json
{
  "repository": ".",
  "claim": {
    "type": "python_function",
    "commit": "<full commit SHA>",
    "path": "pipeline.py",
    "target": "main"
  }
}
```

Omit `repository` to use the ChainCheck checkout. To select another checkout
in the web interface, supply a repository-relative directory under `data/raw`.
Use a canonical file path within the selected checkout. Git reads the pinned
file without changing the working tree, executing repository code or calling a model.

| Type | Expected file | Target and scope |
|---|---|---|
| `python_function` | `.py` | Exact name of a synchronous or asynchronous function directly in the module body. Even a stub counts as a declaration. |
| `project_dependency` | `pyproject.toml` | Exact string entry in `project.dependencies`, including any version constraints and markers. |
| `recorded_test_pass` | UTF-8 JUnit `.xml` | `classname::name` for a unique passing testcase. The result describes the pinned report and its recorded outcome. |

Valid requests return HTTP 200. `VERIFIED` includes the file SHA-256 and the
matched declaration, dependency field/value, or testcase excerpt. `UNRESOLVED`
means the fact could not be established by the supported checks. `EVIDENCE_REQUEST`
means the pinned file could not be read as a regular file within the 5 MB limit.
Malformed requests return 400 and request bodies over 64 KB return 413.
These checks apply to the supplied structured fact. Semantic support for
open-ended questions is evaluated separately by the v6 question gate.

For unattended checks in any local Git checkout, use the CLI from the ChainCheck
directory. It prints the same result as JSON to standard output. Use `status`
to branch on the outcome.

```powershell
$commit = git rev-parse HEAD
.venv/Scripts/python.exe -m src.claim_verification --repository . --commit $commit --path pipeline.py --type python_function --target main
```

## Pipeline execution routes

| Route | Behavior |
|---|---|
| POST /api/run | Starts a legacy pipeline job; 409 if already running |
| POST /api/live/validate | Checks pitch/repository/patent inputs and selected provider/model |
| POST /api/live/run | Starts an explicitly validated live job; 400 on input errors, 409 when busy |

These routes use the existing operations payload, including `pitch`, `repo`,
`patents`, `provider`, `model` and stage/options fields exposed in Developer
Mode. Inspect that UI and `web/server.py` before integrating custom callers.
They may launch processes and write `data/processed/`. Pipeline fallbacks and
v6 gate statuses are separate contracts; the legacy question endpoint does
not automatically apply the v6 gate.

Unknown routes return 404. Replay failures return 503 with an explanation.
