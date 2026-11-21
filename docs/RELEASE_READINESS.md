# Release readiness

Before handover:

- Confirm the intended handover commit and branch.
- Confirm `/` is read-only Presentation Mode.
- Confirm `/developer` preserves the operational dashboard and `/api/run` contract.
- Verify Presentation Mode does not call `/api/run` or `/api/live/run`.
- Verify the frozen v3 SHA-256 remains unchanged.
- Verify the original Halcyon snapshot and all experiment outputs remain unchanged.
- Decide Git, Git LFS, and external archive placement for large artifacts.
- Document raw-input and pinned-repository acquisition.
- Run replay and operational route checks without starting the pipeline.
- Run the focused fallback test and the full test suite.
- Review the complete diff and ensure no secrets, caches, virtual environments, raw repositories, or generated runtime data are staged.
- Obtain a clean isolated-clone verification from the actual handover revision.
