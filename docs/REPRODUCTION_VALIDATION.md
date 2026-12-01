# Reproduction validation — corrected 72-case synthetic IFC mutation study

> **Release context (1 December 2026):** The Windows validation described in the later status note supersedes pre-run requirements below: rc4 original records are archived; rc7 author-reported 96/96 tests and 72/72 component cases passed. The pinned Windows commands remain reproduction instructions, not a request to repeat the published timing experiment. See [current release documentation](RELEASE_V1.2.0.md). Historical statements below describe their original development stage, not the current publication status.

**Recorded run:** 2026-11-22 (UTC)
**Scope:** Controlled synthetic IFC4 fixture mutations; not independent regulatory certification or reproduction of the nonpublic large-model experiments.

## Execution and provenance

The supplied JSON records Python 3.11.1 (64-bit) on Windows 10, with 30 full and 30 scoped timing samples per case. The reproduction command is:

```cmd
python src/run_mutation_study.py --limit 72 --timing-repetitions 30 --out reproduced_72.json
```

The corrected JSON and CSV are distributed byte-for-byte under `data/results/mutation_results_72_repetitions30.json` and `.csv`. The source fixture SHA-256 is `737ac58bd9e1a7480c40bb160b6711981a8d3ed56b60129403b430251df4eaca`. The original v1.0.0 run remains in its archived version; it is not the authoritative result for the corrected Rule 13 implementation.

## Corrected recorded results

| Measure | Corrected run |
| --- | ---: |
| Completed / requested | 72 / 72 |
| Protocol target expectations matched | 72 / 72 |
| Execution errors | 0 |
| Class-scoped missed detailed rule changes | 0 |
| Class-scoped extra detailed rule changes | 0 |
| Class-scoped missed outward rule changes | 0 |
| GUI analyzer missed outward changes | 0 |
| GUI analyzer extra outward changes | 1 (M050, R1) |
| Cases with SPARQL–SHACL disagreement | 0 |
| Median full-check per-case mean | 137.960 ms |
| Median scoped-check per-case mean | 128.336 ms |
| Median of per-case full/scoped mean ratios | 1.078029× |
| Cases with lower scoped mean | 72 / 72 |

M050: full outward changes are R3, R5 and R10; the GUI additionally flags R1. Rule 13 cases M061–M065 use explicit landing height, including removal of that datum (M065: PASS to INSUFFICIENT_INFORMATION). No other core rule changes in those five cases. Timings cover SPARQL checks on already constructed graphs, excluding IFC parsing, extraction, graph construction and display.

## Subsequent author-executed regression and baseline checks

The author reported successful execution of `tests/test_rule_regressions.py`, `tests/test_rule13_ifc_mutations.py` and `tests/test_mep_illustrative.py` after the MEP/GUI corrections. These include the 1099/1100 mm Rule 13 boundary, M061–M065, MEP PASS/FAIL/N/A handling, no default guardrail height, and synthetic M015 transitions R1, R3, R5 and R18. The separate baseline report (2026-11-24 UTC) records agreement among procedural, SPARQL and SHACL outward statuses for 28 model-rule combinations: mutation base 10 PASS, 0 FAIL, 4 N/A; illustrative model 5 PASS, 5 FAIL, 4 N/A. Both have one stair flight and one railing; they do not exercise mixed-target aggregation. The original fixtures lack UnitsInContext; generated mutation copies explicitly assign millimetres.

These later diagnostics are not a fresh 30-repetition run of the final release candidate. Before tagging, verify all 72 outcome maps against the archived corrected results with the final source (short timing repetition count is sufficient for outcome verification).

## Limits

- One synthetic IFC source, not 72 independent projects or independently certified ground truth.
- The 18-file suite and nonpublic saved-IFC and larger-model experiment are not independently reproducible from this package.
- Regulatory applicability and physical-unit issues in the external model remain unverified.
- MEP Rules 16–18 are illustrative Python checks, not active core SPARQL/SHACL constraints.
- This report describes author-executed tests and analysis of supplied records, not a third-party independent execution.

