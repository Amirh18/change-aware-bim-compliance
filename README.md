# Change-Aware BIM Compliance Checking

**Code and synthetic IFC reproducibility package** for the manuscript:

> **Change-Aware BIM Compliance Checking: A Semantic Knowledge-Graph Framework for Pre-Commit Rule Re-evaluation**
>
> Amirhossein Asgari · Hosein Taghaddos · Amirmohammad Ramezanianpour · Naimeh Sadeghi

This is the **v1.2.2 research reproducibility package**.

Version-specific Zenodo DOI: [10.5281/zenodo.24927018](https://doi.org/10.5281/zenodo.24927018).

This release adds an integrated IFC-to-component-report timing
benchmark while preserving the original computational methods
and historical experimental evidence.

It includes the December 2 component-level verification
records, the recovered historical rc6 repair transcript,
updated provenance documentation and four-author citation metadata.

The previous v1.2.0 release and its DOI
https://doi.org/10.5281/zenodo.24709093 are preserved.

See [v1.2.2 release documentation](docs/RELEASE_V1.2.2.md).
The previous v1.2.1 release remains available at https://doi.org/10.5281/zenodo.24752148.
The externally supplied IFC model is not included.
The public v1.2.1 archive was verified on December 7, 2026. See [release verification](docs/RELEASE_CHECKLIST.md).

**Submission context:** The manuscript is prepared for its initial journal submission. Development notes and historical candidate labels refer to internal research preparation, not journal peer review. Topic-based documentation on `main` replaces earlier internal-draft labels; the published v1.2.0 tag and archived evidence remain unchanged. The retained `data/provenance/stair_ontology_rc6.ttl` is an unmodified historical development snapshot; any internal development labels within it are not journal feedback.

## Repository layout

```text
change-aware-bim-compliance/
├── README.md                    Project overview and reproduction instructions
├── CITATION.cff                 Machine-readable citation metadata
├── LICENSE                      MIT license for software and ontology
├── LICENSE-DATA-CC-BY-4.0.md    CC BY 4.0 license for synthetic data
├── LICENSES.md                  File-by-file license scope
├── requirements.txt             Recorded core dependency versions
├── requirements-test.txt        Pinned pytest test runner
├── src/
│   ├── run_mutation_study.py      Main 72-case mutation and checking experiment
│   ├── run_ifc_baseline.py        Whole-model baseline checker
│   ├── benchmark_full_pipeline.py Wall-clock baseline benchmark
│   ├── ifc_extractor.py          Procedural IFC attribute extractor
│   ├── compliance_gui.py         GUI and rule implementations
│   ├── rdf_mapper.py             IFC-to-RDF mapping
│   ├── semantic_checks.py        SPARQL status classification
│   ├── regulatory_applicability.py Source-aware applicability/interpretation gate (separate from legacy benchmark)
│   ├── dependency_engine.py      Ontology-driven affected-rule selection
│   ├── run_dependency_study.py   Rule 9/10 structural dependency experiment
│   ├── run_compound_change_study.py Five compound multi-component graph-change patterns
│   ├── run_scalability_study.py   Controlled RDF graph-scale benchmark
│   ├── profile_check.py          Explicit regulatory-profile evaluator
│   ├── ifc_unit_check.py         Strict read-only IFC unit diagnostic
│   ├── run_component_transition_study.py  Component-level reconstruction experiment
│   └── stair_ontology.ttl        OWL ontology (SHACL shapes are constructed in compliance_gui.py)
├── tests/
│   ├── test_rule_regressions.py   Targeted regression checks
│   ├── test_rule13_ifc_mutations.py IFC-level Rule 13 checks
│   ├── test_dependency_engine.py Ontology-driven selection and GUI-integration tests
│   ├── test_dependency_coverage.py Cross-rule property/missing-value coverage test
│   ├── test_dependency_metadata_consistency.py Ontology/query metadata consistency audit
│   ├── test_mep_illustrative.py  Illustrative MEP checks
│   ├── test_compound_change_study.py Compound graph-change regression
│   ├── test_scalability_study.py   Graph-scale and selective-query parity tests
│   ├── test_regulatory_applicability.py  Source-aware applicability tests
│   ├── test_profile_check.py      Regulatory-profile tests
│   ├── test_ifc_unit_check.py     IFC unit tests
│   └── test_component_transition_study.py  Component-transition tests
├── data/
│   ├── profile_demo/             Synthetic profile examples
│   ├── unit_demo/                Synthetic IFC unit fixtures
│   ├── provenance/               Historical ontology
│   ├── fixtures/
│   │   ├── stair_mep_mutation_base.ifc
│   │   └── stair_mep_illustrative_pass.ifc
│   ├── protocols/
│   │   └── mutation_cases_72.json
│   └── results/
│       ├── mutation_results_72_repetitions30.json
│       ├── mutation_results_72_repetitions30.csv
│       ├── baseline_final_check.json
│       ├── dependency_study.json
│       ├── dependency_study.csv
│       ├── compound_change_study.json / .csv
│       ├── scalability_study.json / .csv (historical pilot)
│       ├── windows_2026-11-30/   Original rc4 Windows records
│       ├── author_reported_2026-11-30/  Labeled later evidence summaries
│       └── component_transition_rdf_demo.json
└── docs/
    ├── DATA_AVAILABILITY_TEMPLATE.md
    ├── DATA_DICTIONARY.md
    ├── DEPENDENCY_SELECTION.md
    ├── REGULATORY_SOURCE_AUDIT.md
    ├── RELEASE_V1.2.0.md
    ├── RELEASE_NOTES.md
    └── REPRODUCTION_VALIDATION.md
```

## Requirements

- Python 3.11.1 (the Windows 10 research environment used for the recorded results)
- `ifcopenshell==0.9.0.post1`, `rdflib==7.6.0`, `pyshacl==0.40.2`
- A local Python environment with the required IFCOpenShell/pySHACL dependencies.
- Windows includes Tkinter; optional GUI graphics features may additionally need
  `matplotlib`, `numpy`, and `networkx` if they are used interactively.

### Install (Windows, from the repository root)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

### Run the regression tests

Install the pinned test runner in the same environment:

```powershell
python -m pip install -r requirements-test.txt
```

```powershell
New-Item -ItemType Directory -Force artifacts | Out-Null
python -m pytest -v --junitxml=artifacts/pytest-v1.2.0.xml
python tests/test_rule_regressions.py
```

### Run the IFC-level Rule 13 regression test

```powershell
python tests/test_rule13_ifc_mutations.py
python tests/test_mep_illustrative.py
```

This verifies that M061–M065 create, mutate, and remove the dedicated
`Pset_ComplianceLandingHandrail.HeightAboveLandingWalkingLevel` property,
and that the extracted RDF graph evaluates Rule 13 using that datum.

### Reproduce the synthetic mutation study

First run a small smoke test:

```powershell
python src/run_mutation_study.py --limit 2 --timing-repetitions 3 --out smoke.json
```

The dependency-aware structural-change experiment is separate from the
72 property-mutation cases. The 72-case reproduction runner explicitly retains
the legacy GUI analyzer to preserve the recorded v1.1.0 comparator; the current
interactive GUI uses the ontology-driven selector for Rules 1–14. The separate
structural experiment compares ontology-driven candidate selection with
exhaustive Rule 9/10 evaluation for flight moves, additions, and removals:

```powershell
python -m pytest -q tests/test_dependency_engine.py tests/test_dependency_coverage.py tests/test_dependency_metadata_consistency.py tests/test_compound_change_study.py tests/test_mep_illustrative.py
python src/run_dependency_study.py --unrelated-counts 20 100 500 --out artifacts/dependency_study.json
python src/run_compound_change_study.py --unrelated-counts 20 100 500 --out artifacts/compound_change_study.json
```

The Rule 9/10 experiment reports candidate-set reduction and missed transitions, not runtime speedup. A separate 11-edit graph regression exercises all 14 active rules and checks that all 21 observed SPARQL status transitions are selected. A further compound-change study applies five multi-component patterns (flight move with dimension edits; flight addition; flight removal; railing-role reclassification; and a coordinated multi-component proposal) at three background graph sizes. Across 15 graph-size runs, the selector captured 186 required rule-instance changes with zero missed required changes; aggregate candidate-set reduction was 99.18% against 28,449 exhaustive eligible pairs. These are synthetic RDF graph results, not 15 IFC projects, not IFC parsing tests, and not runtime speedups. The regression tests also parse the active SPARQL query strings and check that their graph predicates are covered by the corresponding ontology dependency declarations. Scope and limitations are documented in `docs/DEPENDENCY_SELECTION.md`.

Then execute all 72 synthetic cases, with 30 timing repetitions per case:

```powershell
python src/run_mutation_study.py --limit 72 --timing-repetitions 30 --out reproduced_72.json
```

The corrected author-executed experiment of 2026-11-22 is deposited at
`data/results/mutation_results_72_repetitions30.json` and its CSV companion.
A separate baseline diagnostic of 2026-11-24 UTC is deposited at
`data/results/baseline_final_check.json`. Timing values are observations, not exact reproducibility targets.

### Source-aware regulatory applicability

The supplied INSO 2021 draft source (issued standard number unconfirmed) was audited against the 14 formalized rules. The
new `src/regulatory_applicability.py` module provides a conservative, separate
applicability gate and source-aware evaluator. It treats Rule 3 as a definition
classifier, Rule 5 as advisory design guidance, and Rules 6-8 as spiral/single-
flight conditions with a mutually exclusive, evidence-dependent 16/22-riser
branch. It also exposes source conditions not covered by the formula-only
benchmark for Rules 10, 11, and 14. It is intentionally not wired into the
legacy 72-case benchmark, so the historical formula-level results are not
silently changed.

Run its unit tests with:

```powershell
python -m pytest -q tests/test_regulatory_applicability.py
```

The source audit and expert-review protocol are documented in
`docs/REGULATORY_SOURCE_AUDIT.md` and the fillable
`docs/EXPERT_VALIDATION_WORKSHEET.xlsx`. The existing 72-case fixture
does not identify the stair as spiral and does not encode intermediate-landing
feasibility; cases M021-M040 therefore test formula execution, not the legal
applicability of Rules 5-8. The new module requires explicit context and does not
automatically infer that context from IFC yet.

### Controlled semantic-graph scalability study

The primary benchmark is the author-executed Windows run of 2026-11-30 (Python 3.11.1, RDFLib 7.6.0, pySHACL 0.40.2), with 49–2,000 flights and 4/8/14 existing rules. At 2,000 flights and 14 rules the median full/selective ratios were 2.94× (SPARQL) and 28.92× (SHACL). All 15 configurations reported no missed required SPARQL-reference changes and both SHACL parity checks. These are synthetic RDF validation-stage measurements, not end-to-end IFC results. The legacy 72-case comparator repair reproduced every archived non-timing case field. The rc4 timing record is retained as historical evidence; later dependency metadata corrections are not retroactively included in those timings.

See `docs/WINDOWS_VALIDATION_2026-11-30.md` for protocol, exact commands, limitations and provenance. Primary raw data are in `data/results/windows_2026-11-30/`. The original `scalability_study.json/.csv`, `scalability_rule_sensitivity.json/.csv` and preliminary figure are retained as historical Linux SPARQL-only pilot evidence and must not be pooled with Windows timings. `docs/SCALABILITY_STUDY.md` describes that earlier pilot.

### Optional baseline checks

```powershell
python src/run_ifc_baseline.py --models "data/fixtures/stair_mep_mutation_base.ifc" "data/fixtures/stair_mep_illustrative_pass.ifc" --out baseline_local.json
python src/benchmark_full_pipeline.py --models "data/fixtures/stair_mep_mutation_base.ifc" --repetitions 3 --out baseline_timing_local.json
```

For optional GUI visualization, install `matplotlib`, `numpy`, and `networkx` in the same environment, then run `python src/compliance_gui.py`.

## Interpretation and research limitations

- The 72 cases are controlled modifications derived from **one synthetic IFC4 fixture**.
  They do not represent 72 independently collected projects or independent code-ground-truth labels.
- The original synthetic source omits `IfcProject.UnitsInContext`; temporary mutation
  copies explicitly assign millimetres. The source fixture is not changed.
- The synthetic mutation timing samples measure **rule evaluation on prepared RDF graphs**;
  they exclude full IFC processing and initial RDF creation.
- The earlier 18-file implementation agreement suite and the large, externally supplied
  IFC file are not distributed in this minimal package and are not independently
  reproducible from its fixtures alone.
- The actual saved-IFC comparison in the manuscript was performed on a separate, nonpublic
  model and is **not** independently reproducible here. Do not describe this archive as
  providing end-to-end reproduction of that experiment.
- Rule 13 uses a dedicated `LandingHandrail` target and `hasLandingHandrailHeight` measurement, not generic railing height.
- Rules 16–18 are illustrative Python-based MEP checks outside the 14-rule semantic experiment. Visualizations are schematic, not to scale; they do not establish geometric clearance or regulatory compliance.
- The historical M050 GUI comparator reported an extra Rule 1 change relative to aggregate rule statuses. The original outcome is retained; the component-level study explains the masked FAIL-to-insufficient-information transition without changing the historical aggregate result.
- The source-aware audit now distinguishes definitions, mandatory requirements, advisory guidance, and conditional exceptions. The new gate is not yet integrated into IFC extraction/GUI execution; actual regulatory applicability still requires project context and qualified review.
- The 72-case fixture leaves stair predefined types unset and does not encode landing feasibility, so its Rule 5-8 mutations remain formula-level tests only.
- The strict unit diagnostic detected the mixed physical-unit issue in the external model; authoritative physical measurements are still unresolved.
- `stair_mep_illustrative_pass.ifc` is an **illustrative fixture** whose compliance
  status has not been independently certified; in the latest baseline diagnostic it fails core Rules 1, 2, 3, 5 and 11. Its filename is not a regulatory endorsement.

### Additional v1.2.0 research pathways

The profile-aware, strict-unit and component-report pathways are separate research
implementations, not a fully integrated regulatory-certified GUI. See the detailed
commands and constraints in the corresponding profile, unit-normalization and component-transition documentation.

For the component-level reconstruction experiment:

```powershell
python src/run_component_transition_study.py --cases M050 --out artifacts/component_m050.json
python src/run_component_transition_study.py --cases all --out artifacts/component_72.json
```

The December 2, 2026 verification run reproduced the previously reported
Windows results: 96/96 regression tests, 84/84 required component-level
transitions, zero misses, and 72/72 full-report reconstruction agreement
for both engines.

Machine-readable JSON, CSV, pytest XML, execution-environment information,
source-commit identification and SHA-256 manifests are available in
`data/results/component_validation_2026-12-02/`.

These are newly generated verification records, not the original
November 30 raw outputs. The original rc4 Windows data are included.
Independent regulatory assessment was not performed.
Reproduce into a separate output directory rather than overwriting
archived results.

## Licensing and citation

Software and ontology: **MIT**. Original synthetic IFC fixtures, mutation definitions,
recorded results and documentation: **CC BY 4.0**. See `LICENSES.md`.

The original [v1.0.0 Zenodo record](https://zenodo.org/records/24406900) is retained for provenance; it does not contain this corrected version. Use `CITATION.cff` for source metadata. Cite v1.1.0 using its published DOI only for the historical version. For v1.2.0, use the author-supplied archive DOI [10.5281/zenodo.24709093](https://doi.org/10.5281/zenodo.24709093), subject to confirming the Zenodo record and its contents.

## Release status

- Package version: v1.2.2.
- Version-specific DOI: https://doi.org/10.5281/zenodo.24927018.
- Publication and deposited-archive verification are tracked in the release checklist.
- The previous v1.2.1 Zenodo archive was verified on December 7, 2026.

- v1.2.0 is published on GitHub (tag `v1.2.0`, commit `921c9ee4369e78d003f28f6650c1b505e40a4fd8`). Its author-supplied Zenodo DOI is https://doi.org/10.5281/zenodo.24709093; external verification is pending.
- Corrected v1.1.0 is preserved at https://doi.org/10.5281/zenodo.24518101; the old DOI does not identify v1.2.0.
- The corrected 72-case results were recorded on 2026-11-22 UTC. Subsequent baseline and MEP/Rule 13 regression checks were author-executed; the author-executed 2026-11-30 verification reproduced all 72 archived non-timing outcomes.
- The externally supplied model is excluded. Preserve existing licenses and fixture bytes.
- The previous v1.2.1 archive passed all 141 internal checksum checks.


## Historical development stages: rc4 dependency selection and regulatory context

The rc4 extension added ontology-declared dependencies for Rules 1-14, a graph-delta selector, and a separate structural-change experiment. Rule 15 is prototype-only. See `docs/DEPENDENCY_SELECTION.md`. The extension is not part of the previously deposited v1.1.0 archive. The rc4 snapshot is retained for benchmark provenance. The pinned Windows regression and benchmark reports are included; regulatory adjudication remains pending.

## Historical rc5 development stage — explicit regulatory profile selection

The validated rc4 numerical experiment and Windows output files are retained unchanged.
The new, separate RDF-linked Python profile-aware evaluator is in `src/profile_check.py`.
See `docs/PROFILE_SELECTION.md` for the supported profiles, example
commands, observed targeted tests and important scope limitations. The profile-aware
path is not the existing GUI or SHACL benchmark and is not an expert-certified legal check.
The author reported 28/28 targeted and 53/53 complete pytest tests passing on Windows (2026-11-30, Python 3.11.1). The console record was supplied; the XML should be preserved locally. No separate DOI was assigned to rc5.

## Historical rc6 development stage — strict IFC dimensional normalization

`src/ifc_unit_check.py` is a separate read-only IFC-to-RDF formula diagnostic that preserves measurement provenance and withholds unresolved/conflicting inputs. The 14 new synthetic IFC fixtures under `data/unit_demo/` exercise declared unit conversion, explicit overrides and deliberately inconsistent or missing data. See `docs/IFC_UNITS.md` for Windows commands and scope. The author reported 29/29 targeted and 82/82 complete Windows tests after correcting three synthetic fixtures, plus parity on all 14 fixtures and the private-model audit. Historical extraction, GUI, formulas and benchmark artifacts are retained.

## Historical rc7 development stage — component-level state comparison

See `docs/COMPONENT_TRANSITIONS.md`. The new runner evaluates full and selective component-level state maps and tests complete report reconstruction; IFC identity uses GlobalId. Rule 9 metadata now includes `hasFlight`; the old TBox is preserved for historical replay. The author reported 14/14 targeted and 96/96 complete pytest tests passing in the pinned Windows environment, plus 72/72 component-level IFC experiments with 84 required transitions, zero misses and full SPARQL/SHACL reconstruction agreement. M050 contains one masked FAIL-to-insufficient-information transition. These were initially console-confirmed results. Machine-readable outputs from the December 2 verification run are now included; the original November 30 outputs remain subject to historical availability limitations. The profile, strict unit and component-report paths remain separate research implementations.

## Component-level verification - 2 December 2026

The complete machine-readable evidence from the December 2
reproducibility run is available in
[data/results/component_validation_2026-12-02/](data/results/component_validation_2026-12-02/).

The run reproduced all principal component-level results:
72/72 completed IFC mutations, 84 required transitions,
223 selected candidates, 852 exhaustive pair opportunities,
zero missed transitions, one masked transition, and 72/72
SPARQL and SHACL reconstruction agreement.

All 14 targeted tests and all 96 regression tests passed.
JSON, CSV, pytest XML, environment requirements, source
commit information and SHA-256 checksums are included.

These are newly generated verification records, not the
original November 30 raw files. Historical timing results
remain unchanged.

## Integrated IFC-to-component-report benchmark - December 7, 2026

The v1.2.2 release adds a separate integrated timing benchmark
for all 72 controlled synthetic IFC mutations, with SPARQL and
SHACL evaluated separately.

- 144 case-engine configurations.
- Ten measured repetitions per arm.
- 2,880 raw timing measurements.
- Complete reconstructed report agreement for all tested cases.
- Median case-level speedup: 1.087x for SPARQL and 1.090x for SHACL.
- All 96 existing regression tests passed.

The measured pathway includes proposal IFC extraction,
RDF construction, identity canonicalization, rule evaluation
and construction of the complete in-memory component report.
The selective pathway additionally includes dependency
selection and report reconstruction.

Baseline preparation, proposal generation, GUI display,
disk serialization and regulatory-profile/strict-unit
integration are outside the measured timing boundary.

The original experimental records, protocol and regression XML
are available in:

[data/results/integrated_validation_2026-12-07/](data/results/integrated_validation_2026-12-07/).

These results are controlled synthetic-fixture evidence,
not independent regulatory or construction-project validation.
