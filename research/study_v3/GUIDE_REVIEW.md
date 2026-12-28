# Internship guide review packet

The owner has identified their internship guide as an available reviewer. No
review has yet been performed or attributed to that person. This packet supports
a real independent review; its blank fields are not approvals or completed data.

## Review source labels before looking at generated questions

Open `guide_forms/claim_source_labels.csv`. It contains 12 claims and immutable
repository links, without the assistant's proposed reference-file labels or
constructed-negative flags. For each claim:

1. Inspect the pinned production code and documentation. Do not execute the
   external code. Record your real name in `reviewer_name`.
2. Choose `SUPPORTED`, `CONTRADICTED` or `INSUFFICIENT_EVIDENCE` for `support_status`.
   A dependency or import is not proof of runtime behavior; insufficient evidence
   does not prove the claimed functionality is impossible.
3. Enter `source_spans_json` as a JSON list of references, for example
   `[{"path":"path/to/source.py","line_start":10,"line_end":16}]`.
   Use source paths relative to the repository and the pinned revision's lines.
   Supported/contradicted judgments require at least one actual span.
4. Explain the judgment in `rationale`. Do not use the generated question as
   evidence that the underlying capability exists.

The assistant-proposed reference labels in the benchmark are silver suggestions.
They have not been presented as independently established ground truth. If the
guide's interpretation differs, preserve both records and explain the difference;
do not silently change the frozen benchmark after examining generation results.

## Review candidate import paths separately

`guide_forms/reasoning_chain_labels.csv` contains eight candidate paths with
source, target and import-proof links. Their source spans and import syntax were
checked automatically. For each path, judge `semantic_status` as `VALID`, `INVALID`
or `UNCERTAIN`, and `intermediate_necessary` as `YES`, `NO` or `UNCERTAIN`.
Record your name and rationale. A real import can still be irrelevant to the
claim; a plausible path may not be necessary to ask a useful question.

No local Python import path is created for Go package membership or a third-party
dependency declaration. Chi therefore acts as a limitation/negative-control case
for this specific graph expansion method, not a fabricated multilingual success.

## Rate questions independently

The separate `human_evaluation/annotator_XX.csv` files contain randomized question
orders, the same review evidence per claim, and blank 1–5 ratings. Follow the
rubric in `docs/RESEARCH_PROTOCOL.md`. Do not open the private condition mapping
or results report first. Content itself can reveal evidence availability, so
blinding is limited even when IDs are randomized.

The planned study uses three independent raters. The guide can provide one
qualified review; a single guide's ratings do not satisfy that three-rater plan.
Any change to the review design must be documented before collecting outcomes.

## Supervisor decisions still needed

- Confirm the author list, order, contributions and internship/institutional ownership.
- Agree a target venue and whether the work is a systems/demo, workshop or methods paper.
- Decide whether the new sample supports only exploratory results; approve a
  minimum useful effect and a realistic larger evaluation size before new testing.
- Review claim labels, path semantics, uncertainty, failed/unsupported cases and
  the distinction between automated checks and human quality outcomes.
- Confirm participant arrangements and applicable institutional requirements.
- Review source/model/data terms and the release package before public submission.

Record actual decisions in a dated review note with reviewer names and the SHA-256
of the reviewed package. The assistant has not filled or signed these decisions.
