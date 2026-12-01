# dimensional normalization and conflicting IFC inputs

> **Release context (1 December 2026):** The later author-executed Windows results supersede pre-execution statements: 29/29 targeted tests, 82/82 total tests and parity on 14 synthetic IFC fixtures after repair. The private-model summary is transcribed; the detailed private audit is excluded. See [current release documentation](RELEASE_V1.2.0.md). Historical statements below describe their original development stage, not the current publication status.

Unreleased rc6. The earlier real IFC diagnostic identified a native/Pset ratio of about 304.8 despite a millimetre project declaration. This is consistent with the international-foot-to-mm conversion factor, but is not evidence that either field is correctly encoded. The confidential IFC is not redistributed and has not been rerun in this candidate.

## Implementation

`src/ifc_unit_check.py` reads an IFC snapshot with IfcOpenShell, examines the project length declaration, recognized native flight values and occurrence-level property/quantity values, and retains source STEP IDs, raw values, declared datatype, unit origin, unit entity, factor, normalized value and errors. The project declaration must contain exactly one supported LENGTHUNIT. Explicit length units on individual properties/quantities override it, including conversion-based units. SI prefixes are handled as powers of ten; conversion-based lengths are evaluated recursively using the declared factor and dimension exponents, not the unit name. Unsupported, offset, cyclic or inconsistent units are rejected. Numeric counts are dimensionless integers and are not scaled or rounded. Untyped IfcReal/IfcInteger length candidates require an explicit length unit. Type-level matching measurements are withheld because inheritance and precedence are not implemented. Only named occurrence properties/quantities and native rise/tread/count are covered; unrecognized properties, complex sets and geometry-derived dimensions are not exhaustively audited. No raw IFC file is edited.

Normalization uses Decimal arithmetic on the numeric values returned by the parser. All supplied candidates must be interpretable and agree exactly after conversion to materialize the value. Even near-equal values are withheld rather than selecting a measurement that might cross a threshold; the 1e-6 mm diagnostic comparison band is not a rule tolerance. This conservative policy may overflag differences due to IFC numeric representation. An approximate 304.8 ratio among interpretable normalized measurements is retained as a diagnostic only. Where all sources are absent the datum is MISSING; invalid/missing units or datatype produce UNRESOLVED; inconsistent normalized values produce CONFLICT. There is no auto-repair. Only RESOLVED values are emitted as RDF decimal lengths or integer counts. A derived uniform-rise climb is emitted only when rise and count are both resolved. This is not a surveyed physical height, and tread length is not automatically certified as going. Railing roles are recognized by labels or the explicit landing datum; generic unclassified railings are reported separately.

The strict path constructs a bounded stair/flight/railing RDF graph with parent/flight relations, then uses the existing 14 SPARQL formula queries and existing four-state prechecks. Optional pySHACL validates eligible rule-instance pairs using the same SHACL-SPARQL query expressions and compares their classifications against SPARQL; missing and out-of-scope statuses use the common precheck rather than independent SHACL missing-data constraints. This is an untimed full diagnostic with target eligibility screening, not a new scalability benchmark. The CLI can save the normalized graph for the separate rc5 profile evaluator, which still requires a reviewed context sidecar. It is not integrated into the original procedural extractor/GUI or historical mutation runner. No automatic regulation selection or certification is claimed. The separate MEP illustration and prototype rule 15 are outside this unit audit. Original archived data and source of all reported historical experiments are unchanged.

Reference schema concepts: buildingSMART IFC documentation, IfcPropertySingleValue (Unit), IfcQuantityLength (Unit), IfcConversionBasedUnit (ConversionFactor), and IfcProject (UnitsInContext). The IFC4.3 documentation was consulted for the concepts; tests target the supplied IFC4 fixture schema. See https://ifc43-docs.standards.buildingsmart.org/IFC/RELEASE/IFC4x3/HTML/lexical/IfcPropertySingleValue.htm and https://ifc43-docs.standards.buildingsmart.org/IFC/RELEASE/IFC4x3/HTML/lexical/IfcQuantityLength.htm and https://ifc43-docs.standards.buildingsmart.org/IFC/RELEASE/IFC4x3/HTML/lexical/IfcConversionBasedUnit.htm (site currently redirects to working-draft documentation; not evidence of full schema conformance).