## SHA-256 of recorded files
- `baseline_final_check.json`: `4abe26e05d7b1fe97a73463694ddc69f20df0b75cc04c22f6d96319f34892f76`
- `mutation_results_72_repetitions30.csv`: `43d817f5b19f52e99e3e76beadd78f76a40ecbac727162a0916dede7fb0d98be`
- `mutation_results_72_repetitions30.json`: `be4e0d4978088cb6081daa09ed2efbe856d45b57d26f3aefb921db8ad43f015e`


## Separate Approach A graph-level dependency-selection experiment (working extension)

**Execution environment for this review:** Python 3.13.5 and RDFLib 7.5.0 in the provided execution environment. This differs from the pinned release environment (Python 3.11.1 / RDFLib 7.6.0).

The following checks were executed against the working Approach A source:

- `python -m py_compile src/dependency_engine.py src/run_dependency_study.py src/compliance_gui.py tests/test_dependency_engine.py`: passed.
- `pytest -q tests/test_dependency_engine.py`: 10 tests passed.
- `python tests/test_dependency_engine.py`: all 12 dependency-engine test functions passed.
- `python tests/test_mep_illustrative.py`: passed its illustrative MEP assertions.
- `python src/run_dependency_study.py --out data/results/dependency_study.json`: nine graph-level move/add/remove cases completed; zero missed Rule 9/10 status transitions or eligible entity additions/removals; 24 status transitions, three newly created eligible pairs, three removed eligible pairs, and zero discrepancies between the independent reference outcomes and the production SPARQL queries.
- The same nine cases contained 1,902 exhaustive eligible rule-instance candidates and 33 selected candidates (98.265% aggregate candidate-set reduction); candidate precision was 90.91%. Per-case candidate-set reduction ranged from 80.00% to 99.41%.
- The static dependency audit parsed all 14 active SPARQL query strings and verified that every graph predicate declared as an OWL object or datatype property was covered by that rule's ontology dependency metadata.
- `SHA256SUMS.txt` was refreshed after the working changes and verified against the packaged files.

These results measure candidate-set reduction, not runtime speedup. The nine cases use synthetic graphs with one affected stair neighbourhood and unrelated single-flight stairs. The independent reference checks the formalized Rule 9/10 formulas and structural context; SPARQL cross-checks cover eligible, complete focus nodes. They do not establish regulatory ground truth or complete dependency discovery for arbitrary SPARQL.

The full IFC-level Rule 13 test and the original 72-case IFC mutation suite were not executed in this environment because IFCOpenShell and pySHACL are not installed. The existing `test_rule_regressions.py` also stops at import because IFCOpenShell is unavailable. Package installation could not be completed because this execution environment has no network access. These checks remain release gates in the pinned project environment.

This Approach A extension is a working, unreleased change set. It must not be represented as part of the previously deposited v1.1.0 archive or cited using the v1.1.0 archive DOI.


## Independent review-environment rerun of the Approach A extension

**Execution date:** 2026-11-29  
**Environment:** Python 3.13.5; RDFLib 7.5.0; pytest 9.0.2. This differs from the pinned research environment (Python 3.11.1 / RDFLib 7.6.0).

The following checks were executed against the packaged working source:

- `python -m compileall -q src tests`: passed.
- `pytest -q tests/test_dependency_engine.py tests/test_dependency_coverage.py tests/test_dependency_metadata_consistency.py tests/test_mep_illustrative.py`: **14 passed**.
- `test_dependency_coverage.py`: 11 synthetic property-value/missing-value edits exercised all 14 active rules and produced 21 SPARQL status transitions; zero transitions were missed by the selector.
- `src/run_dependency_study.py --unrelated-counts 20 100 500`: nine move/add/remove graph scenarios completed; zero missed required rule-instance changes and zero discrepancies against the production Rule 9/10 SPARQL queries for eligible targets with complete inputs.
- Structural-study totals: 1,902 exhaustive eligible rule-instance candidates; 33 selected candidates; 24 status transitions; three newly eligible pairs; three removed eligible pairs; three extra selected candidates; 98.265% aggregate candidate-set reduction; 90.91% candidate precision.

The candidate-set reduction is **not** a runtime speedup. The nine structural scenarios are synthetic RDF graphs and cover the parent-flight context of Rules 9 and 10 only. The 11-edit regression is also synthetic and tests property/missing-value dependencies across the 14 active rule targets.

