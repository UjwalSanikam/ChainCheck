# Repository-held-out v5: completed automated evaluation

The evidence-contract method was frozen before source acquisition and tested on
34 additional public Python repositories, with one fixed capability hypothesis
each. No repository was replaced and no generation was retried or rewritten.
All commits, source hashes, prompts, raw responses and failures are retained.

| Condition | Planned | Successful / format valid | Failures |
|---|---:|---:|---:|
| Matched evidence | 34 | 34 | 0 |
| Explicit graph | 34 | 34 | 0 |
| Remove importing file | 34 | 31 | 3 |
| Total | 102 | 99 | 3 |

All 68 primary-comparison generations have verified artifact provenance. The
strict full-run artifact audit is **FAIL**, because the three secondary removal
outputs fail the exactly-one-question-mark format rule. They are preserved for
Babel, Backoff and Colorama; all three contain doubled question marks. These
are actual failed outputs, not transport failures or evidence of semantic errors.
No whitespace/punctuation repair or regeneration was applied.

One matched-evidence output (Backoff) contains a shortened citation identifier
that does not resolve to the supplied evidence. Citation resolution is an
operational identifier check, not a measure of semantic support. The unknown
citation remains in the primary review form; it was not excluded.

There are structurally checked candidate import paths for 33/34 repositories.
Source-span integrity passed. Source occurrence and import syntax do not establish
claim truth or multi-hop necessity. Human source/path labels and usefulness
ratings remain uncollected. No effectiveness improvement is claimed.

## What was held out

The 34 projects are disjoint from the ten named prior project development/replay
repositories. One repository per GitHub organization reduces obvious family
overlap. The method, retriever thresholds, prompt, model digest and generation
settings were not tuned using these outputs. This is project-level transfer,
not guaranteed exclusion from model pretraining. The fixed sample is purposive,
Python-only and consists of established packages rather than startup pitches.
Claims are frozen assistant-authored hypotheses, not independent ground truth.

## Sample-size justification

The prospective plan targets 34 paired repository units, not 102 independent
observations. Under independent normal paired repository differences, a useful
mean change of 0.5 points, paired SD 1.0 and two-sided alpha .05, the paired-t
planning power is 0.8078. At SD 1.5 it falls to 0.4710. These are explicitly
assumed variances, not estimates from fabricated reviewer scores. The calculation
does not establish power for nonparametric tests or smaller path-only subgroups.
Actual quality uncertainty must be analyzed once independent ratings exist.
See `planning_power.json` and `docs/HELDOUT_EVALUATION.md`.

## Review materials and analysis

Three randomized forms in `human_evaluation_primary/` contain all 68 items from
the predeclared primary comparison, with equal review evidence per paired claim.
This scope was fixed before acquisition; it does not select claims based on
generation success. The package also discloses all secondary audit failures.
Keep the `researcher_only` mapping hidden from raters. Blank forms are not data.

`source_chain_review/` contains 34 blank claim-support forms and 33 blank
candidate-chain forms. Reviewers must independently judge relevance and necessity
from this study's pinned sources. No human judgments were generated or signed.

After three independent reviewers return complete question forms:

```powershell
.venv/Scripts/python.exe scripts/analyze_heldout_ratings.py --mapping research/heldout_v5/human_evaluation_primary/researcher_only/mapping.json --ratings path/to/reviewer1.csv path/to/reviewer2.csv path/to/reviewer3.csv --selection research/heldout_v5/prepared_001/retrieval/context_selection.json --output research/heldout_v5/independent_human_analysis.json
```

Automated testing completed with 102 software tests passed and 27 skips due to
missing historical archives. These skips do not concern the new held-out inputs
and are not passed historical research checks. The six focused split/freeze and
contract tests also passed before acquisition.
The final focused checks passed 10/10, including larger-cluster analysis and
review-package safeguards. Frozen-method and prepared-run checksum verification
also passed after the experiment. The raw third-party source checkouts are
excluded from the review ZIP; exact commits and hash-verifying reacquisition
instructions are included, together with copied root license notices.

The larger-study rating-analysis wrapper uses seeded Monte Carlo sign flips
above 20 clusters instead of infeasible exact enumeration, and reports the
finite-simulation correction and uncertainty. It retains exact enumeration for
small strata. This is a post-generation computational extension, implemented
without observing any human outcomes. It does not change frozen generation.

The automated held-out experiment and a conditional sample-size justification
are complete. Independent quality evaluation and publication decisions remain.
