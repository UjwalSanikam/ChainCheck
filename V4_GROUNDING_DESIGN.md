# Claim→Code Grounding v4 Design

v4 is an independent multilingual experimental component; frozen v3 remains the baseline and is never overwritten. It extracts deterministic, case-local Python, Go, C/C++, JavaScript, and TypeScript file evidence into a language-neutral representation, retaining file, language, imports, symbols, types, qualified calls, source hash, repository, commit, and line evidence.

Grounding uses a small explicit concept registry, then prioritizes directly observed qualified API calls over directly observed imports/symbols. Edges are `INFERRED`, never `VERIFIED`; weak lexical overlap is not promoted. Declared dependencies are not treated as source use. Every edge records claim, target, method, confidence, language, repository, pinned commit, location, evidence, and extractor version.

Each case is extracted independently with deterministic file and edge ordering. v4 artifacts are separate from v3 artifacts. This is static evidence extraction, not compiler-grade semantic analysis; regex-based recognition may miss syntax and is deliberately conservative.
