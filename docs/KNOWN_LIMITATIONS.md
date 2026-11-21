# Known limitations

- Presentation replay is not a live pipeline run.
- The Halcyon replay reports claim-to-code grounding as unavailable and may contain no multi-hop chains.
- Original Halcyon JSON artifacts contain absolute workstation paths in provenance fields; the original snapshot has not been normalized.
- A fresh clone needs the committed replay code and snapshot; ignored raw inputs are not required for replay but are required for live analysis.
- Developer Mode can write ignored `data/processed/` artifacts.
- Developer Mode may require raw inputs, Python dependencies, Ollama, or Anthropic depending on selected stages.
- Dependency versions are minimum constraints rather than a complete lockfile.
- E3 v3, E3 v4, and controlled experiment artifacts are separate research generations.
