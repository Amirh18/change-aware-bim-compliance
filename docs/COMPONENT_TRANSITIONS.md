# Component-level state transitions (rc7 candidate)

> **Release context (1 December 2026):** This records the historical rc7 implementation and protocol now included in v1.2.0. The final Windows update at the end of this file supersedes earlier pending-result statements (14/14 targeted, 96/96 full, 72/72 cases, 84/84 required changes, zero misses). See [current release documentation](RELEASE_V1.2.0.md). Historical statements below describe their original development stage, not the current publication status.

## Technical motivation

Model-level rule aggregation can hide a change on an individual component. The archived Windows M050 result reports aggregate changes for Rules 3, 5 and 10; the historical GUI comparator also reports Rule 1. Rule 1 is FAIL in both aggregate snapshots. Do not equate aggregate FAIL-to-FAIL with identical component states, or label disappearance of an evaluable failure as physical correction. The historical comparator's extra Rule 1 outcome is retained in its archived record.

## Implementation

`src/run_component_transition_study.py` is an additional controlled IFC experiment, not the existing GUI, profile evaluator or strict unit diagnostic. It uses the original mutation protocol and procedural IFC extraction (including its original explicit millimetre assumption on generated copies). It generates one baseline IFC per case and modifies a copy to preserve the identity of the synthetic sibling. It maps extracted RDF individual URIs to IFC GlobalIds, rejecting missing or duplicate IDs instead of matching heuristically. Stable IDs are required; identity resolution across arbitrary exports is not claimed. The formulas and prechecks are the existing 14-rule numerical benchmark. SHACL uses targetNode shapes on prechecked eligible targets for both exhaustive and selective evaluation, not the class-targeted timing experiment. Shared prechecks mean agreement is computational, not independent regulatory validation.

Each state map is indexed by (rule ID, focus node). Four formula states are preserved; NOT_TARGETED denotes absence of a pair, not a fifth compliance result. Required changes are all unequal statuses over the union of baseline and proposed target inventories, including creation/removal of inapplicable or incomplete rows. A transition is masked when the corresponding aggregate rule detail is unchanged. ENTERED_FAIL means any transition into FAIL, including from unknown or absent; FAIL_TO_PASS is distinct from FAIL_TO_UNKNOWN, FAIL_TO_NOT_APPLICABLE and FAIL_TO_NOT_TARGETED. Only FAIL_TO_PASS indicates an encoded failure changed to PASS; even that is not expert certification.

The candidate set is the union of ontology selector outputs and the symmetric difference of explicit target inventories. This extra inventory step retains report additions/deletions that a selector pruning always-inapplicable pairs can omit. Raw selector misses and misses after inventory augmentation are separately recorded. Selective evaluation executes only selected eligible queries/shape targets, but prechecks and inventories can scan the graph. The reconstructed report retains baseline rows outside the selection, deletes selected rows and replaces them with their proposal states. Compare that complete reconstructed map against exhaustive proposal evaluation. No timing claims are made. Both full and selective SHACL use the existing formulas; SHACL parity and reconstruction are recorded separately.

Rule 9 metadata now also declares hasFlight because its single-flight precheck checks inverse-link consistency. An inverse-only edit regression verifies both Rules 9 and 10 are selected. This adds one TBox triple. The exact pre-change ontology is retained at `data/provenance/stair_ontology_rc6.ttl` (software license MIT). Historical timing records refer to their original rc4 ontology and source; use that validated package for exact replay of those measurements. Do not silently relabel old results as rc7 experiments.

## Observed development results

Python 3.13.5 / RDFLib 7.5.0 (see JSON environment record): 13 new graph tests passed; the actual IFC/SHACL M050 test was skipped because IfcOpenShell/pySHACL are unavailable. Across the collected dependency-independent suite (excluding two standalone modules that import IfcOpenShell at collection), 81 tests passed and 15 were skipped. A complete unfiltered local pytest invocation was blocked by the missing IfcOpenShell dependency. No actual IFC/SHACL rc7 results are claimed yet.

`data/results/component_transition_rdf_demo.json` contains four observed SPARQL graph demonstrations: M050 surrogate 4 transitions / 1 masked / 4 candidates; new failure 1 / 1 / 4; failure to PASS 1 / 1 / 4; violation identity swap 2 / 2 / 8. Total 8 transitions, 5 masked, no missed required changes and reconstructed report parity in all four. This deliberately selected demonstration is not an estimate of masking frequency across real projects. The M050 surrogate reproduces the protocol's 125 mm focal rise, 250 mm tread, 20 risers and the sibling's 150 mm rise and 280 mm tread. Its focal Rule 1 is FAIL (500 mm) -> INSUFFICIENT_INFORMATION while the sibling remains FAIL (580 mm). The actual IFC experiment must confirm this.

## Pinned Windows validation (run from rc7 root)