## Synthetic fixture protocol and expected outcomes (not yet executed through IFCOpenShell)

The 14 small STEP IFC4 fixtures are derivative variants of the research-owned stair/railing fixture (MEP entities removed). They test scalar extraction and not geometry validity or complete IFC schema certification. Equivalent cases encode rise 152.4 mm, tread 304.8 mm, nosing 38.1 mm, 16 risers, guardrail 1219.2 mm. They use millimetres, centimetres, metres, feet and inches respectively. Explicit override combines native mm and QTO/Pset foot. Conflict case declares mm but has native rise 0.5 and tread 1 vs occurrence values 152.4 and 304.8. The ambiguous inputs are withheld, not multiplied by 304.8. Missing/duplicate project declarations and wrong-dimensional override are intentional invalid-data cases. Fractional count is withheld. The landing fixture retains a distinct landing height. Two metre-based guardrail fixtures encode 1099 and 1100 mm; expected R11 FAIL and PASS. See tests for expected SPARQL and SHACL statuses.

## Evidence and Windows commands

Local development tests: 15 new pure/mocked-entity and real RDF/SPARQL assertions passed; 14 actual IFC+SHACL fixture cases skipped because neither IfcOpenShell nor pySHACL is installed here. The prior 28 profile/applicability tests also passed. No actual IFC parsing or SHACL claim is made from the local run. The author previously validated rc5 with 53 pytest tests on Windows. The new expected collection is 82 tests (53 prior + 29 new). Run in the pinned environment from the extracted rc6 root:

```powershell
& "$env:USERPROFILE\Desktop\change-aware-bim-compliance-approach-A-1.2.0-rc4\.venv\Scripts\Activate.ps1"
New-Item -ItemType Directory -Force artifacts | Out-Null
python -m pytest -v tests/test_ifc_unit_check.py --junitxml=artifacts/pytest-units.xml
$models = @(Get-ChildItem .\data\unit_demo\*.ifc | ForEach-Object { $_.FullName })
python src/ifc_unit_check.py --models $models --shacl --out artifacts/unit_normalization.json
python -m pytest -v --junitxml=artifacts/pytest-rc6.xml
```

Expected: 29 targeted and 82 full passes, zero skips in Windows; parity true for each fixture. These are acceptance targets, not observed results. Stop and retain errors if a gate fails. The original IFC fixture bytes and historical source/results are preserved; no need to rerun the previous lengthy scalability timing because its implementation was not changed. For the confidential IFC, run locally with its real path:

```powershell
python src/ifc_unit_check.py --models "C:\path\to\your\confidential.ifc" --shacl --out artifacts/private_unit_audit.json
```

The resulting report includes GlobalIds, STEP IDs, values and unit metadata. Do not publish or upload the confidential IFC or its identifiable audit without permission. A de-identified aggregate of counts and a few authorized anonymized conflict examples is sufficient for documented experimental evidence. Confirm correct dimensions with the model author; never repair a 304.8 ratio on the basis of the ratio alone.

## Historical development-stage technical summary

**Methodology:** Before evaluating dimensional constraints, the unit-aware diagnostic resolves lengths from the declared project unit or explicit occurrence-property/quantity override, retains source-specific provenance and checks the normalized values against corresponding native attributes. No inference of unit identity is made from value magnitude. Conflicting or uninterpretable inputs are omitted from the semantic graph, so affected formula-level checks become insufficient-information rather than false compliance classifications. Counts are evaluated separately without unit scaling. This diagnostic is distinct from the original historical formula experiments and the source-context reference implementation.

**Limitations:** A ratio near 304.8 does not establish correct physical values. The large IFC's mixed-unit discrepancy therefore remains unresolved without verified export conventions or author-confirmed measurements. The original saved-edit results demonstrate computation over the encoded graph, not physical regulatory correctness. The strict reader covers a limited set of native and occurrence fields, not complete IFC geometry, property inheritance or automatic reconciliation; legacy GUI/extractor integration is pending.

