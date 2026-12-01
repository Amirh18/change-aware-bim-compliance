# Explicit profile selection (rc5 candidate)

> **Release context (1 December 2026):** This is a historical rc5 implementation record. The profile pathway is included in v1.2.0; author-reported Windows tests passed 28/28 targeted and 53/53 total. See [current release documentation](RELEASE_V1.2.0.md). Historical statements below describe their original development stage, not the current publication status.

## Technical motivation

The formula benchmark previously evaluated all 14 expressions even when the project jurisdiction or stair configuration was not established. We retain this experiment as a computational implementation-consistency test and introduce a separate, executable profile-aware pathway. No original benchmark rule, ontology dependency, SHACL shape, IFC fixture, repaired mutation runner, or recorded timing sample was changed.

## Profile-aware pathway

`src/profile_check.py` reads an RDF graph and a JSON context sidecar. A run selects exactly one profile. Each target requires a documented access use and scope basis; flight rules require a documented straight/spiral classification. The profile identifier is explicit; a missing selection yields insufficient information and an unrecognized identifier raises an error. The sidecar includes jurisdiction and selection basis. These are supplied assertions, not a software determination of governing law or independent expert approval.

| Identifier | Implemented scope/subset |
|---|---|
| `INSO_DRAFT_PETROLEUM_ACCESS` | Petroleum access; R1–R13 with component and contextual gates; the supplied 2021 document has blank standard number and approval fields. |
| `ISO_14122_MACHINERY` | Machinery access; R1–R4 and R9–R13 only. Shared source interpretations are provisional. |
| `OSHA_1926_CONSTRUCTION` | Construction stair handrail height only; R14, 30–37 in or 36–37 in for the top edge also serving as handrail. Other OSHA provisions are not implemented. |
| `GENERAL_BUILDING_UNSUPPORTED` | No implemented general-building regulatory rules. Not an all-pass report. |

References for scope: ISO 14122-3:2016, official catalogue https://www.iso.org/standard/61282.html ; OSHA 29 CFR 1926.1050 https://www.osha.gov/laws-regs/regulations/standardnumber/1926/1926.1050 and 1926.1052(c)(6)–(7) https://www.osha.gov/laws-regs/regulations/standardnumber/1926/1926.1052 . Numerical/source-specific interpretation follows the regulatory source audit and remains pending independent review; this does not assert that the full ISO text was independently reverified.

R3 is a classifier; R5 is advisory, never binary compliance. R6–R8 require spiral, single-flight context. R7/R8 use the conditional 16/22-riser mechanism; an exception for >16 requires documented feasibility evidence. R9 requires single straight-flight context. R10 and R11 require supplemental landing and fall/guardrail data; R12–R14 require appropriate measurement datums. The existing source module conservatively reports unresolved branch status where >22 risers are supplied without feasibility evidence; a consolidated unconditional maximum failure is future work. For a spiral target, the application of general provisions R1/R2/R4/R9/R10 is withheld until a documented source interpretation (`section6_applies` and `section6_basis`) is supplied. This is a conservative prototype gate, not a claim that general and spiral provisions are legally mutually exclusive. Multiple applicable jurisdictions may be assessed as separate reports; combining them or resolving legal conflicts is not implemented.

The graph supplies explicitly typed target IRIs and consistent parent/flight cardinality. A supplemental `GuardrailZone` target can represent an exposed edge with no guardrail, but it is manually declared, not automatically extracted. Unclassified generic railing nodes are reported separately. An absent context does not imply a satisfied requirement. Measurements may be supplied manually with evidence, or by explicit source-reviewed predicate bindings with unit and basis. In particular `hasTreadLength` can be used as going only if the binding documents that the stored value is source-defined going, not raw tread depth; no automatic conversion is assumed. The software does not independently verify the supplied measurement provenance or units. A missing, ambiguous or invalid bound value is not replaced by a stale manual value. Manual values must be refreshed when geometry changes.

`compare_snapshots` performs a conservative full contextual recheck, including changes to profile/sidecar without an RDF delta. It records additions/removals, status changes, and other changed result fields (e.g. advisory screen values). This is separate from the benchmark's ontology selector: no selective performance claim is made for this new pathway. The current GUI and SPARQL/SHACL expressions still implement the historical formula-level mode; profile-specific shapes, IFC context extraction and GUI integration are not implemented. No claim is made about complete regulatory coverage or automatic jurisdiction selection.

