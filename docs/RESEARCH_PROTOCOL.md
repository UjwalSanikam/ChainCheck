# ChainCheck prospective research protocol

Protocol version: 2. Status: exploratory development protocol, not externally
preregistered. Historical handover commit: `f207f77add0d22253414b41aa83b8d96fdbc586b`.

## Evidence boundary

The original setup ZIP, frozen E3 outputs, controlled generation outputs and
completed human annotations are unavailable to the current project owner.
Reports about those outputs are historical claims, not reproduced results.
Do not reconstruct those archives under their old names or substitute new
outputs for them. Preserve v3/v4 implementations, snapshot, pinned SHAs and
historical outputs. Any new experiment has a new identity and output directory.

## Research question and intended contribution

Does claim-linked, auditable repository evidence improve the faithfulness and
usefulness of technical due-diligence questions beyond matched retrieval?
The potential contribution is the task, evidence/uncertainty representation,
and measured utility. A graph traversal alone is not a novel reasoning method.
Do not claim validated investment outcomes, security verification or legal
conclusions from static dependencies and textual similarity.

## Public pilot v2: feasibility, not the main study

This pilot has six purposively selected capability claims from public READMEs
for Cosign, Ory Hydra and Weaviate. These are established open-source projects,
not a representative sample of startup pitch decks. Each README and `go.mod`
is acquired at the handover's exact repository commit and independently hashed.
The claim paraphrases and short exact source excerpts are in
`research/public_pilot_v2/benchmark.json`. The source-byte manifest is separate.

Conditions are P0 (claim only), P1 (claim plus manually selected documentation
excerpt), and P2 (P1 plus the first 12,000 characters of the pinned `go.mod`).
Manual selection is an oracle-like source choice, not evidence of retrieval
performance. No source code is executed or implementation claim verified.
This pilot does not evaluate the graph, patents, licensing, claim extraction,
multi-hop reasoning or the complete application pipeline.

Use the existing local `qwen2.5:14b` model, recording its full Ollama digest.
This is a different model from the historical `qwen2.5-coder:latest` run.
Temperature 0, seed 20261121, context 8192, generation limit 256 tokens,
one question per claim, no retries and no template replacement. Freeze all 18
prompts before the first generation. Preserve failed and truncated responses.
Record every raw response, normalized question, prompt hash and timing.
Freeze the system prompt, source hashes and runner hash. Do not tune these
parameters after examining pilot questions and call the rerun the same study.

Outcomes are successful request rate, question-format validity and verified
provenance coverage. These are operational outcomes. Human quality outcomes
remain pending until qualified independent reviewers complete the forms.
Do not infer a quality improvement from different question wording.

## Main study to prepare after feasibility

1. Define repository-independent inclusion criteria for technical claims and
   collect prospective source documents with permission and immutable sources.
2. Split development and held-out evaluation by repository. Develop any concept
   registry and thresholds only on development repositories. Remove supplied
   target-file hints from the main retrieval/grounding evaluation; report an
   oracle-file condition separately if useful.
3. Independently annotate claim-to-file relations, the relevant source spans,
   unsupported claims and uncertainty. Include hard negatives where a library
   is declared but unused, appears in tests only, or only partially supports a
   broad capability claim. Adjudicate disagreements without model outputs.
4. Use matched claim-only, lexical retrieval, embedding retrieval, evidence-only
   and full graph conditions with the same generator and explicit context
   budgets. Distinguish grounding and graph-path ablations. Preserve the
   historical E0/E1/E2/E3 results only if their archives become available.
5. Record extraction, retrieval and grounding precision/recall separately from
   graph-path existence and semantic chain validity. A path is multi-hop only
   when at least two evidenced relations are necessary; similarity links alone
   cannot establish its logical validity.
6. Add counterfactual evidence-removal controls to test whether the generated
   question actually depends on the intermediate evidence. Report results by
   language and repository, along with failures, abstentions, latency and cost.
7. Determine evaluation size from a declared minimum useful effect and pilot
   variance before collecting the held-out outcome labels. Twenty repeated
   claims across five conditions do not provide 100 independent observations.

## Human evaluation

Recruit at least three independent reviewers with relevant technical experience.
Record expertise, conflicts, instructions, consent and compensation where
applicable. Obtain the institution's determination about review requirements
before enrolling people; do not assume an approval requirement or exemption.
No assistant-generated ratings may be represented as human annotations.

All conditions for a claim must be judged against the same independent review
dossier, not against each condition's different prompt evidence. Hide condition
names, model confidence, grounding labels and researcher mappings. Anonymous IDs
must not encode condition ranges. Randomize each reviewer's order; reviewers
should work independently and avoid discussing items before submission.

Score each dimension on integer 1–5 scales:

| Dimension | 1 | 3 | 5 |
|---|---|---|---|
| Faithfulness | Makes material unsupported factual assertions | Mostly supported with a minor unjustified premise | Every factual premise is supported or explicitly uncertain |
| Technical relevance | Unrelated to the claim | Related but misses the main technical issue | Directly probes an important technical uncertainty |
| Evidence grounding | Misrepresents or ignores supplied evidence | Makes partial use of relevant evidence | Accurately connects the question to specific available evidence |
| Usefulness (primary) | Would mislead or waste an analyst's time | Plausible clarification with limited decision value | Actionable question that could resolve a meaningful diligence uncertainty |
| Specificity | Generic question usable for almost any project | Identifies the capability but lacks a concrete target | Requests a concrete implementation boundary, artifact or measurement |

Use 2 or 4 for intermediate cases. Ask reviewers to explain low-faithfulness
ratings and genuinely ambiguous items in notes. An open-ended clarification
question is not automatically grounded or useful. A dependency declaration
does not prove implementation, lack of originality or licensing violations.

The tooling rejects blank, partial, duplicate and unknown ratings. It averages
raters within a claim/condition, then computes paired condition differences.
The primary estimand is the equal-weight average repository difference in
usefulness. Report repository effects, cluster bootstrap percentile intervals
and exact two-sided sign-flip sensitivity tests over repository means. Their
symmetry assumption and weak resolution with few purposively selected clusters
must be disclosed. Secondary dimensions are descriptive unless a prospective
multiplicity procedure is specified. Exact rater agreement is reported; it is
not a chance-corrected reliability measure. A suitable ordinal reliability
analysis and expert statistical review remain required for the main study.

## Reproducibility and submission gates

Use a project virtual environment; `requirements-research.txt` records direct
dependencies for Python 3.12. Record a complete resolved environment per run.
Offline tests may skip external-archive tests with explicit reasons.
`--require-research-artifacts` must fail when those inputs are missing; a green
offline suite is not a reproduction of the original 80/80 research environment.

Before submission: independent complete annotations; audited source and chain
labels; held-out evaluation; matched baselines/ablations; uncertainty and error
analysis; reproducible archive and checksums; completed manuscript and references;
author/contribution and institution agreement; source/data/model redistribution
terms; target venue requirements; and research supervisor review. Do not choose
an open-source license for jointly owned internship code without owner approval.

Reporting reference: [ARR responsible research guidance](https://aclrollingreview.org/responsibleNLPresearch/).
