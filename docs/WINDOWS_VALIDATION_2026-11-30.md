# Author-executed Windows validation — 2026-11-30

> **Release context (1 December 2026):** This is the original rc4 benchmark provenance. Its timings remain attributed to rc4 rather than v1.2.0. See [current release documentation](RELEASE_V1.2.0.md). Historical statements below describe their original development stage, not the current publication status.

**Status:** rc4 validated working snapshot; unreleased. The audit checks submitted reports, not a second independent execution. The original source archive and original fixtures are preserved; the exact repaired historical mutation runner is included. Production selector, ontology, rule formulas and SHACL code were not changed after the author run.

The author executed the benchmark on 30 November 2026 using Windows 10 (build 16299), Python 3.11.1 (64-bit), RDFLib 7.6.0 and pySHACL 0.40.2, on an Intel64 Family 6 Model 69 processor with four visible logical CPUs. Memory size was not recorded. The Windows benchmark supersedes the earlier Linux SPARQL-only pilot as the manuscript performance record; results from the two environments are not pooled.

The repaired historical comparator was rerun on 30 November 2026 in the pinned Windows environment. All 36 pytest tests passed, the three standalone regression scripts passed, and all 72 IFC mutation cases reproduced the archived v1.1.0 non-timing case fields, including M050/Rule 1. No protocol mismatch, execution error, missed class-scoped outward transition or SPARQL–SHACL disagreement was recorded. Two distributed IFC fixtures also reproduced all 28 outward model-rule classifications across procedural, SPARQL and SHACL paths. The original 30-repetition timing results remain the historical timing record; the new one-repetition 72-case run verifies outcomes rather than replacing those timings. The repaired runner restores the original parameter dependency map locally for its legacy comparator, not the current ontology-driven GUI. The 72-case rerun therefore does not independently validate the new selector on all IFC cases.

Full SPARQL evaluation executes the selected production queries on the proposal graph; the selective SPARQL pipeline includes graph-delta selection and VALUES-restricted queries. The SHACL arms use the corresponding production queries in class-targeted or targetNode-scoped shapes. Both include shape construction, graph copying and containment preparation, RDFS inference, pySHACL validation and result parsing; the selective arm additionally includes dependency selection. One untimed warm-up per SHACL arm precedes three timed repetitions, executed in full-then-selective blocks. Timings are medians. IFC parsing, serialization, initial RDF construction, exhaustive reference-status computation, baseline-cache construction, result reconstruction and interface rendering are excluded. The exhaustive SPARQL status map determines required changes. Full SHACL violation pairs are compared with full direct SPARQL violation pairs, and selective SHACL violation pairs with the full SHACL set restricted to selected pairs; these checks use the last timed outcomes, not independently labeled regulatory ground truth.

The benchmark evaluates a single focal flight edited in four properties, synthetic graphs and at most 14 existing rules. It does not evaluate arbitrary IFC entities, change-set size scaling, geometry-intensive constraints, independent projects, complete IFC-to-report latency or arbitrary SHACL engines. Candidate coverage is measured against the exhaustive SPARQL status reference; SHACL parity concerns raw violation pairs, not complete reconstructed reports. Only three timed repetitions per arm were retained, with nonalternating timing blocks; parity is recorded for the last timed outcomes. The JSON retains timing samples, violation counts and Boolean comparisons but not the complete violation URI sets for independent retrospective set comparison. No statistical superiority test or hardware-wide performance claim is made.

## Primary results

| Flights | Triples | SPARQL full / selective (s) | Ratio | SHACL full / selective (s) | Ratio |
|---:|---:|---:|---:|---:|---:|
| 49 | 1,205 | 0.295 / 0.174 | 1.69× | 10.209 / 0.603 | 16.92× |
| 100 | 2,032 | 0.427 / 0.207 | 2.06× | 24.083 / 0.939 | 25.66× |
| 250 | 4,471 | 0.761 / 0.285 | 2.67× | 55.294 / 1.965 | 28.14× |
| 500 | 8,530 | 1.311 / 0.434 | 3.02× | 98.713 / 3.438 | 28.71× |
| 1,000 | 16,654 | 2.371 / 0.773 | 3.07× | 195.515 / 6.768 | 28.89× |
| 2,000 | 32,898 | 4.597 / 1.561 | 2.94× | 394.492 / 13.641 | 28.92× |

At all six graph sizes eight candidates cover four required changes, with four extra and no missed. The candidate denominator includes non-applicable and insufficient-information target-rule pairs. SHACL agreement means full SHACL versus full direct SPARQL violation pairs and selective SHACL versus the full violation set restricted to selected pairs. The nine sensitivity points are separate runs (three overlap the scale series), not 15 unique configurations or independent projects.

## Provenance

- Before repair mutation runner SHA-256: `0a0219f2aff721b6c24d672127dd0e9709b7045c9b11241ac11f592ffb375371`.
- After repair SHA-256: `62d0e2323fd0b4430551490f0c7001f6a96aea280ff4633713f2b8e6f66c243f`.
- The user-submitted validation ZIP was audited against the distributed source package and historical final verification. The pytest XML copy removes the machine hostname. The user should retain the original ZIP privately. Standalone check outputs were provided as console text, not separately logged in the ZIP. No automated Windows validator transcript was supplied.
- Raw Windows JSON and CSV outputs, environment requirements and offline audit: `data/results/windows_2026-11-30/`. Historical Linux pilot outputs remain separately labeled in the README.
- Regulatory expert worksheets are uncompleted; historical M050 remains unresolved at component level. The confidential project is excluded. No new DOI or public release is claimed.

## Reproduction in PowerShell (from root)

```powershell
.\ci\setup_windows.ps1 -PythonExe "C:\PATH\TO\Python311\python.exe"
.\.venv\Scripts\Activate.ps1
New-Item -ItemType Directory -Force artifacts | Out-Null
python -m pytest -v --junitxml=artifacts/pytest-results.xml
python tests/test_rule_regressions.py
python tests/test_rule13_ifc_mutations.py
python tests/test_mep_illustrative.py
python src/run_mutation_study.py --limit 72 --timing-repetitions 1 --out artifacts/full_ifc_shacl_72case.json
python src/run_ifc_baseline.py --models data/fixtures/stair_mep_mutation_base.ifc data/fixtures/stair_mep_illustrative_pass.ifc --out artifacts/full_ifc_shacl_baseline.json
python src/run_scalability_study.py --flights 49 100 250 500 1000 2000 --rule-counts 14 --repetitions 3 --engine both --out artifacts/scalability_shacl_graph_size.json --csv artifacts/scalability_shacl_graph_size.csv
python src/run_scalability_study.py --flights 49 500 2000 --rule-counts 4 8 14 --repetitions 3 --engine both --out artifacts/scalability_shacl_rule_sensitivity.json --csv artifacts/scalability_shacl_rule_sensitivity.csv
python ci/validate_rc4_outputs.py --scale artifacts/scalability_shacl_graph_size.json --rule-sensitivity artifacts/scalability_shacl_rule_sensitivity.json --mutation-72 artifacts/full_ifc_shacl_72case.json --baseline artifacts/full_ifc_shacl_baseline.json
```