## Demonstration results and tests

Synthetic graph `data/profile_demo/before.ttl` contains one flight and one handrail. The example uses explicit synthetic measurement attestations; it is not the original M015 IFC case. The proposed graph changes the rise from 175 to 281 mm and the sidecar updates the uniform-rise climb from 2800 to 4496 mm; going is 280 mm and count is 16. The straight petroleum context gives R1 PASS→FAIL, R3 CLASSIFIED_AS_STAIR→OUTSIDE_DEFINED_STAIR_PITCH, R9 PASS→FAIL; R5 remains NOT_APPLICABLE. In the hypothetical spiral context, R5 is ADVISORY_REVIEW_REQUIRED and R1 is INSUFFICIENT_INFORMATION pending source interpretation. Switching from the petroleum scenario to a hypothetical US construction context (unchanged RDF graph, changed profile/scope/datum evidence) changes R12 PASS→NOT_APPLICABLE and R14 NOT_APPLICABLE→FAIL for 950 mm. This illustrates alternative contexts, not a real project's jurisdiction changing. The 17 new tests and 11 existing source-context tests passed in the available local Python/RDFLib environment. These are authored software assertions, not expert-labeled outcomes.

Run from repository root in the Windows environment:

```powershell
python -m pytest -q tests/test_profile_check.py tests/test_regulatory_applicability.py
python src/profile_check.py --graph data/profile_demo/before.ttl --context data/profile_demo/straight_before.json --after-graph data/profile_demo/after.ttl --after-context data/profile_demo/straight_after.json --out artifacts/profile_straight_comparison.json
python src/profile_check.py --graph data/profile_demo/before.ttl --context data/profile_demo/straight_before.json --after-context data/profile_demo/osha.json --out artifacts/profile_switch.json
python -m pytest -q --junitxml=artifacts/pytest-rc5.xml
```

The two comparison commands are separate from the archived Windows scalability and mutation outputs. The expected targeted test count is 28; the expected pytest function count with the original 36 tests and 17 additional tests is 53, subject to execution. IFCOpenShell and pySHACL are not installed in the current authoring container. Subsequently, the author supplied Windows console output showing 28/28 targeted and 53/53 complete pytest tests passed on rc5 (2026-11-30). The rc4 results retain their original scope, environment and source provenance.

## Technical summary for manuscript preparation

**Methodology:** Before source-aware evaluation, the governing profile and its basis are explicitly supplied together with per-target evidence describing the access function, stair configuration and measurement context. An RDF-linked applicability layer separates unsupported profiles, out-of-scope targets, missing information, mandatory checks, advisory guidance and classification outcomes. For context-dependent provisions, evaluation is withheld when the requisite evidence is absent. The context-aware reference implementation uses explicit measurement bindings and supplemental records, and conservatively re-evaluates the contextual result set when the governing profile or context changes, even when the graph is unchanged. The original 14-expression SPARQL/SHACL benchmark remains a deliberately profile-independent computational workload.

**Results:** In a synthetic straight-stair demonstration inspired by M015, increasing rise from 175 to 281 mm at a documented 280-mm going produced an R1 failure and an R3 classification change; the spiral advisory expression was excluded. The separate hypothetical spiral scenario returned advisory guidance and withheld the general provision where its applicability was unresolved. On the unchanged demonstration graph, replacing the petroleum-access context with a hypothetical OSHA construction context excluded the INSO stair-handrail check and activated the OSHA height check. Seventeen new automated assertions and eleven existing source-context tests passed in the development environment. The demonstration establishes functionality of explicit scope gating, not independent code interpretation.

**Limitations:** The source-aware pathway is a separate Python reference implementation, not a newly validated profile-specific SPARQL/SHACL or GUI pipeline. It depends on supplied jurisdiction, applicability and measurement evidence; the source interpretation remains provisional, particularly the supplied INSO draft's publication status. Automated IFC configuration/measurement provenance, multi-jurisdiction conflict handling, complete regulatory coverage, and independent expert assessments remain open. No profile-aware incremental timing improvement is claimed.