The full IFC/SHACL suite was **not run in this review environment** because `ifcopenshell` and `pyshacl` are unavailable and package installation could not be completed in the offline environment. Consequently, `tests/test_rule_regressions.py`, `tests/test_rule13_ifc_mutations.py`, and a fresh 72-case IFC outcome verification remain release gates for the pinned Python 3.11.1 environment. Do not describe the complete IFC/SHACL regression suite as independently passed on the basis of this review rerun.

### Required pinned-environment release check (Windows PowerShell)

Run these commands from the repository root on the project's Python 3.11.1 environment before releasing the extension:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-test.txt
python -m pytest -q
python src/run_mutation_study.py --limit 72 --timing-repetitions 1 --out data/results/final_verification_72_approachA.json
```

Review the generated JSON for zero execution errors, zero class-scoped missed outward transitions, and agreement of the SHACL and SPARQL results with the recorded v1.1.0 outcome file. Do not replace the historical 30-repetition timing files with the one-repetition outcome check. Send the resulting JSON and test log for review before publishing the new archive.


## Compound multi-component graph-change study (Approach A rc3)

**Execution environment:** Python 3.13.5; RDFLib 7.5.0; pytest 9.0.2. The environment differs from the pinned research environment (Python 3.11.1 / RDFLib 7.6.0).

The new runner `src/run_compound_change_study.py` executed five compound graph-change patterns at background sizes of 20, 100, and 500 unrelated single-flight stairs (15 scenario-size runs). Across all runs, exhaustive evaluation contained 28,449 eligible rule-instance pairs; the selector returned 234 candidates and captured all 186 required rule-instance changes (78 status transitions, 69 newly eligible pairs, and 39 removed eligible pairs). No required pair was missed. There were 48 conservative extra candidates. Aggregate candidate-set reduction was 99.1775%, and candidate precision was 79.4872%. Per-run reduction ranged from 84.62% to 99.80%.

The four compound-change regression tests passed. The combined targeted suite (dependency engine, cross-rule coverage, metadata consistency, regulatory applicability, compound-change, and illustrative MEP tests) passed 29 tests. The experiment is synthetic RDF graph evidence; it does not exercise IFC parsing for compound edits, geometry collision checking, independently collected projects, regulatory ground truth, or wall-clock speedup.

The full IFC/SHACL suite remains unrun in this review environment because IFCOpenShell and pySHACL are unavailable and network installation is disabled. The complete test suite and 72-case outcome verification remain required in the pinned Python 3.11.1 environment before any public release.


## Major Comment 4 — graph-scale and rule-set-size sensitivity (SPARQL-only)

A controlled synthetic RDF graph-scale benchmark was run at 49, 100, 250, 500,
1,000, and 2,000 stair-flight targets, keeping the 14 active production rules
fixed. The largest graph contained 32,898 triples. At every scale, the selector
returned eight candidate rule-instance pairs, captured all four required
status transitions, and missed none. Full and selective SPARQL agreed on the
selected pairs. The 2,000-flight full/selective SPARQL pipeline ratio was
3.03× (2.256 s versus 0.745 s, including selector overhead).

A nested representative rule-set sensitivity experiment evaluated 4 rules
(Rules 1, 2, 11, and 13), 8 rules (Rules 1–4 and 11–14), and all 14 rules at
49, 500, and 2,000 flights. All nine combinations had zero missed required
changes and full/selective SPARQL parity on selected pairs. Candidate reduction
ranged from 98.54% to 99.97%. At 500 and 2,000 flights, the four-rule selective
pipeline was slower than exhaustive checking because selector overhead exceeded
the avoided query work; this boundary condition is retained in the report.

These measurements were recorded in Linux/Python 3.13.5/RDFLib 7.5.0. pySHACL
was unavailable; no SHACL timing is reported. Both experiments are synthetic
RDF graph tests, not IFC parsing benchmarks or independent project validations.
The pinned Python 3.11.1/RDFLib 7.6.0/pySHACL 0.40.2 execution remains required
before publication. See `MAJOR_COMMENT_4_SCALABILITY_STUDY.md` and the JSON/CSV
files under `data/results/`.
