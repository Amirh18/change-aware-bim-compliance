> Historical preliminary Linux SPARQL-only run. For primary Windows SPARQL/SHACL results, see WINDOWS_VALIDATION_2026-11-30.md. Do not pool the two timing environments.

> **Release context (1 December 2026):** This document records the earlier Linux SPARQL-only pilot. The author-executed Windows SPARQL and SHACL benchmark in WINDOWS_VALIDATION_2026-11-30.md is the primary timing evidence. See [current release documentation](RELEASE_V1.2.0.md). Historical statements below describe their original development stage, not the current publication status.

# Major Comment 4 — Controlled semantic-graph and rule-set-size scalability study

## Reviewer concern

The confidential IFC used in the main case study is 57,889,608 bytes, but its
study-specific RDF graph contains 1,144 triples, 49 stair-flight targets, 59
railings, 17 stairs, and 26 storeys. Source-file size alone is therefore not a
measure of the semantic workload evaluated by the compliance engine.

## A. Graph-size sensitivity with all 14 active rules

A controlled synthetic RDF graph-size experiment was added. It varies the
number of stair-flight targets while holding the 14 active production SPARQL
rules fixed. At the 49-flight reference scale, the generated graph matches the
reported entity counts of the confidential case study (49 flights, 17 stairs,
59 railings, and 26 storeys), but its topology and RDF triples are generated and
do not reproduce the confidential project. Larger graphs preserve the same
stair/railing/storey ratios approximately and contain single-flight and
multi-flight stair contexts so Rules 9 and 10 are represented.

The scale points were 49, 100, 250, 500, 1,000, and 2,000 flight targets. At
each point, one focal flight received a coordinated proposal changing riser
height, tread length, riser count, and derived climb height. The experiment:

1. constructed baseline and proposal RDF graphs;
2. exhaustively classified target-rule pairs and identified required
   before/after status transitions;
3. selected affected rule-instance candidates using the ontology-driven
   selector;
4. executed all 14 production SPARQL violation queries on the proposal graph;
5. executed the same production queries with `VALUES ?this` restrictions for
   selected candidates; and
6. checked for missed transitions and parity between exhaustive and selective
   SPARQL results on selected pairs.

The full-query arm runs all 14 production SPARQL queries on a prebuilt proposal
graph. The selective-pipeline arm includes ontology-based graph-delta selection
and the VALUES-restricted SPARQL queries; selector overhead is therefore
included in the selective timing. Both timing arms exclude IFC parsing, IFC
serialization, RDF graph construction, initial baseline preparation,
pySHACL, geometry processing, GUI interaction, and report rendering. This is a
query-stage comparison, not a complete IFC-to-report or authoring-tool latency
benchmark.

The candidate-set reduction denominator is the exhaustive status map's total
number of target-rule pairs, including pairs classified as not applicable or
insufficient information. It is not the count of eligible pairs alone.

### Graph-size results

| Stair-flight targets | RDF triples | Target-rule pairs | Selected candidates | Required transitions | Missed | Candidate-set reduction | Full SPARQL (ms) | Selector + selective SPARQL (ms) | Full/selective ratio |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 49 | 1,205 | 569 | 8 | 4 | 0 | 98.59% | 121.45 | 68.71 | 1.77× |
| 100 | 2,032 | 1,160 | 8 | 4 | 0 | 99.31% | 176.35 | 88.52 | 1.99× |
| 250 | 4,471 | 2,901 | 8 | 4 | 0 | 99.72% | 325.19 | 115.35 | 2.82× |
| 500 | 8,530 | 5,803 | 8 | 4 | 0 | 99.86% | 639.01 | 171.70 | 3.72× |
| 1,000 | 16,654 | 11,605 | 8 | 4 | 0 | 99.93% | 1,102.25 | 330.60 | 3.33× |
| 2,000 | 32,898 | 23,211 | 8 | 4 | 0 | 99.97% | 2,256.14 | 745.10 | 3.03× |

Across all six graph sizes, the selector returned eight candidates and captured
all four required status transitions; no required transition was missed. Full
and selective SPARQL results agreed on selected pairs at every scale. At the
largest point, the graph contained 32,898 triples, approximately 28.8 times the
1,144 triples reported for the confidential IFC graph. The full 14-query SPARQL
median was 2.256 s, while the selective pipeline—including selector overhead—
was 0.745 s (3.03×). The highest observed ratio was 3.72× at 500 flights. The
ratio is workload-dependent and should not be interpreted as a guaranteed
speedup for arbitrary models or rule sets.

## B. Rule-set-size sensitivity

A second experiment varied the number of executed rules using nested,
representative subsets of the existing 14 production rules, without adding new
or independently unvalidated rule expressions. The subsets were:

