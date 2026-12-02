# v1.2.1 - Evidence and documentation release

Version-specific DOI: https://doi.org/10.5281/zenodo.24752148

## Changes

- Added the December 2 component-level reproducibility records.
- Added the recovered historical rc6 post-repair console transcript.
- Verified all three corrected IFC fixture hashes.
- Updated citation metadata for all four authors.
- Updated provenance documentation and checksum manifests.

## Component-level verification

- 14/14 targeted tests passed.
- 96/96 full regression tests passed.
- 72/72 controlled IFC mutation cases completed.
- 84/84 required component transitions captured.
- Zero missed transitions.
- One masked transition.
- 223 candidates out of 852 exhaustive pair opportunities.
- 73.83 percent candidate-set reduction.
- 72/72 SPARQL and SHACL reconstruction agreement.

Execution source commit:
61d5fecf0807ba550ef5b4bc92e162bd9cd18141

## Historical evidence

The recovered rc6 post-repair transcript confirms three
fixture repairs, 29/29 targeted tests and 82/82 full tests.

The original pre-repair failure transcript remains unavailable.

The historical JSON and CSV mutation results correspond to
submission Data Files D1 and D2, respectively.

## Preservation

This release does not introduce new computational methods.
Historical timing records and earlier released snapshots
are preserved.

The previous v1.2.0 release remains identified by
https://doi.org/10.5281/zenodo.24709093.

## Limitations

Independent regulatory validation was not performed.
The nonpublic IFC model and detailed diagnostic are excluded.
Candidate reduction must not be interpreted as runtime speedup.

Software and ontology: MIT.
Synthetic data and documentation: CC BY 4.0.
See LICENSES.md.

Confirm public archive availability, creators, licensing and
deposited file integrity before manuscript submission.
