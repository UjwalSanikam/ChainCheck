# Automated evaluation

The conference draft reports two reproducible automated evaluations. A
Git-backed conformance suite checks structured repository facts. A descriptive
aggregation measures format and citation behavior in archived question outputs.
Neither evaluation requires reviewer ratings, a model call, source acquisition,
or execution of repository code. The previously designed usefulness study
remains part of the historical protocol.

## Reproduce the results

From the repository root with Python 3.12 and Git available:

~~~powershell
.venv/Scripts/python.exe -m scripts.evaluate_automated --output automated-evaluation-replay.json
~~~

With no output option the command prints a summary. The full JSON includes
every verdict and expected evidence, the fixture commit, input digests, and
question counts by condition. A conformance mismatch exits with status 1.

- [Fixture specification](../research/automated_evaluation/cases.json)
- [Recorded results](../research/automated_evaluation/results.json)
- [Archived v6 question records](../research/reliability_v6/run_003/validation_report.json)
- [Paper source](../paper/main.tex)

## Structured claims

The fixtures are authored development cases. Each claim type has four verified
cases, six unresolved cases with an available source file, and two evidence
requests for missing or non-file paths. The runner checks the decision and
complete evidence payload against the specified outcome and source bytes.
It then mutates the working tree and checks the pinned revision again. The
three directory controls are excluded from the mutation check.

All 36 statuses and evidence payloads matched, and all 33 mutated cases
retained identical results. The literal-search baseline detected 11 of 12
positives and incorrectly matched all 18 unresolved cases. It searches the
file for the exact target, or both the class and test name for JUnit, and
ignores document structure. These counts describe the fixture set. Test
reports establish a recorded outcome, and test execution provenance is a
separate property.

## Archived questions

| Condition | Outputs | Citation detected | All detected citations resolved | Blocked | Evidence request | Review required |
|---|---:|---:|---:|---:|---:|---:|
| Matched evidence | 34 | 14 | 13 | 22 | 7 | 5 |
| Explicit graph | 34 | 4 | 4 | 30 | 2 | 2 |
| Remove importing file | 34 | 15 | 15 | 21 | 6 | 7 |

The counts use the citations identified by the archived v6 parser, with at
least one detected identifier required for the resolution count. All 102
planned outputs are included, including three evidence-removal format
failures. This post-hoc summary measures structural output behavior. Semantic
support, question usefulness, graph-hop necessity, and investment outcomes
remain outside its scope.

A separate local replay reproduced every archived v6 record. The archived
source digest differs from the maintained file's digest because of formatting.
The archived copy and maintained file parse to the same Python syntax tree.
