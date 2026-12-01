# Ontology-driven dependency-aware rule selection

## Purpose and scope

The v1.1.0 implementation used a manually maintained parameter-to-rule map in
the GUI impact analyzer and a class-scoped rule list in the 72-case mutation
runner. This extension moves the dependency declarations for the 14 active
semantic rules into `src/stair_ontology.ttl` and adds an RDF-delta selector in
`src/dependency_engine.py`.

The selector returns a conservative set of `(rule, focus node)` candidates.
It does not replace the SPARQL/SHACL constraint definitions, decide legal
applicability, or independently certify regulatory compliance. The existing
SPARQL/SHACL evaluation remains the outcome evaluator.

Rules 1-14 are marked `active`. Rule 15 is included as `prototype` metadata to
test derived-property and storey-aggregation propagation; it is excluded from
the active 14-rule study unless explicitly requested. Illustrative Python MEP
rules 16-18 remain outside this semantic dependency experiment.

## Formal representation

Let \(G_0\) and \(G_1\) denote the baseline and proposed RDF graphs. The graph
delta is

\[
\Delta G = (G_0 \setminus G_1) \cup (G_1 \setminus G_0).
\]

Each rule \(R_i\) is described by ontology metadata:

- \(C_i\): target class;
- \(P_i\): directly consumed data properties;
- \(Q_i\): structural relations used by the rule or its applicability context;
- \(M_i\): dependency mode (`direct`, `parent_flight_cardinality`, or
  `storey_aggregation`);
- optional excluded target classes and context values.

Derived-property dependencies use the direction

\[
p_d \;\texttt{derivedFrom}\; p_s
\]

to mean that derived property \(p_d\) depends on source property \(p_s\).
A change to \(p_s\) therefore propagates to \(p_d\), recursively.

### Selection rules

1. **Direct data-property change.** If a changed predicate belongs to the
   transitive derived-property closure of \(P_i\), and the changed subject is
   an eligible instance of \(C_i\), select \((R_i,\text{subject})\).
2. **Single-/multi-flight context change.** If `isPartOf` or the materialized
   reverse `hasFlight` link changes for a stair-flight relationship, identify
   the old and new parent stairs and select the context-dependent rules for
   every flight in either parent neighbourhood. This includes siblings whose
   own properties were not edited but whose Rule 9/10 applicability may change.
   A flight with multiple parent stairs, or a parent whose `hasFlight` set does
   not match its canonical `isPartOf` children, is classified as unresolved
   rather than forced into a single-/multi-flight profile.
3. **Class-membership change.** If an entity is reclassified, select rules for
   which it was a valid target in either the baseline or proposed graph.
   Excluded subclasses (e.g., `LandingHandrail` for Rules 12 and 14) are
   evaluated separately in each state.
4. **Storey aggregation (prototype Rule 15).** Changes to source properties
   that derive `hasClimbHeight`, or to the containment path, select the
   containing storey aggregate.
5. **Applicability-aware pruning.** For context-dependent pairs, retain a
   candidate only if it is applicable or unresolved in at least one of the
   two graph states. Pairs that are out of scope in both states are removed.

The selector intentionally favors a safe superset over an unsafe underset
within the declared dependency model. The full evaluator determines whether a
selected pair actually changes status.

## Implementation

- `src/stair_ontology.ttl`: rule targets, property dependencies, relation
  dependencies, context modes, and prototype status.
- `src/dependency_engine.py`: graph-delta processing, derived-property closure,
  subclass-aware target matching, parent-neighbourhood propagation, and
  storey-scope selection.
- `src/compliance_gui.py`: the current `ChangeImpactAnalyzer.find_impact()`
  uses the ontology-driven selector for Rules 1-14. The illustrative MEP checks
  (Rules 16-18) retain their separate Python pathway. The legacy parameter-map
  analyzer remains available only to reproduce the recorded v1.1.0 72-case GUI
  comparator; `run_mutation_study.py` calls it explicitly so historical results
  are not silently changed by the new selector.
- `tests/test_dependency_engine.py`: unit and GUI-integration tests, including a
  static check that parses all 14 active SPARQL queries and verifies that every
  declared ontology graph predicate is covered by the corresponding dependency metadata.
- `src/run_dependency_study.py`: reproducible structural-change experiment.

## Cross-rule property-dependency regression

A separate graph-level regression applies 10 property-value edits and one
missing-value edit across stair-flight, guardrail, handrail, and landing-handrail
targets. It exercises all 14 active rule identifiers and compares the selector
candidate set with the status transitions returned by the production SPARQL
queries. All 21 observed rule-instance status transitions were selected, with
zero missed pairs. This is a regression test of the declared property
metadata on synthetic RDF graphs; it is not an additional IFC mutation study
or evidence of regulatory accuracy.

## Controlled structural experiment

The experiment creates a synthetic stair graph with:

- Stair A containing two flights;
- Stair B containing one flight;
- 20, 100, or 500 unrelated single-flight stairs;
- three structural operations: move a flight, add a flight, and remove a flight.

