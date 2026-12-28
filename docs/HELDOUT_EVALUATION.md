# Repository-held-out evaluation v5

This study tests the frozen evidence-contract method on additional repositories,
not on the development examples. It completes the automated transfer experiment;
question quality and semantic grounding still require actual independent labels.

## Selection and freeze

The fixed purposive list in `config/heldout_v5.json` contains 34 public Python
repositories from distinct GitHub organizations, one capability hypothesis per
repository. It excludes the ten named repositories used in earlier development,
pilot, transfer and replay work. The claim text and production-source scopes were
written before source acquisition. The protocol and all project Python source
were checksum-frozen before acquiring sources or generating questions. The
runner checks the active method against that snapshot before preparation/run.
This is a local prospective record, not an external preregistration.

Acquisition pins each checkout to an exact commit. Source files are read and
parsed as text; third-party code is not executed. Source spans and local import
proofs are independently checked against those pinned bytes by deterministic
validation. These checks do not validate claim truth or semantic necessity.

No selected repository is replaced because it lacks an import path, performs
poorly or produces a failed question. Acquisition failures remain recorded and
prevent preparation rather than silently shrinking the sample. No oracle target
files or truth labels enter retrieval. The frozen selector uses BM25 with the
same graph-context selection and budgets as the development method. No dense
retrieval comparison is claimed for v5.

This is **project-repository-held-out** data. It is not guaranteed to be absent
from the language model's pretraining. Claims are assistant-authored capability
hypotheses, not independent truth annotations or naturally sampled startup decks.
The sample is Python-only, purposive and composed of established public packages.
Distinct repository organizations reduce one obvious family overlap but do not
eliminate shared dependencies or correlated project behavior.

## Conditions and analysis units

The 34 repository/claim units each receive three conditions, for 102 planned
generations. The primary comparison is EXPLICIT_GRAPH versus MATCHED_EVIDENCE:
exactly the same excerpts, order and stable citation IDs, with explicit
relationships included only in EXPLICIT_GRAPH. The third condition removes all
importing-file evidence without refill. Graph metadata increases total token
length; removal changes both evidence and length. These confounds are disclosed.

The unit for primary uncertainty analysis is the repository, not the generation.
No-path cases remain in the primary all-selected comparison, and path/no-path
results must also be reported separately. Human usefulness remains the declared
primary outcome, awaiting independent ratings. Automated completion, citation
resolution and path presence are separate operational outcomes.

## Why 34 repositories

The before-run protocol declares a 0.5-point useful paired difference on the
1-5 usefulness scale, an assumed standard deviation of repository differences
of 1.0 point, two-sided alpha 0.05 and target power 0.80. A normal approximation
gives 32 pairs; the plan uses 34 to allow a small-sample margin. A noncentral-t
calculation verifies about 80.8% power **under independent normal paired
differences and those effect/variance assumptions**. The calculation is
reproducible with `scripts/heldout_planning_power.py` and recorded separately in
`research/heldout_v5/planning_power.json`.

This is a conditional planning justification, not proof that 34 is sufficient
for every effect or for the eventual human-rating distribution. If the paired
SD is larger, power is lower. The assumptions are not estimated from fabricated
human scores. The calculation does not establish power for path-only subgroups
or for an exact sign-flip procedure. Report sensitivity and actual uncertainty
after independent ratings; seek statistical review for confirmatory claims.
See the [SciPy noncentral-t documentation](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.nct.html)
and [paired-test power documentation](https://www.statsmodels.org/stable/generated/statsmodels.stats.power.TTestPower.solve_power.html).

## Reproduce

The existing frozen/acquired/prepared/run directories must not be overwritten.
For a new run, pass fresh paths at each stage. Acquisition at a later date may
select new HEADs and is then a new source version; the existing acquisition
manifest records the exact commits needed to reproduce this source version.

To reacquire the existing source version exactly, use the commit- and byte-hash
verifying tool below instead of the `acquire` command. It writes a compatible
acquisition manifest in the new output directory:

```powershell
.venv/Scripts/python.exe scripts/reacquire_heldout_sources.py --manifest research/heldout_v5/acquisition_manifest.json --source-manifest research/heldout_v5/prepared_001/config/source_manifest.json --output data/raw/heldout_v5_exact_reacquired
```

```powershell
.venv/Scripts/python.exe -m src.eval.heldout_study freeze --frozen research/heldout_v5/frozen_002
.venv/Scripts/python.exe -m src.eval.heldout_study acquire --frozen research/heldout_v5/frozen_002 --sources data/raw/heldout_v5_002
.venv/Scripts/python.exe -m src.eval.heldout_study prepare --frozen research/heldout_v5/frozen_002 --sources data/raw/heldout_v5_002 --base research/heldout_v5/base_prepared_002 --prepared research/heldout_v5/prepared_002
.venv/Scripts/python.exe -m src.eval.heldout_study run --frozen research/heldout_v5/frozen_002 --prepared research/heldout_v5/prepared_002 --run research/heldout_v5/run_002
.venv/Scripts/python.exe -m src.eval.heldout_study summarize --frozen research/heldout_v5/frozen_002 --run research/heldout_v5/run_002 --output research/heldout_v5/summary_002.json
```

Do not modify the method after freezing and call the new result the same study.
The runner refuses code changes. The model digest must match the protocol and
failed generations remain preserved without retries, replacement or prompt edits.

## What remains after the automated run

Independent reviewers still need to label claim/source support, semantic path
relevance and necessity, and question usefulness/faithfulness. Source/chain forms
and a review dossier should be created from this study's own pinned sources.
Never reuse the v3 labels as v5 labels. The human-quality analysis tools accept
completed independent ratings; machine-generated scores must not stand in for
those ratings. Held-out acquisition and generation alone cannot establish that
the method improves question quality.
