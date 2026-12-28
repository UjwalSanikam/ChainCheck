# Research implementation status: 2026-11-22

Status: implemented exploratory evidence-contract method and completed its local
experiment; not ready for scientific submission.

## Changes in this work

- Added `src/eval/evidence_contract.py`: exact source evidence contracts, stable
  citation identities, explicit retrieval hypotheses and observed import proofs.
- Added graph presentation versus identical-excerpt comparison and importing-file
  removal. Four no-path claims serve as identical-input controls.
- Froze a new 36-prompt experiment before generation, preserving prior studies.
- Completed 36/36 requests using the configured local `qwen2.5:14b` digest.
  Artifact integrity and inherited source-span integrity passed.
- Created three randomized, blank 36-item human-review forms with a shared
  claim-level source dossier. No human ratings or approvals were generated.
- Added tests for matched context, surviving citation identity, source changes,
  absent proof, forged proof and invalid graph endpoints.
- Updated readiness inventory to show actual exploratory studies. Missing
  historical archives are disclosed limitations, not an absolute prohibition on
  publishing a separately identified new study.
- Updated the manuscript with v3 and v4 methods, operational results, failures,
  narrower contribution boundaries and verified related-work references.
- Rebuilt the five-page PDF and inspected all rendered pages.
- Included study dependencies in the review archive packaging tool.

The repository already contained extensive changes and exploratory study v3
before this work. Those changes were preserved; this report does not attribute
their implementation or their 72 generations to this work.

## Observations, including failures

All 36 contract-study requests returned format-valid questions with passing
artifact provenance. One importing-file-removal output contains an unknown
citation identifier. All eight path-bearing claims changed wording between graph
presentation and matched evidence, but two of four identical-input no-path controls
also changed wording. Temperature zero plus a fixed seed did not yield universal
repeatability. None of these observations is an estimate of usefulness,
faithfulness or semantic multi-hop necessity. Original raw outputs remain intact.

The first full offline suite completed with 99 passed and 27 skipped. Skips
require unavailable historical archives and do not establish historical research
reproduction. Dependency consistency passed `pip check`. The original frozen
v3 grounding checksum still matches. The final focused checks completed with
22 passed, including research integrity, evidence contracts and public-pilot tests.

## Reproduction and review

See `EVIDENCE_CONTRACT_STUDY.md` for exact fresh-directory commands and evaluation
limitations. `research/evidence_contract_v4/prepared_001` contains the version of
the method saved before this run. Current source additionally improves future
preparation code snapshots and propagates failed integrity through CLI exit status;
these changes do not rewrite the frozen run. The environment record is adjacent
to the run. Never overwrite prior outputs or silently retry failed generations.
The parent archive's saved runner retains its old citation-matching regex.
`research/evidence_contract_v4/execution_code` discloses and records the one-line
runtime diagnostic change in a post-run inventory, not a pre-run attestation.

Give each independent reviewer one form from
`research/evidence_contract_v4/human_evaluation`, along with the rubric in
`RESEARCH_PROTOCOL.md`. Do not distribute the private condition mapping to raters.
Use the existing source/chain review forms under `research/study_v3/guide_forms`
for the reused claims. Review source evidence independently of generated outputs.

## Outstanding publication work

1. Obtain independent source support and semantic path/necessity judgments.
2. Collect the planned independent question ratings and analyze usefulness,
   faithfulness and ordinal inter-rater reliability; disclose path/no-path strata.
3. Justify evaluation size and run a prospectively defined held-out study before
   claiming effectiveness or generalization. This inspected three-repository
   sample supports exploratory observations only.
4. Complete the literature comparison and actual findings/uncertainty discussion
   after labels arrive. Confirm authors, affiliations, contributions, ownership,
   source/model terms and a target venue with the supervisor.
5. Prepare that venue's format and submission checklist. No external publication,
   submission, reviewer recruitment or messages were sent by this work.

Implementation cannot substitute for independent scientific evidence. The
readiness command intentionally returns a nonzero status while these gates remain.