The exhaustive reference set contains every Rule 9/10 rule-instance pair
applicable (or unresolved) in either graph. The selective set is the ontology
selector's candidate set for the same two rules. An independent reference
evaluator computes each rule-instance status before and after the edit. A
transition or eligible entity addition/removal is missed if its pair is absent
from the selected set.

### Results

| Operation | Unrelated stairs | Full eligible pairs | Selected pairs | Status transitions | Added pairs | Removed pairs | Extra selected | Missed | Candidate reduction |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Move | 20 | 25 | 5 | 4 | 0 | 0 | 1 | 0 | 80.00% |
| Add | 20 | 25 | 3 | 2 | 1 | 0 | 0 | 0 | 88.00% |
| Remove | 20 | 24 | 3 | 2 | 0 | 1 | 0 | 0 | 87.50% |
| Move | 100 | 105 | 5 | 4 | 0 | 0 | 1 | 0 | 95.24% |
| Add | 100 | 105 | 3 | 2 | 1 | 0 | 0 | 0 | 97.14% |
| Remove | 100 | 104 | 3 | 2 | 0 | 1 | 0 | 0 | 97.12% |
| Move | 500 | 505 | 5 | 4 | 0 | 0 | 1 | 0 | 99.01% |
| Add | 500 | 505 | 3 | 2 | 1 | 0 | 0 | 0 | 99.41% |
| Remove | 500 | 504 | 3 | 2 | 0 | 1 | 0 | 0 | 99.40% |

The exhaustive reference set is independently constructed from graph
relationships and the formalized Rule 9/10 conditions; it does not call the
selector's applicability function. It is the union of rule-instance pairs that
are applicable or have unresolved context in either graph. Pairs that are out
of scope in both states are excluded. For additions and removals, newly created
and removed eligible rule instances are counted separately from status
transitions on entities present in both states.

Across the nine controlled cases, the selector captured all 24 status
transitions, all three newly created eligible pairs, and all three removed
eligible pairs; no required pair was missed. It selected 33 candidates; 30
were required transitions or entity-lifecycle evaluations (90.91% candidate
precision), leaving three extra candidates in the flight-move cases. Across all cases combined, the
candidate-set reduction was 98.27%, with per-case reductions ranging from
80.00% to 99.41%.
These figures measure **candidate-set reduction**, not runtime speedup. The
study does not time IFC parsing, RDF construction, SPARQL/SHACL execution, or
end-to-end GUI latency. The graph is synthetic and the rule outcomes are
formalized test outcomes, not independently expert-validated regulatory
ground truth.


## Compound multi-component graph-change experiment

The preceding nine-case experiment isolates parent-flight move/add/remove effects for Rules 9 and 10. To test compound changes rather than only one edit at a time, a second graph-level study applies five compound patterns to synthetic RDF graphs containing two focal stairs, three focal flights, a guardrail, a stair handrail, and a landing handrail. Each pattern is evaluated with 20, 100, and 500 unrelated single-flight stairs (15 scenario-size runs). The patterns are:

1. move one flight between parent stairs while changing its riser height, going, nosing, and riser count;
2. add a flight to a parent that previously had one flight, changing the surviving flight's rule applicability;
3. remove a flight from a multi-flight parent, changing the surviving sibling's rule applicability;
4. reclassify three railing components among guardrail, stair-handrail, and landing-handrail roles while replacing their role-specific height properties; and
5. coordinate a flight move and addition, dimension/riser edits on multiple existing flights, a guardrail-height change, a handrail-height change, and removal of a landing-handrail measurement.

For every before/after graph pair, the reference evaluator executes all 14 active SPARQL rules against all targets and applies the existing target-context and missing-input prechecks. A required change is a status transition on an existing rule-instance pair, an eligible target addition, or an eligible target removal. The selector's candidate set is compared with this exhaustive reference. The study is graph-level and synthetic: the background stair counts are controlled graph-size conditions, not independently collected IFC models or project samples.

### Results

| Compound pattern (aggregated over 20/100/500 unrelated stairs) | Full eligible pairs | Selected candidates | Required changes | Extra candidates | Missed | Candidate reduction |
|---|---:|---:|---:|---:|---:|---:|
| Flight move + dimension-property edits | 5,679 | 39 | 27 | 12 | 0 | 99.31% |
| Add flight to single-flight parent | 5,703 | 33 | 33 | 0 | 0 | 99.42% |
| Remove flight from multi-flight parent | 5,676 | 33 | 33 | 0 | 0 | 99.42% |
| Multi-railing role reclassification | 5,688 | 27 | 27 | 0 | 0 | 99.53% |
| Coordinated multi-component proposal | 5,703 | 102 | 66 | 36 | 0 | 98.21% |
| **Total** | **28,449** | **234** | **186** | **48** | **0** | **99.18%** |

