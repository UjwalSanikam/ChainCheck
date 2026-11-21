# Repository audit summary

The destination handover branch is based on the destination `main` history and
preserves the destination-only `dashboard.py`. The source `final-merge` commit
is also present in the destination remote history, but the current ChainCheck
handover implementation was uncommitted in the source and was therefore
transferred into this working tree for review.

The application has two interfaces:

- `/` — read-only Presentation Mode backed by the unchanged Halcyon snapshot.
- `/developer` — local Developer / Operations Mode with diagnostics and
  pipeline controls.

The server binds to `127.0.0.1` by default. Raw inputs, embedded repository
checkouts, processed runtime outputs, credentials, virtual environments, and
caches are excluded from handover.

The frozen v3 grounding checksum is:

```text
e0be6a06f3d1732f9c9dd9889dd47646e24c89df4dbf3a9bcf35e52fce81d56e
```

Existing experiment outputs are preserved as distinct generations and require
external immutable archive retrieval with SHA-256 verification. Existing
artifact inspection does not prove that the full pipeline can be regenerated
without raw inputs and model services.