- **4 rules:** Rules 1, 2, 11, and 13 (two flight-target rules and two
  railing-target rules);
- **8 rules:** Rules 1, 2, 3, 4, 11, 12, 13, and 14; and
- **14 rules:** the complete active rule set, Rules 1–14.

Each subset was evaluated at 49, 500, and 2,000 flight targets (nine
combinations). The same four-property proposal was applied to one focal flight.
The results demonstrate that candidate-set reduction does not automatically
translate into a wall-clock advantage when the active rule workload is small.

| Flights | Active rules | Target-rule pairs | Selected | Required transitions | Missed | Reduction | Full SPARQL (ms) | Selective pipeline (ms) | Full/selective ratio |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 49 | 4 | 137 | 2 | 1 | 0 | 98.54% | 29.63 | 27.39 | 1.08× |
| 49 | 8 | 275 | 3 | 2 | 0 | 98.91% | 62.38 | 40.43 | 1.54× |
| 49 | 14 | 569 | 8 | 4 | 0 | 98.59% | 121.45 | 68.71 | 1.77× |
| 500 | 4 | 1,401 | 2 | 1 | 0 | 99.86% | 124.33 | 126.73 | 0.98× |
| 500 | 8 | 2,803 | 3 | 2 | 0 | 99.89% | 255.95 | 135.44 | 1.89× |
| 500 | 14 | 5,803 | 8 | 4 | 0 | 99.86% | 639.01 | 171.70 | 3.72× |
| 2,000 | 4 | 5,605 | 2 | 1 | 0 | 99.96% | 471.50 | 541.06 | 0.87× |
| 2,000 | 8 | 11,211 | 3 | 2 | 0 | 99.97% | 984.78 | 566.46 | 1.74× |
| 2,000 | 14 | 23,211 | 8 | 4 | 0 | 99.97% | 2,256.14 | 745.10 | 3.03× |

At 2,000 flights, the four-rule selective pipeline was slower than exhaustive
querying (0.87× full/selective ratio) because selector overhead exceeded the
cost of the small query subset. At eight and 14 rules, selective execution was
faster (1.74× and 3.03×, respectively). This boundary condition is important:
selective re-evaluation is most beneficial when the avoided rule workload is
large enough to offset dependency-selection overhead. The rule subsets also
change target-class composition as the railing rules are added, so this is a
controlled workload sensitivity, not a universal law of rule-count scaling.

## Execution environment

- OS: Linux 6.18.57 (x86_64)
- CPU: Intel Xeon Platinum 8573C; 5 visible vCPUs
- Memory visible to the process: approximately 5.81 GiB
- Python: 3.13.5
- RDFLib: 7.5.0
- pySHACL: unavailable in this execution environment; **no SHACL timing is
  reported**

This environment differs from the earlier Windows 10/Python 3.11.1 environment
used for other manuscript experiments. Absolute times should not be compared
directly with those earlier measurements. Each reported timing is the median
of three repetitions; raw timing samples are retained in the JSON outputs.

## Reproduction

From the repository root:

```powershell
python -m pytest -q tests/test_scalability_study.py
python src/run_scalability_study.py --flights 49 100 250 500 1000 2000 --rule-counts 14 --repetitions 3 --engine sparql
python src/run_scalability_study.py --flights 49 500 2000 --rule-counts 4 8 14 --repetitions 3 --engine sparql --out data/results/scalability_rule_sensitivity.json --csv data/results/scalability_rule_sensitivity.csv
```

When the pinned pySHACL dependency is installed, the optional SHACL comparison
can be run with `--engine both`. The runner falls back to SPARQL-only when
`both` is requested but pySHACL is unavailable; it records the effective engine
in the JSON output. An explicit `--engine shacl` request fails clearly if
pySHACL is missing.

Outputs are stored in `data/results/scalability_study.json/.csv` and
`data/results/scalability_rule_sensitivity.json/.csv`. The JSON retains timing
samples and environment metadata.

## Interpretation and limitations

The experiment addresses the mismatch between IFC file size and semantic query
workload by scaling the RDF target population to 2,000 flights and 32,898
triples, while separately testing nested subsets of four, eight, and 14
existing rules. It provides evidence of SPARQL query-stage scaling and
selective-re-evaluation behavior on controlled synthetic graphs. It does not
establish scalability for arbitrary IFC entities, large geometric
representations, all possible SHACL constraints, more than 14 rules, multiple
simultaneous changed components, or independently collected projects. The
synthetic 49-flight graph is calibrated to reported entity counts but is not a
reproduction of the confidential IFC. No pySHACL results are available from
the recorded run, and the benchmark is not an end-to-end IFC or GUI performance
test. The confidential model's unit-provenance issue remains unresolved and is
not corrected by this synthetic benchmark.
