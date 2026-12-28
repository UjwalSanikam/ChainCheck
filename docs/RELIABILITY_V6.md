# Reliability v6: five implemented additions

The new module `src/reliability_v6.py` is additive. Historical prompts, responses,
grounding implementations and completed studies are unchanged. The legacy replay
and pipeline remain available; the new validation behavior is explicit in the
v6 evidence-review mode and API. It is not silently applied to old study outputs.

## Citation validation before display

The validator checks single-question format, missing and unknown citation IDs,
duplicate evidence identities, source hashes, exact source-line excerpts and
dangling graph references. It handles grouped citations and citations following
the question mark. Invalid output is retained as `original_question`; normal
v6 display uses a clearly identified deterministic request for evidence. No
identifier is silently repaired and no model output is overwritten.

These are structural checks. Resolved citations do not prove that the words of
a question are supported by the source. The status never becomes VERIFIED.

## Evidence sufficiency and abstention

The current conservative Python AST check asks whether cited source spans
actually contain production function implementation statements. Declaration-only,
comment-only, test-only and pass-stub evidence does not qualify. Missing source
bytes or stale hashes block display. Unparseable or non-Python code is not
promoted to implementation evidence. A lack of support produces an evidence
request, not a claim that the feature is absent or impossible.

The three statuses are BLOCKED, EVIDENCE_REQUEST and REVIEW_REQUIRED. Even a
production implementation remains semantically unverified. Static sufficiency
can miss partial or misleading implementations and can be overly conservative
for module-level implementation, truncated spans and newer syntax.

## Hard-negative benchmark

`scripts/reliability_v6_study.py` constructs seven explicit software fixtures:
declared-but-unused dependency, test-only implementation, comment-only claim,
empty stub, partial implementation, misleading symbol and a positive static
control. Inputs and author-proposed desired behaviors are exported. The gate
does not receive the expected status as input. Five of seven match the desired
behavior; the partial and misleading implementations still require human review
instead of abstaining. These are recorded misses, not independent benchmark
accuracy or proof of semantic detection.

The same script retrospectively applies the gate to the 102 preserved held-out
responses. The final `run_003` records 73 blocked, 15 evidence requests and 14 items eligible
for review. These are operational filtering counts, not precision, usefulness or
hallucination-reduction measurements. `run_001` is preserved as a superseded
development check whose format rule incorrectly rejected trailing citations.
`run_002` preserves the corrected gate before subsequent Git-snapshot error
handling was tightened; `run_003` records the final module checksum and the same
filtering counts. The v6 method was developed after inspecting v5 outputs; it needs a fresh future
evaluation before any held-out v6 effectiveness claim.

## Evidence inspection interface

Start the existing local server and open `/evidence`:

```powershell
.venv/Scripts/python.exe web/server.py
```

The read-only page filters by repository and validation status, shows the
displayable question, and provides expandable original output, cited source
lines, hashes, pinned source links and explicit graph relationships. It also
shows benchmark misses and the recorded commit comparison. Developer Mode links
to this page. Source text is inserted with `textContent`, never as executable
HTML. The server rejects static-file paths outside the static directory.

`POST /api/reliability/validate` accepts `{packet, question, sources}` where
`sources` maps each path to `{text}`. It returns the gate result without calling
a model, writing files or accessing arbitrary server filesystem paths. This
API validates the supplied bytes; callers must establish their provenance.
The default local-only server remains intended for trusted local use.

## Repository change tracking

Snapshots read pinned Git objects, not the mutable working tree. The CLI accepts
full commit SHAs, rejects traversal and symlink evidence, and detects changed,
added and removed files. A claim-to-file map identifies claims needing renewed
review. Unchanged tracked files do not establish unchanged dependencies or runtime
behavior. The map itself is a configured investigation scope, not a truth label.

The real Packaging demonstration compares commits
`dbddf5b01212e6aa431554f22320832bf3e48d2b` and
`3be01d3d5bb6fa5a9f6d7bd391e09ff2f3c4f95a`. Two range implementation files
changed, while the tracked version/specifier files remained unchanged; the
configured PACKAGING-C01 claim is marked for re-review. No checkout was changed.

```powershell
.venv/Scripts/python.exe scripts/track_evidence_v6.py --repository data/raw/heldout_v5/PACKAGING --before dbddf5b01212e6aa431554f22320832bf3e48d2b --after 3be01d3d5bb6fa5a9f6d7bd391e09ff2f3c4f95a --evidence-map research/reliability_v6/tracked_claims.json --output research/reliability_v6/change_tracking_002
```

To apply validation to the preserved source study in a new directory:

```powershell
.venv/Scripts/python.exe scripts/reliability_v6_study.py --output research/reliability_v6/run_004
```

The interface was checked in a browser for loading, repository filtering,
source-line expansion, benchmark results and the commit-change table. Focused
tests cover invalid citations, grouped/trailing citations, source drift,
abstention, semantic limits, Git snapshots, the validation API and existing
live/replay behavior. The full offline suite passed 116 tests and skipped 27
archive-dependent checks. Original frozen method/run checksums still pass.
Independent human quality evaluation remains separate.
