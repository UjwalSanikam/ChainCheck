# Publication decisions and independent review

Prepared 2026-11-29 for a research paper and reproducible code release.
Status: awaiting actual identities, decisions and independent judgments.
Nothing here constitutes approval, a license grant, participant consent or data.

## Complete these steps in order

1. Send the draft request below to the internship supervisor or project owner.
   Establish who owns the code and may approve publication. Agree actual authors,
   order, affiliations, contributions and the corresponding author. Do not infer
   authorship from filenames, Git account names or software contributions alone.
2. Ask the institution to determine participation requirements before recruiting
   reviewers. Record the actual determination, conflicts, compensation and any
   consent arrangements. This project does not presume approval or exemption.
3. After that determination, arrange three independent technical question raters.
   Each completes all 68 assigned primary-comparison items, using the same pinned
   dossier for each paired claim. Arrange independent source/path review for the
   34 claims and 33 candidate paths. Resolve and document disagreements before
   interpreting semantic support; a single completed file is not consensus.
4. Validate the returned forms and run the existing analysis commands below.
   Report measured effects, intervals, ordinal reliability, failures and limitations,
   including inconclusive or negative results. Seek statistical review of the
   analysis. Do not replace blanks with assistant-generated scores.
5. Agree the submission venue and contribution scope with the supervisor. The
   current evidence supports prototype and operational observations. Any claim of
   improved usefulness or semantic multi-hop accuracy needs appropriate measured
   outcomes. V6 was developed on v5 outputs; independent ratings of those outputs
   do not make v6 a prospectively held-out method. A stronger v6 effectiveness
   claim requires a new, frozen evaluation on fresh inputs.
6. Confirm manuscript approval by every author, source/model/data permissions,
   project licensing and venue-specific format/disclosures. Select the exact Git
   revision and rerun release checks from a clean checkout before public release.

## Draft supervisor request (not sent)

Subject: ChainCheck publication, ownership and independent evaluation review

I would like to prepare ChainCheck for a research paper and reproducible code
release. The draft reports operational studies and their preserved failures; it
does not yet demonstrate improved usefulness or semantic multi-hop accuracy.
Independent question ratings and source/path judgments have not been collected.

Please review the manuscript and confirm the intended contribution and venue;
code ownership and redistribution authority; actual authors, order, affiliations
and contribution statements; any confidential material that must be withheld;
and whether a public code/data release is permitted and under which terms.
Please also advise how the institution will determine the requirements for
recruiting independent reviewers, recording participation and handling their data.

Once those arrangements are confirmed, I can supply the three blinded question
packets and the separate source/path packet. We will preserve all original model
outputs and analyze actual returned reviews without fabricating missing scores.
The owner archive includes private condition mappings and should remain with the
research team until review is complete.

## Draft reviewer invitation (not sent; use after arrangements are confirmed)

Subject: Independent technical review of evidence-grounded questions

We are studying questions generated about technical capability hypotheses in
34 public Python repositories. Would you be willing to independently inspect
the pinned source dossiers and rate 68 questions on the supplied five-dimension
rubric? Claims are hypotheses, not verified facts. Please identify unsupported
premises and explain ambiguous or low-faithfulness judgments. We have not measured
the completion time and will agree the workload and participation terms with you
before you begin. Please disclose relevant expertise and conflicts and avoid
discussing ratings with other reviewers before submission.

Participation, compensation, confidentiality, withdrawal and data-use terms must
be supplied by the actual research owner following the institution's determination.
This draft is not a consent form. Accepting an invitation does not establish
authorship or approval of the paper.

## Record actual decisions privately

Keep personal details and signed decisions outside the public research tree.
Use a private copy of this table; all entries are currently PENDING.

| Decision | Required record | Status |
|---|---|---|
| Ownership and release authority | Actual owner, approving person, date and retained approval | PENDING |
| Authors and order | Each actual name, affiliation, contact and agreement | PENDING |
| Contributions | Who did concept, software, investigation, analysis, writing and supervision | PENDING |
| Institutional reviewer determination | Responsible body, determination, date and conditions | PENDING |
| Reviewer participation | Expertise, conflicts, agreed terms and returned forms | PENDING |
| Project licensing | Owner-authorized code license and scope; separate data/document terms | PENDING |
| Third-party assets | Source notices, model/input terms and permitted redistribution scope | PENDING |
| Venue and disclosures | Target, format, AI disclosure, conflicts and submission requirements | PENDING |
| Final manuscript approval | Every author's approval of the exact submitted version | PENDING |

Do not add an open-source LICENSE until the authorized owner chooses and approves
it. Existing source-license notices apply to their source material, not this project.
Do not distribute reviewer identities, consent documents or private condition
mappings in a public release. The current ZIP is an owner review candidate.

## Validate and analyze real returned reviews

Run from the project root, replacing paths with actual returned files. Outputs
must use fresh paths. Keep identifiable raw returns in private storage.

```powershell
.venv/Scripts/python.exe -m src.eval.annotation_validation claims --prepared research/heldout_v5/prepared_001 --input private/claim_source_labels.csv --output output/validated_claim_labels.json
.venv/Scripts/python.exe -m src.eval.annotation_validation chains --prepared research/heldout_v5/prepared_001 --input private/reasoning_chain_labels.csv --output output/validated_chain_labels.json
.venv/Scripts/python.exe scripts/analyze_heldout_ratings.py --mapping research/heldout_v5/human_evaluation_primary/researcher_only/mapping.json --ratings private/reviewer1.csv private/reviewer2.csv private/reviewer3.csv --selection research/heldout_v5/prepared_001/retrieval/context_selection.json --output output/independent_human_analysis.json
```

Source-label validation requires the pinned source checkouts. The tooling checks
file format and source integrity; the supervisor must establish reviewer identity,
independence and adjudication. Never treat successful validation as institutional
approval or semantic ground truth by itself. Review [the protocol](RESEARCH_PROTOCOL.md),
[the handoff](REVIEWER_HANDOFF.md) and [the release checklist](RELEASE_READINESS.md).
