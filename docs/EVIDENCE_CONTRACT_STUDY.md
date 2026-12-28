# Evidence-contract study v4

This exploratory follow-up asks whether explicitly displaying observed import
relationships changes due-diligence questions beyond providing the identical
source excerpts. Its potential contribution is an uncertainty-aware evidence
contract and a controlled evaluation of its usefulness. Novelty and effectiveness
are not established by the implementation alone.

## Implemented method

`src/eval/evidence_contract.py` consumes the checksum-verified, frozen v3 retrieval
selections. It emits exact source spans, immutable URLs, source hashes and stable
content-derived citation IDs. A graph contract distinguishes a claim's retrieval
hypothesis from an observed local import. It refuses graph endpoints or proof
snippets absent from the prompt context. Neither relation certifies claim truth.

The experiment freezes all prompts before generation, uses the pinned local
model digest, preserves raw failures, and performs no retries or replacements.
Historical v3/v4 grounding implementations and prior generation artifacts remain
separate. This v4 experiment is not the historical grounding-v4 experiment.

## Conditions

| Condition | Evidence | Relations |
|---|---|---|
| MATCHED_EVIDENCE | Graph-selected excerpts | Empty |
| EXPLICIT_GRAPH | Identical excerpts, IDs and order | Retrieval hypothesis and observed-import proof |
| REMOVE_IMPORTING_FILE | Same selection minus every importing-file excerpt | Empty |

The first pair isolates explicit relationship presentation from excerpt selection.
Graph metadata adds tokens. Removal also changes evidence volume and cannot
isolate an edge's causal effect. Four no-path claims have identical prompts across
all three conditions; analyze these separately from eight path-bearing claims.
Only independently reviewed paths can support a semantic multi-hop claim.

## Reproduce

Run from the repository root with the existing study environment and exact
`qwen2.5:14b` digest specified in the protocol. Choose fresh output paths:

```powershell
.venv/Scripts/python.exe -m src.eval.evidence_contract prepare --parent research/study_v3/prepared_001 --output research/evidence_contract_v4/prepared_002
.venv/Scripts/python.exe -m src.eval.evidence_contract run --prepared research/evidence_contract_v4/prepared_002 --output research/evidence_contract_v4/run_002
.venv/Scripts/python.exe -m src.eval.evidence_contract diagnostics --output research/evidence_contract_v4/run_002
```

The prepared manifest checksums cover the prompts, sources manifest, selection,
protocol, benchmark and saved method code. A run never overwrites an existing
directory. Citation resolution checks identity only, not semantic support.

## Independent evaluation

After a run passes integrity checks, create three randomized reviewer forms:

```powershell
.venv/Scripts/python.exe -m src.eval.human_analysis package --run research/evidence_contract_v4/run_001 --benchmark research/evidence_contract_v4/run_001/config/benchmark.json --output research/evidence_contract_v4/human_evaluation
```

Use the shared source dossier for every condition. Keep `researcher_only` private.
The source/chain review forms in `research/study_v3/guide_forms` apply to the reused
claims and paths. Review source support and semantic necessity before inspecting
model outputs. Reviewers must supply actual judgments and identities; do not fill
these forms with model ratings. See `RESEARCH_PROTOCOL.md` for the rating rubric.

Analyze usefulness as the declared primary outcome with paired repository-clustered
comparisons. Three purposively selected clusters provide weak inference. Separate
path/no-path results, disclose all missing generations and avoid post-hoc exclusion
of low-quality questions. A failed integrity run is retained for error analysis;
it must not silently become a complete-case quality study.

## Publication boundary

The software and review package support a systems or exploratory evaluation
manuscript. Submission still requires independent source/chain labels, completed
ratings, an adequately justified evaluation sample, author and ownership decisions,
data/model terms review and venue-specific manuscript review. The current
three-repository follow-up cannot replace a new held-out evaluation. A broader
related-work review is also required before a priority or first-system claim.
