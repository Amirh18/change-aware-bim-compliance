# v1.2.2 - Current release context

Version-specific DOI: https://doi.org/10.5281/zenodo.24927018

See [v1.2.2 release documentation](RELEASE_V1.2.2.md).

- Integrated timing experiment completed.
- All 2,880 measured timing records archived.
- All 96 existing regression tests passed.
- Original computational implementation preserved.
- Previous releases and historical evidence preserved.

The previous release documentation follows unchanged.

---

# v1.2.1 - Current release context

Version-specific DOI: https://doi.org/10.5281/zenodo.24752148

See [v1.2.1 release documentation](RELEASE_V1.2.1.md).

- Component-level verification records archived.
- Historical rc6 repair transcript recovered.
- Four-author citation metadata synchronized.
- Previous releases and experimental evidence preserved.

Public Zenodo availability and deposited archive integrity were
verified on December 7, 2026. Both internal SHA-256 manifests passed
all 141 checksum checks. The Zenodo metadata displays MIT and
CC BY 4.0 licenses.

See [archive verification](RELEASE_CHECKLIST.md).

The published v1.2.1 archive and historical computational
results remain unchanged.

The material below is retained as historical documentation.

---

# v1.1.0 — Corrected Research Release

> **Release context (1 December 2026):** The current GitHub release is v1.2.0; author-supplied archive DOI https://doi.org/10.5281/zenodo.24709093 (external verification pending). Historical v1.1.0 was published at https://doi.org/10.5281/zenodo.24518101. See [current release documentation](RELEASE_V1.2.0.md). Historical statements below describe their original development stage, not the current publication status.

