# Publication preparation: 2026-11-29

Target: research paper and reproducible code release. Status: prepared for owner
and independent review; not approved for scientific submission or public release.

## Completed preparation

- Updated the development manuscript with the recorded post-hoc v6 gates, all
  filtering counts, two synthetic semantic misses and an AI-assistance disclosure.
  No effectiveness scores, identities, consent or approvals were invented.
- Compiled and visually inspected the seven-page draft. The author and affiliation
  placeholder and development status remain explicit until confirmed.
- Corrected the offline serialization test so it exercises the existing local
  hashing fallback without downloading a model. Frozen method bytes are preserved.
- Made Black run sequentially to avoid restricted Windows worker-process hangs;
  formatted the maintained surface without editing frozen study snapshots.
- Added development requirements and formatting configuration to the archive;
  replaced automatic stale-PDF inclusion with explicit manuscript selection and
  checked that an external PDF cannot escape the package boundary.
- Added offline model settings, scoped maintenance and documentation checks to CI.
  The CI configuration has been updated locally; remote Linux/Windows jobs have
  not been run for a new committed revision.
- Installed the pinned development dependencies into a fresh, separate Python
  3.12 environment. All 118 available software tests passed, with 27 historical
  archive-dependent skips. Dependency consistency, scoped formatting/lint,
  documentation links and Git whitespace checks passed in this environment.
- Rebuilt three separate blinded question packets and one source/path packet,
  checking all 1,380 configured source-file bytes across 34 pinned repositories.
  Rating and identity fields remain blank. Private mappings are absent from these
  packets. No invitations or approval requests were sent.
- Prepared supervisor and reviewer request drafts, decision records and commands
  for validating and analyzing actual returned reviews. `private/` is ignored by Git.

## Deliverables and verification

- Manuscript: `output/pdf/publication_20261129/main.pdf`.
- Owner archive: `output/chaincheck_publication_candidate_20261129.zip` and its
  adjacent SHA-256 file. This archive contains private condition mappings.
- Reviewer materials: `output/reviewer_packets_20261129/`.
- Fresh-environment suite record: `output/publication_fresh_env_tests_20261129.xml`.
- Extracted-copy checks: `output/publication_archive_verification_20261129.json`.
- Full extracted-suite record: `output/publication_extracted_tests_20261129.xml`.
- Environment record: `output/publication_environment_20261129.txt`.

Inspect the verification reports for the actual archive result; a checksum or a
green software test is not scientific or institutional approval. This candidate
is built from the working tree, including existing uncommitted work. It is not a
clean Git release. Raw source checkouts and model weights are acquired separately.

## Still required from real people

The owner reports no confirmed authors/affiliations, supervisor approval, licensing
permission or independent reviewer returns. These are therefore pending. Follow
[publication owner actions](PUBLICATION_OWNER_ACTIONS.md) to obtain them, perform
the measured analysis, agree contribution scope and venue, complete the manuscript
and approve the exact release revision. Broader semantic/retrieval claims need
appropriate independent labels and evaluation; post-hoc v6 effectiveness claims
need a separate prospectively frozen study on fresh inputs. Missing historical
archives must remain disclosed rather than reconstructed.

The bundled server remains a trusted local demonstration. Public hosting is not
part of the selected paper/code release and has not been authorized or deployed.
