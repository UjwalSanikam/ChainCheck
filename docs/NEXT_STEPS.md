# Next steps

1. Review the uncommitted reconciliation diff on `handover/chaincheck-final`.
2. Confirm the external immutable archive location and publish separate SHA-256
   manifests for E3 v3, E3 v4, controlled experiment v1, and the ZIP archives.
3. Re-run the safe test suite with Python 3.11 and the approved local inputs
   available for data-dependent E3 checks.
4. Perform a fresh-clone replay test from the reviewed handover commit.
5. Stage only an explicit reviewed file list, then obtain approval before
   committing or pushing.

Do not run the pipeline, experiment generation, patent downloaders, or
ground-truth helper scripts during replay verification.