Across the 15 scenario-size runs, the 186 required rule-instance changes comprised 78 status transitions, 69 newly eligible pairs, and 39 removed eligible pairs. The selector returned 234 candidates, including 48 conservative extra candidates; aggregate candidate precision was 79.49%. There were no missed required changes and no mismatch between the exhaustive status records and the production SPARQL violation sets for eligible targets with complete inputs. Per-run candidate reduction ranged from 84.62% to 99.80%.

These results strengthen evidence for combined property, class, and parent-relationship changes across multiple component types. They remain a synthetic RDF-graph selection experiment: they do not test IFC parsing of compound edits, geometric collision detection, independently collected project revisions, regulatory ground truth, or wall-clock speedup. The 15 runs must not be described as 15 independent BIM projects or as 15 additional IFC mutation cases.

### Reproduction

```bash
python src/run_compound_change_study.py --unrelated-counts 20 100 500 --out data/results/compound_change_study.json
python -m pytest -q tests/test_compound_change_study.py
```

The JSON and CSV records are stored in `data/results/compound_change_study.json` and `.csv`. The test verifies all five patterns, zero missed required changes, propagation to unchanged sibling flights, and coverage of all 14 active rule identifiers across the pattern set.

## Reproduction

From the repository root, using the project's RDFLib dependency:

```bash
python -m pytest -q tests/test_dependency_engine.py tests/test_dependency_coverage.py tests/test_dependency_metadata_consistency.py tests/test_compound_change_study.py tests/test_mep_illustrative.py
python src/run_dependency_study.py --unrelated-counts 20 100 500 --out data/results/dependency_study.json
python src/run_compound_change_study.py --unrelated-counts 20 100 500 --out data/results/compound_change_study.json
```

The runner writes JSON and CSV results to `data/results/`. To change graph
sizes:

```bash
python src/run_dependency_study.py --unrelated-counts 20 100 500 1000
```

The dependency selector and these graph-level tests do not require
IFCOpenShell or pySHACL. The original IFC-level tests still require the pinned
project dependencies in `requirements.txt`.

## Interpretation and limitations

This extension addresses a concrete methodological weakness: rule dependencies
are no longer represented solely by a Python dictionary, and structural
changes can trigger re-evaluation of related sibling components. It provides
an initial, reproducible demonstration of dependency propagation and
candidate reduction.

It does not yet establish general-purpose dependency discovery for arbitrary
SHACL-SPARQL queries. The dependency metadata is curated in the ontology and
must be kept consistent with the rule expressions. Complex geometry,
unmodelled predicates, external references, and dependencies not declared in
the ontology are outside the current guarantee. The regression suite now parses all 14 active SPARQL query strings and performs
a source-level consistency check between their declared graph predicates and
the ontology dependency declarations. A separate 11-edit cross-rule test
exercises all 14 active rules and selects all 21 observed SPARQL status
transitions. The
structural study also cross-checks its independent Rule 9/10 reference outcomes
against the production SPARQL queries for every eligible and complete focus
node; the nine controlled cases produced zero SPARQL discrepancies. This is a
source-level coverage check, not automatic semantic inference from arbitrary
SPARQL. A production implementation should add property-based tests for larger,
heterogeneous IFC graphs and validate dependencies in future query constructs
that cannot be covered by this source-level audit.

## Regulatory applicability is a separate layer

The ontology now records `normativeForce`, `sourceClause`,
`regulatoryContextMode`, and `completenessNote` annotations for selected rules.
It also declares stair configuration, spiral-stair use category, and
intermediate-landing-feasibility properties. These annotations do **not** alter
the legacy 14-rule dependency benchmark or its recorded results. The new
`src/regulatory_applicability.py` module provides a separate source-aware gate
and evaluator. In particular, it treats Rule 3 as a classifier, Rule 5 as
advisory guidance, and Rules 6-8 as spiral/single-flight conditions with a
mutually exclusive 16/22-riser exception. The module also exposes source
conditions omitted by the formula-only implementation for Rules 10, 11, and 14.

The existing 72-case M021-M040 records remain formula-level tests: the fixture's
`IfcStair.PredefinedType` and `IfcStairFlight.PredefinedType` are unset, and the
protocol does not encode intermediate-landing feasibility. They therefore do
not establish legal applicability for Rules 5-8. See
`docs/MAJOR_COMMENT_2_REGULATORY_SOURCE_AUDIT.md` and
`tests/test_regulatory_applicability.py`.


## Scalability benchmark (Major Comment 4)

A separate controlled RDF graph-size benchmark scales 49–2,000 flight targets with the 14 active SPARQL rules fixed. It records full-query timing, selector overhead, selective-query timing, and parity. The 2,000-flight graph contains 32,898 triples; all four required transitions were selected without misses, and the full-query versus selector-inclusive selective pipeline ratio was 2.98× in the recorded SPARQL-only run. See `docs/MAJOR_COMMENT_4_SCALABILITY_STUDY.md` and `data/results/scalability_study.json`. These are synthetic graph results, not IFC end-to-end or SHACL performance.
