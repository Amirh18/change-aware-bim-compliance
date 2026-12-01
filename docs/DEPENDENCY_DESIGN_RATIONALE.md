# Ontology-driven dependency selection — design rationale

**Status:** Internal technical development note prepared before initial submission. No journal review or independent external assessment is implied.

## Technical motivation

The initial change-impact mechanism relied on predefined parameter-to-rule mappings and did not sufficiently demonstrate why a semantic knowledge graph was useful or how indirect, cross-component dependencies were identified. The claimed novelty therefore appeared close to existing dependency-aware BIM rule-checking approaches.

## Design rationale

The original parameter-to-rule lookup was too limited to support a broad claim of semantic dependency discovery. We have narrowed the contribution and implemented an ontology-declared RDF-delta selector. The ontology now represents each active rule's target class, consumed data properties, structural relations, context mode, and optional exclusions. Derived-property dependencies are represented using `derivedFrom` assertions. The selector compares baseline and proposed RDF graphs, identifies direct and derived-property changes, handles target-class reclassification, and propagates supported parent-flight relationship changes to the affected old and new sibling neighbourhoods. It retains a rule-instance pair when the rule is applicable or context is unresolved in at least one state, and prunes it only when it is out of scope in both states.

The knowledge graph is not claimed to be the only possible implementation. Its role is to provide a shared semantic representation for IFC-mapped entities, rule properties, structural relations, and dependency metadata already used by the SPARQL/SHACL pipeline. An equivalent relational dependency registry could implement the same logic; no controlled RDF-versus-relational comparison was performed.

## New implementation and evidence

- Added `src/dependency_engine.py` and ontology dependency declarations for the 14 active semantic rules; prototype Rule 15 remains excluded from the active set.
- Integrated the selector into the GUI impact analyzer for Rules 1–14; illustrative Python MEP rules 16–18 remain on their separate legacy pathway.
- Added 11 synthetic graph edits (10 property-value edits and one missing-value edit) spanning all 14 active rules. The selector captured all 21 observed SPARQL status transitions, with zero missed pairs.
- Added nine synthetic structural scenarios (move, add, remove) at 20, 100, and 500 unrelated stairs for Rules 9 and 10. The selector captured 24 status transitions, three newly eligible pairs, and three removed eligible pairs; it produced no missed required pair and no discrepancy with the production SPARQL queries on eligible targets with complete inputs.
- The structural study returned 33 candidates against 1,902 exhaustive eligible rule-instance pairs: 98.265% aggregate candidate-set reduction and 90.91% candidate precision. This is a candidate-set metric, not a runtime speedup.
- Added regression tests for target reclassification, parent/flight reclassification, multiple-parent ambiguity, inconsistent materialized inverse links, and ontology/query dependency consistency.

## Documentation and manuscript mapping

The Methods section now formalizes the graph delta and selection process; Figure 3 has been redrawn to show the ontology-declared dependency paths; Supplemental Algorithm S1 provides the operational sequence; Supplemental Table S3 lists dependencies for Rules 1–14 and prototype Rule 15; Supplemental Table S5 reports the cross-rule regression; and the Discussion/Limitations sections explicitly bound the evidence.

## Limitations retained

The metadata are curated rather than inferred from arbitrary rule expressions. The cross-rule property regression uses small synthetic graphs; the structural experiment covers Rules 9 and 10 only. No runtime benchmark of the new selector, arbitrary geometry-derived dependency test, independent regulatory adjudication, or controlled comparison with a relational dependency registry has been performed. At this historical development stage, full IFC/SHACL regression was pending. See [current release documentation](RELEASE_V1.2.0.md) for subsequent author-reported validation.