This release supersedes the original v1.0.0 research implementation for the corrected synthetic mutation experiment. The previously published archival snapshot remains unchanged (https://zenodo.org/records/24406900).

## Changes

- Corrected Rule 13 to use a dedicated `LandingHandrail` class and height above the landing walking level. Generic railing height is not a substitute. IFC extraction, RDF mapping, rule logic, mutation protocol, and regression tests were updated accordingly.
- Corrected procedural baseline aggregation to prioritize FAIL over PASS.
- Improved illustrative MEP terminology, missing-measurement handling, and GUI presentation. These extensions are not independently validated semantic or regulatory constraints.
- Replaced the recorded synthetic experimental results with the corrected 2026-11-22 JSON and CSV files.
- Added the 2026-11-24 UTC baseline diagnostic and final 72-case computational verification results.
- Preserved the recorded M050 GUI discrepancy and all research limitations.
- Preserved the original synthetic IFC fixture bytes and existing licenses.
- Updated reproducibility documentation and the SHA-256 file manifest.
- Excluded third-party IFC models, private extracts, virtual environments, and temporary files.

## Computational Verification

All targeted regression tests passed in the local research environment, including the dedicated Rule 13 IFC mutation tests and illustrative MEP regression tests.

The final 72-case outcome-only verification was completed on 2026-11-24 UTC using one timing repetition per method and case. All non-timing case outcomes matched the corrected 30-repetition experiment recorded on 2026-11-22.

The final verification results are available at `data/results/final_verification_72.json`.

The corrected 30-repetition experiment remains the primary source of the reported performance statistics. The subsequent outcome-only verification does not replace the recorded timing benchmark.

## Research Limitations

The experimental results establish computational consistency within the controlled synthetic mutation protocol. They do not establish independently validated regulatory compliance or reproduce the nonpublic external-model experiments.

See `REPRODUCTION_VALIDATION.md` for detailed verification results and experimental limitations.

## Archival Status

The original v1.0.0 Zenodo record is preserved for provenance. A corresponding version-specific Zenodo archive for v1.1.0 is pending publication.

## Unreleased research extension: ontology-driven dependency selection

- Added rule dependency metadata for the 14 active semantic rules to `stair_ontology.ttl`.
- Added `dependency_engine.py` to select affected rule/focus-node pairs from baseline/proposal RDF graph deltas.
- Added direct-property, derived-property, subclass/reclassification, parent-flight cardinality, and prototype storey-aggregation dependencies.
- Integrated ontology-driven selection into `ChangeImpactAnalyzer` for Rules 1-14; the illustrative Python MEP rules 16-18 remain on their separate legacy pathway.
- Added graph-level move/add/remove experiments for Rules 9 and 10. Nine synthetic cases across 20, 100, and 500 unrelated stairs reported zero missed status transitions or eligible entity additions/removals, zero disagreement with the production SPARQL queries on eligible complete targets, and 80.00%-99.41% per-case candidate-set reduction (98.265% aggregate).
- Added a static regression audit that parses all 14 active SPARQL queries and checks that graph predicates declared in the ontology are covered by each rule's dependency metadata.
- Added conservative handling for ambiguous multiple-parent flight relationships and inconsistent materialized `hasFlight` reverse links; such contexts are reported as unresolved rather than forced into a single-/multi-flight classification.
- Kept the legacy parameter-map analyzer available to the 72-case reproduction runner so the archived v1.1.0 GUI-comparator results are not silently changed; the current GUI uses the ontology-driven selector for Rules 1–14.
- These figures are candidate-set reductions, not runtime speedups, and are not regulatory ground truth. The metadata is curated and the guarantee is conditional on its completeness. See `docs/DEPENDENCY_SELECTION.md`.
- This work is unreleased and does not alter the previously deposited v1.1.0 archive.


## Working Approach A package (v1.2.0-rc1; unreleased)

This working package builds on the v1.1.0 baseline and adds the ontology-driven
dependency selector, cross-rule property-dependency regression, and Rule 9/10
structural-change study. It has no version-specific Zenodo DOI yet. The full
IFC/SHACL regression suite must be run in the pinned Python 3.11.1 environment
before release. Do not cite the v1.0.0 or v1.1.0 archive DOI for this extension.


## Working Approach A package (v1.2.0-rc2; unreleased)

- Added a source-aware regulatory audit based on the supplied INSO 2021 PDF.
- Distinguished Rule 3 as a definition/classifier and Rule 5 as advisory design guidance rather than a mandatory binary compliance rule.
- Added explicit spiral-stair/single-flight gating and mutually exclusive 16/22-riser exception handling for Rules 6-8.
- Added a separate `regulatory_applicability.py` pre-evaluation module and 10 unit tests; it does not alter the legacy 72-case formula-level benchmark.
- Added ontology annotations for normative force, source clauses, regulatory context modes, and incompleteness notes.
- Documented that Rules 10 and 11 are only partially represented by the old numeric formulas, and that OSHA §1926.1052(c)(7) must be distinguished from (c)(6).
- The supplied INSO PDF leaves the standard-number and approval-date fields blank; obtain an issued/catalogue-verified copy before final bibliography submission.
- Targeted regression set passed: 24 tests. Full repository test collection could not be completed in this environment because `ifcopenshell` is not installed; run the full suite in the pinned project environment before release.
- These changes do not constitute independent expert adjudication or establish regulatory accuracy. The expert-validation worksheet must be completed by qualified expert assessors before reporting expert-versus-software agreement.


## Working Approach A package (v1.2.0-rc3; unreleased)

- Added a five-pattern compound multi-component graph-change experiment, evaluated at 20, 100, and 500 unrelated single-flight stair background sizes (15 scenario-size runs).
- Patterns cover flight moves with dimension-property edits, flight addition, flight removal, multi-railing role reclassification, and a coordinated proposal combining structural and property changes across several components.
- Compared ontology-driven candidate selection with exhaustive before/after evaluation of all 14 active SPARQL rule targets. Across 28,449 exhaustive eligible rule-instance pairs, 234 candidates were selected; 186 required changes were captured with zero misses, 48 conservative extra candidates, 99.1775% aggregate candidate-set reduction, and 79.4872% candidate precision.
- Added `src/run_compound_change_study.py`, `tests/test_compound_change_study.py`, and JSON/CSV results under `data/results/`.
- The new experiment is synthetic RDF graph evidence, not IFC parsing of compound edits, independent project samples, regulatory ground truth, geometry collision checking, or runtime speedup.
- This is an unreleased working extension; no version-specific Zenodo DOI is assigned. The pinned Python 3.11.1 IFC/SHACL suite remains a release gate.


## Unreleased Approach A working candidate — v1.2.0-rc4

- Added `src/run_scalability_study.py` and `tests/test_scalability_study.py` for a controlled semantic RDF graph-size benchmark.
- Scaled the number of stair-flight targets from 49 to 2,000 while keeping the 14 production SPARQL rules fixed. The 49-flight reference graph matches the reported entity counts of 17 stairs, 59 railings, and 26 storeys; it is synthetic and is not the confidential IFC.
- The largest synthetic graph contains 32,898 triples, approximately 28.8 times the 1,144 triples reported for the confidential IFC graph.
- The ontology-driven selector returned eight candidates and captured all four required status transitions at each scale point, with zero missed transitions and full/selective SPARQL parity on selected pairs.
- At 2,000 flights, the median full 14-query SPARQL time was 2.256 s and the selective pipeline (including selector overhead) was 0.745 s (3.03×) in the final three-repetition run.
- Added JSON/CSV results and a detailed protocol in `docs/SCALABILITY_STUDY.md`.
- The recorded run is SPARQL-only in Linux/Python 3.13.5/RDFLib 7.5.0 because pySHACL was unavailable. No SHACL timing is claimed; repeat in the pinned research environment before final publication.
- Added a separate rule-count sensitivity experiment using representative nested subsets of 4, 8, and 14 existing production rules at 49, 500, and 2,000 flights. The 4-rule subset is Rules 1, 2, 11, and 13; the 8-rule subset adds Rules 3, 4, 12, and 14; the 14-rule subset is the full active set. No new rule expressions are introduced.
- At 2,000 flights, the 4-, 8-, and 14-rule full/selective-pipeline ratios were 0.87×, 1.74×, and 3.03×, respectively. The 4-rule selective path was slower because selector overhead exceeded the reduced query workload; this is retained as an important boundary condition.
- The benchmark excludes IFC parsing, serialization, RDF construction, GUI latency, and report generation; it does not validate independent IFC projects.
- This package remains unreleased; the prior Zenodo DOI must not be reused for these changes.

- Added rule-set-size sensitivity over nested representative subsets of the existing 14-rule dictionary: Rules 1, 2, 11, and 13; Rules 1–4 and 11–14; and all 14 rules. The nine combinations at 49, 500, and 2,000 flights had zero missed required changes. The four-rule selective path was slower than exhaustive querying at 500 and 2,000 flights, so no universal speedup is claimed.
