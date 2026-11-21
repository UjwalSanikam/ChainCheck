# V4 Count and Experiment Integrity Audit

## 1. Executive conclusion

The authoritative v4 artifacts contain **12 unique grounded claims and 14 inferred grounding edges**. The apparent contradiction is a grounded-claim count versus an edge count, not a data corruption issue. Ory Hydra has two edges for `OH-CLAIM-003`, and Weaviate has two edges for `WV-CLAIM-002`; all other grounded claims have one edge.

The claim-level list in `V4_GROUNDING_VALIDATION_REPORT.md` is complete for unique grounded claims, but its headline statement “14 of 20 claims” is incorrect. The correct statement is **12 of 20 unique claims, represented by 14 inferred edges**.

The frozen generation, v3/v4 implementations, prompts, outputs, and human-package files were not modified. No Ollama call or generation rerun occurred.

## 2. Authoritative v4 grounding counts

Recomputed directly from `experiments/e3_artifacts_v4/*/v4_claim_code_grounding.json`:

- Canonical benchmark claims: **20**
- Unique claims with at least one edge: **12**
- Total grounding edges: **14**
- `INFERRED` edges: **14**
- `HEURISTIC` edges: **0**
- `VERIFIED` edges: **0**

| Case | Claims | Unique grounded claims | Total grounding edges |
|---|---:|---:|---:|
| CLICKHOUSE | 4 | 0 | 0 |
| COSIGN | 3 | 2 | 2 |
| FORMANCE_LEDGER | 3 | 2 | 2 |
| HASHICORP_VAULT | 4 | 3 | 3 |
| ORY_HYDRA | 3 | 2 | 3 |
| WEAVIATE | 3 | 3 | 4 |
| **Total** | **20** | **12** | **14** |

Grounded claim IDs are exactly:

`CS-CLAIM-001`, `CS-CLAIM-002`, `FL-CLAIM-001`, `FL-CLAIM-003`, `VLT-CLAIM-001`, `VLT-CLAIM-002`, `VLT-CLAIM-003`, `OH-CLAIM-001`, `OH-CLAIM-003`, `WV-CLAIM-001`, `WV-CLAIM-002`, `WV-CLAIM-003`.

Multiple-edge claims:

- `OH-CLAIM-003`: 2 edges
- `WV-CLAIM-002`: 2 edges

All 14 edge statuses are `INFERRED`; none is `VERIFIED`.

## 3. Claim-level reconciliation

The report's listed IDs reconcile exactly with the authoritative artifact: 2 + 2 + 3 + 2 + 3 = **12 unique claims**. No grounded claim is omitted, and no listed grounded ID is absent. The report's “14/20 claims grounded” wording is the documentation inconsistency; its “14 inferred edges” wording is correct.

## 4. E3-v3/E3-v4 experiment mapping

The private mapping at `experiments/controlled_experiment_v1/human_evaluation/researcher_only/researcher_only_mapping.json` contains 100 unique instances:

- E0: `HEVAL-0001`–`HEVAL-0020`
- E1: `HEVAL-0021`–`HEVAL-0040`
- E2: `HEVAL-0041`–`HEVAL-0060`
- E3-v3: `HEVAL-0061`–`HEVAL-0080`
- E3-v4: `HEVAL-0081`–`HEVAL-0100`

The E3-v3 and E3-v4 sets contain the same 20 canonical claim IDs, one corresponding row per case/claim. No question text is reused between different condition instances as a dataset identity; within corresponding E3-v3/E3-v4 claim pairs, exact normalized-question comparison found:

- Exactly identical: **9/20**
- Different: **11/20**

Generation provenance contains one prompt hash and timestamp per instance. Generation prompts were scanned previously and contain no ground-truth or human-evaluation fields. No human-evaluation fields entered generation.

## 5. Human-evaluation integrity

The three available annotator files are CSVs, not spreadsheets:

- `annotator_01/blinded_questions.csv`: 100 unique IDs
- `annotator_02/blinded_questions.csv`: 100 unique IDs
- `annotator_03/blinded_questions.csv`: 100 unique IDs

They contain the same 100-item set, no missing or duplicate IDs, and different randomized orderings. The private mapping confirms each HEVAL ID maps to exactly one condition/case/claim. E3-v3 and E3-v4 pairing is correct through the shared case/claim mapping; the annotator files themselves intentionally do not expose condition metadata.

`HUMAN_EVALUATION_ANALYSIS.xlsx` and `HUMAN_EVALUATION_STATISTICAL_ANALYSIS.xlsx` were not present. No human annotations or statistical-analysis workbook was therefore available to audit or use.

## 6. Statistical-analysis integrity assessment

No existing statistical-analysis methodology or workbook was found in the repository. The available package has 20 repeated canonical claims across five conditions, and the private mapping preserves that repeated-unit structure. No statistical analysis was rerun or changed. Because no human score data exists, there is no numerical result affected by the v4 count inconsistency.

## 7. Descriptive v3-v4 paired comparison

The requested faithfulness, technical relevance, evidence grounding, due-diligence usefulness, and specificity comparisons are **NOT COMPUTABLE** from the current repository: no completed human annotation scores or analysis workbook exists. The 20 E3-v3/E3-v4 question pairs were identity-checked above, but no quality score was fabricated and no superiority claim is made.

## 8. Exact inconsistencies found

1. `V4_GROUNDING_VALIDATION_REPORT.md` says “14/20 claims” while its complete claim list and authoritative artifacts show **12/20 unique grounded claims**.
2. The same report correctly states **14 inferred edges**; this is an edge count, not a unique claim count.
3. The audit prompt references two XLSX human-analysis files, but neither file exists in the repository. The available human package contains blinded CSVs only and no annotations.

## 9. Documentation-only correction recommendation

Update the v4 report wording to: “v4 grounded 12/20 unique claims, producing 14 inferred edges.” Retain the existing grounded claim ID list and explicitly note the two multi-edge claims. Do not alter v4 artifacts or generation outputs.

## 10. Integrity confirmation

- Generation/model/output artifacts modified: **NO**
- Questions regenerated: **NO**
- Ollama called: **NO**
- Prompts/model/configuration changed: **NO**
- v3 modified: **NO**
- v4 modified: **NO**
- Human annotations modified: **NO**
- Ground truth modified or fed back into generation: **NO**
- Automatic reconciliation or deletion performed: **NO**

AUDIT_FOUND_DOCUMENTATION_INCONSISTENCY