1. Reuse rc4 Python 3.11.1 virtual environment; create `artifacts` directory.
2. `python -m pytest -v tests/test_component_transition_study.py --junitxml=artifacts/pytest-components.xml` (target: 14 pass, no skips).
3. `python src/run_component_transition_study.py --cases M050 --out artifacts/component_m050.json` (default SHACL enabled). Inspect the transition CSV: verify the focal Rule 1 FAIL -> INSUFFICIENT_INFORMATION, sibling FAIL -> FAIL in full state rows, aggregate FAIL -> FAIL, no missed pairs and reconstruction agreement. If any gate fails, retain and inspect the output rather than changing the expectations.
4. `python src/run_component_transition_study.py --cases all --out artifacts/component_72.json` (target 72 complete; compare aggregates to archived Windows outputs, all required pairs selected by augmented selection, full and reconstructed SPARQL/SHACL status agreement). Do not predict aggregate counts or masking rates before execution. Both JSON and CSV are produced. `--no-shacl` is only a development option, not acceptable as the final dual-engine run.
5. `python -m pytest -v --junitxml=artifacts/pytest-rc7.xml` (target 96 pass, no skips). Retain all outputs and upload the new shareable records. No confidential file is needed for this experiment.

## Historical development-stage summary of graph findings

The revised comparison treats the rule–component pair as the basic unit of evaluation. Changes are detected over the union of the baseline and proposal target inventories, distinguishing missing inputs from nonapplicability and absent targets. The dependency-selected set is augmented by target-inventory changes to support complete report reconstruction. The baseline report is updated only at selected pairs and compared with an exhaustive evaluation of the proposal. This prevents unchanged aggregate rule statuses from concealing changes in individual components. Four controlled RDF demonstrations yielded eight pair-level transitions, five of which were masked by unchanged aggregate detail; all eight were selected and all reconstructed SPARQL state maps matched exhaustive evaluation. The M050 RDF surrogate exhibited a masked FAIL-to-INSUFFICIENT_INFORMATION transition, not a newly introduced or corrected physical violation. Actual IFC/SHACL results and the frequency of masked transitions in the 72-case protocol must be inserted after Windows verification.


## Prior validation provenance

The author reported on Windows that rc5 targeted tests passed 28/28 and full pytest 53/53; corrected rc6 tests passed 29/29 and full pytest 82/82, with parity on 14 synthetic IFC fixtures. This rc7 archive includes the exact three corrected unit fixtures (hashes match the author's repair transcript), not the malformed versions in the initial rc6 ZIP. Private model summary supplied in chat: project factor 1, 49 rise and 49 tread conflicts with 304.8 ratio hints, 49 unresolved nosing, 49 resolved riser counts, 59 resolved railing heights, 59 missing landing heights. 490 formula-level R1–10 rows: 145 PASS, 2 FAIL, 294 insufficient, 49 N/A; status parity true. These are transcribed reported results, not raw reports in this archive. Keep the actual private report local and archive the anonymized summary separately. GUI integration of the profile/unit/report-reconstruction pathways and independent expert assessments remain pending. No new DOI or remote release has been created.

## Author-reported Windows validation update (30 November 2026)

The later Windows console record supersedes the earlier development-stage statements about pending IFC execution. 14 targeted tests passed in 12.25 s; 96 total tests passed in 44.19 s. All 72 controlled IFC cases completed, with 852 exhaustive pair opportunities, 223 candidates, 84 required changes, 139 unchanged candidates, zero missed changes, and 72/72 reconstruction and parity checks. M050 Rule 1 was FAIL -> INSUFFICIENT_INFORMATION while the aggregate remained FAIL. The earlier development results remain historical. The original component JSON/CSV and pytest XML were not available during this packaging step; do not describe the console record as a raw data audit. No independent regulatory assessment was performed.

## Reproducibility verification ? 2 December 2026

The Windows verification run reproduced the previously
reported November 30 component-level findings.

- Targeted tests: 14/14 passed.
- Full regression suite: 96/96 passed.
- IFC mutation cases: 72/72 completed.
- Required transitions: 84.
- Selected candidates: 223 of 852 exhaustive pairs.
- Missed transitions: 0.
- Extra candidates: 139.
- Masked transitions: 1.
- Candidate reduction: 73.83%.
- SPARQL reconstruction agreement: 72/72.
- SHACL status agreement: 72/72.
- SHACL reconstruction agreement: 72/72.
- Historical aggregate agreement: 72/72.

Execution commit:
61d5fecf0807ba550ef5b4bc92e162bd9cd18141

The machine-readable records and provenance are available in
`data/results/component_validation_2026-12-02/`.

These records supersede the earlier evidence-availability
limitation for component-level computational verification,
but are not the original November 30 raw outputs.
Independent regulatory validation was not performed.
