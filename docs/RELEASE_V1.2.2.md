# v1.2.2 - Integrated timing and submission evidence

Version-specific DOI: https://doi.org/10.5281/zenodo.24927018

Previous release: v1.2.1
Previous DOI: https://doi.org/10.5281/zenodo.24752148

## Changes

- Added the integrated IFC-to-component-report timing runner.
- Archived all 72 controlled mutation timing records.
- Archived 2,880 raw measurements and 144 configuration summaries.
- Archived the final 96-test regression XML.
- Updated citation metadata and reproducibility documentation.
- Updated SHA-256 integrity manifests.
- Preserved all original rule expressions, computational methods,
  historical experimental records and previous releases.

## Experimental findings

All 72 controlled mutation cases completed for both engines.
All measured repetitions passed report reconstruction parity.

| Metric | SPARQL | SHACL |
| --- | ---: | ---: |
| Exhaustive median runtime (s) | 0.779 | 0.947 |
| Selective median runtime (s) | 0.720 | 0.870 |
| Median case-level speedup | 1.087 | 1.090 |
| Median runtime reduction (%) | 7.96 | 8.23 |
| Cases with faster selective median | 72/72 | 72/72 |

Runtime columns are medians of case-level median runtimes.
Speedup and percentage reduction are computed by case
before aggregation.

## Provenance

Benchmark execution commit:
e0c2b4b42bfb506c0821ad1f45664fdd041e590a

Environment: Python 3.11.1, IfcOpenShell 0.9.0.post1,
RDFLib 7.6.0 and pySHACL 0.40.2 on Windows.

Final regression verification:
96 passed, zero failures, errors or skipped tests.

Evidence:
../data/results/integrated_validation_2026-12-07/

## Limitations

The experiment measures saved proposal IFC processing through
complete in-memory formula-state reporting, with baseline
preparation recorded separately.

It excludes proposal generation, GUI display, disk serialization,
independent regulatory validation and integration of the separate
regulatory-profile and strict-unit diagnostic pathways.

The 72 mutations derive from one synthetic IFC fixture.
The nonpublic IFC model and its detailed diagnostic are excluded.

## Licensing

Software and ontology: MIT.
Original synthetic data, results and documentation: CC BY 4.0.
See LICENSES.md for file-specific terms.

The Zenodo DOI is reserved before release packaging.
Publication and deposited-file verification are recorded separately.
