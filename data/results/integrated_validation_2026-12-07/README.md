# Integrated IFC-to-component-report benchmark

## Experimental provenance

Execution date: December 7, 2026.

Execution commit:
e0c2b4b42bfb506c0821ad1f45664fdd041e590a

The experiment was executed with a clean Git working tree.

Environment:
- Windows 10
- Python 3.11.1
- IfcOpenShell 0.9.0.post1
- RDFLib 7.6.0
- pySHACL 0.40.2
- pytest 9.0.2

The complete environment metadata and input SHA-256 hashes
are recorded in integrated_72_final.json.

## Experimental objective

Compare exhaustive component-level evaluation with selective
evaluation and complete state-map reconstruction, including
the processing of a saved proposal IFC.

The benchmark reuses the validated v1.2.1 computational
implementation without modifying its existing rule expressions,
dependency metadata, extraction or reconstruction methods.

## Protocol

- 72 controlled mutations derived from one synthetic IFC fixture.
- All 14 active semantic rules.
- SPARQL and SHACL evaluated separately.
- One untimed warm-up per arm and case-engine configuration.
- Ten measured repetitions per arm.
- Alternating exhaustive/selective execution order.
- 144 case-engine configurations.
- 2,880 measured timing samples.
- Identical saved proposal IFC for both comparison arms.
- Fresh proposal graph construction in each measured execution.

The baseline graph and baseline state map are prepared
separately for each case and engine.

Both measured arms include IFC extraction, RDF construction,
GlobalId-based canonicalization, formula-state evaluation and
construction of ordered complete component-report rows.

The selective arm additionally includes dependency selection,
target-inventory augmentation and report reconstruction.

Exact report parity, cross-engine agreement and coverage
of required transitions are checked outside the timed boundary.

## Reproduction command

From the repository root, using the pinned Python environment:

    python src/run_integrated_component_benchmark.py --cases all --repetitions 10 --out artifacts/integrated_72_reproduction.json

Do not overwrite the archived experimental records.

## Results

All 72 cases and all 144 case-engine configurations completed.

All measured repetitions passed the report-parity checks.

For each engine:
- 852 component-rule opportunities.
- 223 selected candidates.
- 84 required transitions.
- Zero missed required transitions.
- 73.83 percent candidate reduction.
- 72 of 72 cases with faster selective median runtime.

| Metric | SPARQL | SHACL |
| --- | ---: | ---: |
| Exhaustive median runtime (s) | 0.779 | 0.947 |
| Selective median runtime (s) | 0.720 | 0.870 |
| Median case-level speedup | 1.087 | 1.090 |
| First quartile of speedup | 1.040 | 1.043 |
| Third quartile of speedup | 1.135 | 1.141 |
| Minimum speedup | 1.005 | 1.034 |
| Maximum speedup | 1.245 | 1.516 |
| Median runtime reduction (%) | 7.96 | 8.23 |
| Median baseline preparation (s) | 0.773 | 0.938 |
| Cases with faster selective median | 72/72 | 72/72 |
| Paired repetitions with slower selective execution | 55/720 | 18/720 |

Runtime columns summarize the medians of the 72 case-level
median runtimes. Speedup is calculated separately for each
case before aggregation. Quartiles use linear interpolation.

## Interpretation

The integrated benchmark demonstrates a modest runtime
benefit under the tested synthetic proposal-processing
conditions while preserving complete component-state maps.

The median IFC-to-graph processing share of measured runtime
was approximately:

- SPARQL exhaustive: 82.75 percent.
- SPARQL selective: 89.59 percent.
- SHACL exhaustive: 67.75 percent.
- SHACL selective: 73.87 percent.

IFC processing therefore limits the integrated performance
benefit achievable through selective rule evaluation alone.

The historical graph-scale validation-stage timing results
are preserved and must not be pooled with this experiment.

## Limitations

The timing boundary excludes proposal file generation,
baseline caching, initial module loading, exhaustive parity
verification, disk report serialization and GUI display.

Regulatory-profile evaluation and strict dimensional
normalization remain separate research implementations.

The 72 mutations are not 72 independently collected projects.
These results do not establish independently adjudicated
regulatory accuracy, universal performance improvements,
or operational reductions in construction rework or cost.

## Archived files

- integrated_72_final.json: complete experimental record.
- integrated_72_final.csv: 2,880 raw timing measurements.
- integrated_72_final.summary.csv: 144 configuration summaries.
- SHA256SUMS.txt: file integrity manifest.

The original experimental outputs are retained unchanged.

Research data and documentation: CC BY 4.0,
subject to the file-specific licensing terms in LICENSES.md.


## Final regression verification - December 7, 2026

The complete existing regression suite was executed in the
pinned Windows research environment after adding the
integrated timing benchmark and staging its experimental evidence.

- Tests collected: 96.
- Tests passed: 96.
- Failures: 0.
- Errors: 0.
- Skipped: 0.
- Console-reported duration: 39.26 seconds.
- Execution HEAD: e0c2b4b42bfb506c0821ad1f45664fdd041e590a.

The original computational implementation and existing
regression tests remain unchanged relative to v1.2.1.

The original machine-readable JUnit XML report is archived
as pytest-v1.2.2.xml.
