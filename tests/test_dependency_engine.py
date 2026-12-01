"""Tests for ontology-driven dependency-aware rule-instance selection.

These are semantic graph tests. They do not claim regulatory validation and do
not require IFCOpenShell or pySHACL.
"""
from pathlib import Path
import ast
import re
import sys

from rdflib import Graph, Literal, Namespace, URIRef
from rdflib.namespace import RDF, RDFS, XSD, OWL

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))

from dependency_engine import (
    load_rule_specs,
    rule_instance_applicable,
    select_affected_rule_instances,
)

STAIR = Namespace("http://example.com/stairOntology#")
ONTOLOGY = SRC / "stair_ontology.ttl"


def make_graph():
    graph = Graph()
    graph.parse(str(ONTOLOGY), format="turtle")
    return graph


def add_storey(graph, storey):
    graph.add((storey, RDF.type, STAIR.BuildingStorey))


def add_stair(graph, stair, storey):
    graph.add((stair, RDF.type, STAIR.Stair))
    graph.add((stair, STAIR.isPartOf, storey))


def add_flight(graph, flight, stair, h=175.0, n=16):
    graph.add((flight, RDF.type, STAIR.StairFlight))
    graph.add((flight, STAIR.isPartOf, stair))
    graph.add((stair, STAIR.hasFlight, flight))
    graph.add((flight, STAIR.hasRiserHeight, Literal(h, datatype=XSD.float)))
    graph.add((flight, STAIR.hasNumberOfRisers, Literal(n, datatype=XSD.integer)))
    graph.add((flight, STAIR.hasClimbHeight, Literal(h * n, datatype=XSD.float)))


def clone(graph):
    copied = Graph()
    for triple in graph:
        copied.add(triple)
    return copied


def values(graph, subject, predicate):
    return list(graph.objects(subject, predicate))


def full_context_status(graph, rule_id, flight):
    """Independent reference evaluator for the implemented Rule 9/10 context."""
    parents = {
        parent for parent in graph.objects(flight, STAIR.isPartOf)
        if (parent, RDF.type, STAIR.Stair) in graph
    }
    if not parents:
        return "INSUFFICIENT_INFORMATION"

    counts = []
    for parent in parents:
        children = set(graph.subjects(STAIR.isPartOf, parent))
        children |= set(graph.objects(parent, STAIR.hasFlight))
        counts.append(len({
            child for child in children
            if (child, RDF.type, STAIR.StairFlight) in graph
        }))

    if rule_id == 9 and not any(count == 1 for count in counts):
        return "NOT_APPLICABLE"
    if rule_id == 10 and not any(count > 1 for count in counts):
        return "NOT_APPLICABLE"

    h = values(graph, flight, STAIR.hasRiserHeight)
    n = values(graph, flight, STAIR.hasNumberOfRisers)
    if not h or not n:
        return "INSUFFICIENT_INFORMATION"
    climb = float(h[0]) * float(n[0])
    threshold = 4000.0 if rule_id == 9 else 3000.0
    return "PASS" if climb <= threshold else "FAIL"


def all_rule_pairs(graph):
    flights = set(graph.subjects(RDF.type, STAIR.StairFlight))
    return {(rid, flight) for rid in (9, 10) for flight in flights}


def test_ontology_declares_14_active_rules_and_one_prototype():
    graph = make_graph()
    active = load_rule_specs(graph)
    all_rules = load_rule_specs(graph, include_prototype=True)
    assert sorted(active) == list(range(1, 15))
    assert sorted(all_rules) == list(range(1, 16))
    assert all_rules[15].status == "prototype"
    assert all_rules[15].context_mode == "storey_aggregation"
    expected_properties = {
        1: {STAIR.hasRiserHeight, STAIR.hasTreadLength},
        2: {STAIR.hasTreadLength},
        3: {STAIR.hasRiserHeight, STAIR.hasTreadLength},
        4: {STAIR.hasNosingLength},
        5: {STAIR.hasRiserHeight, STAIR.hasTreadLength},
        6: {STAIR.hasNumberOfRisers},
        7: {STAIR.hasNumberOfRisers},
        8: {STAIR.hasNumberOfRisers},
        9: {STAIR.hasRiserHeight, STAIR.hasNumberOfRisers},
        10: {STAIR.hasRiserHeight, STAIR.hasNumberOfRisers},
        11: {STAIR.hasGuardrailHeight},
        12: {STAIR.hasHandrailHeight},
        13: {STAIR.hasLandingHandrailHeight},
        14: {STAIR.hasHandrailHeight},
    }
    for rule_id, properties in expected_properties.items():
        assert set(active[rule_id].properties) == properties, (
            rule_id, active[rule_id].properties, properties
        )
    assert active[9].context_value == "single"
    assert active[10].context_value == "multi"
    assert STAIR.hasRiserHeight in graph.objects(
        STAIR.hasClimbHeight, STAIR.derivedFrom
    )
    print("PASS: ontology exposes 14 active rules with complete dependency metadata and prototype Rule 15")



def _load_sparql_rule_definitions():
    """Read the literal rule dictionary from the SPARQL evaluator source."""
    source = (SRC / "compliance_gui.py").read_text(encoding="utf-8")
    tree = ast.parse(source)
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name == "evaluate_rules_via_sparql":
            for statement in node.body:
                if (isinstance(statement, ast.Assign)
                        and any(isinstance(target, ast.Name) and target.id == "rule_queries"
                                for target in statement.targets)):
                    return ast.literal_eval(statement.value)
    raise AssertionError("Could not locate rule_queries in evaluate_rules_via_sparql")


def test_ontology_dependency_metadata_covers_active_sparql_predicates():
    """Guard against adding a SPARQL property without updating ontology dependencies."""
    from rdflib.plugins.sparql.parser import parseQuery

    graph = make_graph()
    query_rules = _load_sparql_rule_definitions()
    active = load_rule_specs(graph)
    assert set(query_rules) == set(active) == set(range(1, 15))

    for rule_id, rule in query_rules.items():
        # Syntax is parsed before the source-level predicate audit.
        parseQuery(rule["query"])
        resource = STAIR[f"Rule_{rule_id:02d}"]
        declared_target = graph.value(resource, STAIR.targetClass)
        assert declared_target == STAIR[rule["target"]], (
            rule_id, declared_target, rule["target"]
        )

        declared_dependencies = (
            set(graph.objects(resource, STAIR.usesProperty))
            | set(graph.objects(resource, STAIR.usesRelation))
        )
        prefixed_terms = set(re.findall(r"\bstair:([A-Za-z_][A-Za-z0-9_]*)", rule["query"]))
        query_predicates = {
            STAIR[local_name] for local_name in prefixed_terms
            if ((STAIR[local_name], RDF.type, OWL.DatatypeProperty) in graph
                or (STAIR[local_name], RDF.type, OWL.ObjectProperty) in graph)
        }
        missing = query_predicates - declared_dependencies
        assert not missing, (
            f"Rule {rule_id} query predicates missing from ontology metadata: "
            f"{sorted(str(item) for item in missing)}"
        )

    print("PASS: all 14 active SPARQL rules parse and their ontology metadata covers every declared graph predicate")

def test_direct_property_change_selects_only_declared_rules():
    before = make_graph()
    storey = STAIR.Storey_1
    stair = STAIR.Stair_1
    flight = STAIR.Flight_1
    add_storey(before, storey)
    add_stair(before, stair, storey)
    add_flight(before, flight, stair, h=175, n=16)

    after = clone(before)
    after.remove((flight, STAIR.hasRiserHeight, None))
    after.add((flight, STAIR.hasRiserHeight, Literal(200.0, datatype=XSD.float)))
    after.remove((flight, STAIR.hasClimbHeight, None))
    after.add((flight, STAIR.hasClimbHeight, Literal(3200.0, datatype=XSD.float)))

    selected = select_affected_rule_instances(before, after)
    observed = {item.rule_id for item in selected if item.focus_node == flight}
    assert observed == {1, 3, 5, 9}, observed

    with_prototype = select_affected_rule_instances(
        before, after, include_prototype=True
    )
    assert (15, storey) in {(x.rule_id, x.focus_node) for x in with_prototype}
    assert (15, storey) not in {(x.rule_id, x.focus_node) for x in selected}
    print("PASS: direct and derived property dependencies select expected rules")


def test_flight_move_propagates_to_old_and_new_sibling_sets_without_misses():
    before = make_graph()
    storey = STAIR.Storey_1
    add_storey(before, storey)

    stair_a, stair_b = STAIR.Stair_A, STAIR.Stair_B
    add_stair(before, stair_a, storey)
    add_stair(before, stair_b, storey)

    moved = STAIR.Flight_Moved
    old_sibling = STAIR.Flight_OldSibling
    new_sibling = STAIR.Flight_NewSibling
    add_flight(before, moved, stair_a, h=200, n=16)          # 3200 mm
    add_flight(before, old_sibling, stair_a, h=175, n=16)   # 2800 mm
    add_flight(before, new_sibling, stair_b, h=200, n=16)   # 3200 mm

    # Add 20 unrelated one-flight stairs to measure selector selectivity.
    unrelated = []
    for i in range(20):
        stair = STAIR[f"UnrelatedStair_{i}"]
        flight = STAIR[f"UnrelatedFlight_{i}"]
        add_stair(before, stair, storey)
        add_flight(before, flight, stair, h=175, n=10)
        unrelated.append(flight)

    after = clone(before)
    after.remove((moved, STAIR.isPartOf, stair_a))
    after.add((moved, STAIR.isPartOf, stair_b))
    after.remove((stair_a, STAIR.hasFlight, moved))
    after.add((stair_b, STAIR.hasFlight, moved))

    selected = select_affected_rule_instances(before, after)
    selected_pairs = {(item.rule_id, item.focus_node) for item in selected}

    expected_pairs = {
        (10, moved),
        (9, old_sibling), (10, old_sibling),
        (9, new_sibling), (10, new_sibling),
    }
    assert selected_pairs == expected_pairs, sorted(
        (rid, str(node)) for rid, node in selected_pairs
    )

    # Exhaustive reference evaluation across all potential pairs. The
    # applicability-aware exhaustive set includes pairs eligible in either
    # graph, not the N/A combinations that neither checker needs to execute.
    full_pairs = all_rule_pairs(before) | all_rule_pairs(after)
    # Independent eligibility reference: do not reuse the selector's
    # applicability helper when constructing the exhaustive comparison set.
    eligible_pairs = {
        (rid, flight) for rid, flight in full_pairs
        if full_context_status(before, rid, flight) != "NOT_APPLICABLE"
        or full_context_status(after, rid, flight) != "NOT_APPLICABLE"
    }
    changed_pairs = set()
    for rid, flight in full_pairs:
        old = full_context_status(before, rid, flight)
        new = full_context_status(after, rid, flight)
        if old != new:
            changed_pairs.add((rid, flight))

    missed = changed_pairs - selected_pairs
    assert not missed, [(rid, str(node)) for rid, node in missed]
    assert len(selected_pairs) == 5
    assert len(full_pairs) == 46
    assert len(eligible_pairs) == 25
    assert len(changed_pairs) == 4
    assert len(selected_pairs - changed_pairs) == 1

    # Context applicability switches for both the remaining old sibling and
    # the pre-existing new-parent flight.
    assert full_context_status(before, 9, old_sibling) == "NOT_APPLICABLE"
    assert full_context_status(after, 9, old_sibling) == "PASS"
    assert full_context_status(before, 10, new_sibling) == "NOT_APPLICABLE"
    assert full_context_status(after, 10, new_sibling) == "FAIL"

    print(
        "PASS: flight move selected 5/25 eligible pairs "
        "(46 potential pairs); 4 transitions found; 0 missed"
    )


def test_reclassification_checks_both_old_and_new_target_classes():
    before = make_graph()
    rail = STAIR.Railing_1
    before.add((rail, RDF.type, STAIR.Handrail))
    before.add((rail, STAIR.hasHandrailHeight, Literal(950, datatype=XSD.float)))

    after = clone(before)
    after.remove((rail, RDF.type, STAIR.Handrail))
    after.add((rail, RDF.type, STAIR.Guardrail))
    after.add((rail, STAIR.hasGuardrailHeight, Literal(1100, datatype=XSD.float)))

    selected = select_affected_rule_instances(before, after)
    observed = {x.rule_id for x in selected if x.focus_node == rail}
    assert observed == {11, 12, 14}, observed

    # A landing handrail is excluded from stair-handrail rules but is included
    # in Rule 13. Reclassification must consider both states, not the union
    # of all types as if they were simultaneously true.
    landing_before = make_graph()
    landing_before.add((rail, RDF.type, STAIR.LandingHandrail))
    landing_after = clone(landing_before)
    landing_after.remove((rail, RDF.type, STAIR.LandingHandrail))
    landing_after.add((rail, RDF.type, STAIR.Handrail))
    selected = select_affected_rule_instances(landing_before, landing_after)
    observed = {x.rule_id for x in selected if x.focus_node == rail}
    assert observed == {12, 13, 14}, observed
    print("PASS: class changes select rules applicable in either version")


def test_rule9_and_rule10_context_applicability():
    graph = make_graph()
    storey = STAIR.Storey_1
    stair = STAIR.Stair_1
    flight_a, flight_b = STAIR.Flight_A, STAIR.Flight_B
    add_storey(graph, storey)
    add_stair(graph, stair, storey)
    add_flight(graph, flight_a, stair)
    assert rule_instance_applicable(graph, 9, flight_a) is True
    assert rule_instance_applicable(graph, 10, flight_a) is False
    add_flight(graph, flight_b, stair)
    assert rule_instance_applicable(graph, 9, flight_a) is False
    assert rule_instance_applicable(graph, 10, flight_a) is True
    print("PASS: single-/multi-flight context is read from graph relationships")





def test_parent_stair_reclassification_propagates_to_child_flights():
    before = make_graph()
    after = make_graph()
    storey, stair = STAIR.Storey_1, STAIR.Stair_A
    f1, f2 = STAIR.Flight_1, STAIR.Flight_2
    for graph in (before, after):
        add_storey(graph, storey)
        add_stair(graph, stair, storey)
        add_flight(graph, f1, stair, h=170, n=10)
        add_flight(graph, f2, stair, h=170, n=10)
    after.remove((stair, RDF.type, STAIR.Stair))
    selected = {(item.rule_id, item.focus_node)
                for item in select_affected_rule_instances(before, after)}
    assert {(9, f1), (10, f1), (9, f2), (10, f2)} <= selected
    print("PASS: parent-stair reclassification propagates to every child flight")


def test_flight_reclassification_propagates_to_remaining_siblings():
    before = make_graph()
    after = make_graph()
    storey, stair = STAIR.Storey_1, STAIR.Stair_A
    f1, f2 = STAIR.Flight_1, STAIR.Flight_2
    for graph in (before, after):
        add_storey(graph, storey)
        add_stair(graph, stair, storey)
        add_flight(graph, f1, stair, h=170, n=10)
        add_flight(graph, f2, stair, h=170, n=10)
    after.remove((f2, RDF.type, STAIR.StairFlight))
    selected = {(item.rule_id, item.focus_node)
                for item in select_affected_rule_instances(before, after)}
    assert {(9, f1), (10, f1), (10, f2)} <= selected
    assert (9, f2) not in selected  # Rule 9 is out of scope in both states.
    print("PASS: flight reclassification propagates to remaining parent-stair siblings")

def test_ambiguous_or_inconsistent_flight_membership_is_unresolved():
    graph = make_graph()
    storey = STAIR.Storey_1
    stair_a, stair_b = STAIR.Stair_A, STAIR.Stair_B
    flight = STAIR.Flight_1
    add_storey(graph, storey)
    add_stair(graph, stair_a, storey)
    add_stair(graph, stair_b, storey)
    add_flight(graph, flight, stair_a)

    # A flight assigned to two parent stairs is not safely classifiable.
    graph.add((flight, STAIR.isPartOf, stair_b))
    assert rule_instance_applicable(graph, 9, flight) is None
    assert rule_instance_applicable(graph, 10, flight) is None

    # Restore one canonical parent, then corrupt the materialized inverse link.
    graph.remove((flight, STAIR.isPartOf, stair_b))
    graph.remove((stair_a, STAIR.hasFlight, flight))
    assert rule_instance_applicable(graph, 9, flight) is None
    assert rule_instance_applicable(graph, 10, flight) is None

    from semantic_checks import classify_rule_contexts
    checks = classify_rule_contexts(graph, 9, "StairFlight")
    assert flight in checks["unknown_context"]
    print("PASS: multiple-parent and inconsistent inverse membership remain unresolved")

def test_structural_study_add_move_remove_has_no_misses_or_sparql_disagreement():
    from run_dependency_study import run_case

    for operation in ("move", "add", "remove"):
        result = run_case(operation, unrelated_count=20)
        assert result["missed_transitions"] == 0, result
        assert result["sparql_discrepancies"] == 0, result
        assert result["required_rule_instance_changes"] > 0, result
    print("PASS: move/add/remove study matches independent reference and production SPARQL with no misses")


def test_72_case_runner_preserves_legacy_gui_comparator():
    source = (SRC / "run_mutation_study.py").read_text(encoding="utf-8")
    tree = ast.parse(source)
    called_attributes = {
        node.func.attr for node in ast.walk(tree)
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
    }
    assert "_find_impact_legacy" in called_attributes
    assert "find_impact" not in called_attributes
    print("PASS: historical 72-case runner explicitly retains the legacy GUI comparator")

def test_gui_analyzer_uses_the_ontology_selector():
    from rdf_mapper import populate_rdf_graph
    import compliance_gui as gui
    from compliance_gui import ChangeImpactAnalyzer

    # Direct edit: only Rule 1 changes, although the dependency selector also
    # conservatively considers Rules 3, 5, 9 and 10 for the changed riser.
    flight = ("IfcStairFlight", 9)
    data = {
        flight: {
            "type": "IfcStairFlight", "entity_id": 9, "name": "Flight 1",
            "h": 175.0, "g": 280.0, "r": 15.0,
            "number of risers": 16, "climb height": 2800.0,
        }
    }
    analyzer = ChangeImpactAnalyzer()
    analyzer.set_component_data(data, [])
    impacts = analyzer.find_impact(flight, "h", 220.0)
    assert [(x["rule_id"], x["old_status"], x["new_status"]) for x in impacts] == [
        (1, "PASS", "FAIL")
    ], impacts
    assert "Ontology-driven dependency selection" in impacts[0]["reason"]

    # Existing railing pathways must still select their dedicated semantic rules.
    for kind, old_height, new_height, expected_rules in (
        ("guardrail", 1099.0, 1100.0, [11]),
        ("handrail", 1200.0, 900.0, [12, 14]),
    ):
        rail_key = ("IfcRailing", 23)
        rail_data = {
            rail_key: {
                "type": "IfcRailing", "entity_id": 23,
                "name": "Test " + kind.capitalize(),
                "metadata": "Class=" + kind, "height h": old_height,
            }
        }
        rail_analyzer = ChangeImpactAnalyzer()
        rail_analyzer.set_component_data(rail_data, [])
        observed_rules = sorted(
            item["rule_id"]
            for item in rail_analyzer.find_impact(rail_key, "height h", new_height)
        )
        assert observed_rules == expected_rules, (kind, observed_rules)

    landing_key = ("IfcRailing", 24)
    landing_data = {
        landing_key: {
            "type": "IfcRailing", "entity_id": 24,
            "name": "Test Landing Handrail",
            "metadata": "Class=landing_handrail",
            "height h": 900.0, "landing handrail height": 1099.0,
        }
    }
    landing_analyzer = ChangeImpactAnalyzer()
    landing_analyzer.set_component_data(landing_data, [])
    landing_impacts = landing_analyzer.find_impact(
        landing_key, "landing handrail height", 1100.0
    )
    assert [(x["rule_id"], x["old_status"], x["new_status"])
            for x in landing_impacts] == [(13, "FAIL", "PASS")]

    # The selected GUI transition must agree with exhaustive SPARQL evaluation.
    before_graph = populate_rdf_graph(data, [])
    proposed_data = {
        key: dict(value) for key, value in data.items()
    }
    proposed_data[flight]["h"] = 220.0
    proposed_data[flight]["climb height"] = 3520.0
    after_graph = populate_rdf_graph(proposed_data, [])
    before_summary = {
        row["rule_number"]: row["status_detail"]
        for row in gui.evaluate_rules_via_sparql(before_graph)[1]
    }
    after_summary = {
        row["rule_number"]: row["status_detail"]
        for row in gui.evaluate_rules_via_sparql(after_graph)[1]
    }
    assert (before_summary[1], after_summary[1]) == ("PASS", "FAIL")

    # Structural edit: moving a flight changes the applicability of Rules 9/10
    # for the moved flight and both old/new siblings. Only changed outcomes are
    # reported; the moved flight remains multi-flight in both states.
    storey = ("IfcBuildingStorey", 1)
    stair_a, stair_b = ("IfcStair", 10), ("IfcStair", 20)
    f1, f2, f3 = (
        ("IfcStairFlight", 101),
        ("IfcStairFlight", 102),
        ("IfcStairFlight", 103),
    )
    components = {
        storey: {"type": "IfcBuildingStorey", "entity_id": 1, "name": "Level 1"},
        stair_a: {"type": "IfcStair", "entity_id": 10, "name": "Stair A"},
        stair_b: {"type": "IfcStair", "entity_id": 20, "name": "Stair B"},
        f1: {"type": "IfcStairFlight", "entity_id": 101, "name": "Moved",
             "h": 200.0, "g": 280.0, "r": 15.0, "number of risers": 16,
             "climb height": 3200.0},
        f2: {"type": "IfcStairFlight", "entity_id": 102, "name": "Old sibling",
             "h": 175.0, "g": 280.0, "r": 15.0, "number of risers": 16,
             "climb height": 2800.0},
        f3: {"type": "IfcStairFlight", "entity_id": 103, "name": "New sibling",
             "h": 200.0, "g": 280.0, "r": 15.0, "number of risers": 16,
             "climb height": 3200.0},
    }
    before_relations = [
        (f1, "isPartOf", stair_a), (f2, "isPartOf", stair_a),
        (f3, "isPartOf", stair_b),
        (stair_a, "isPartOf", storey), (stair_b, "isPartOf", storey),
    ]
    after_relations = [
        (f1, "isPartOf", stair_b), (f2, "isPartOf", stair_a),
        (f3, "isPartOf", stair_b),
        (stair_a, "isPartOf", storey), (stair_b, "isPartOf", storey),
    ]
    before = populate_rdf_graph(components, before_relations)
    after = populate_rdf_graph(components, after_relations)
    analyzer.set_component_data(components, before_relations)
    impacts = analyzer.find_impact_between_graphs(before, after, components, components)
    observed = {
        (x["component_key"], x["rule_id"], x["old_status"], x["new_status"])
        for x in impacts
    }
    assert observed == {
        (f2, 9, "N/A", "PASS"),
        (f2, 10, "PASS", "N/A"),
        (f3, 9, "PASS", "N/A"),
        (f3, 10, "N/A", "FAIL"),
    }, observed

    # Exhaustive SPARQL still reports Rule 10 as FAIL at the aggregate level
    # both before and after, but the violating focus-node set expands.
    sparql_before = gui.evaluate_rules_via_sparql(before)
    sparql_after = gui.evaluate_rules_via_sparql(after)
    fail_nodes_before = {
        row["entity_id"] for row in sparql_before[0]
        if row["rule_number"] == 10 and row["result"] == "FAIL"
    }
    fail_nodes_after = {
        row["entity_id"] for row in sparql_after[0]
        if row["rule_number"] == 10 and row["result"] == "FAIL"
    }
    summary_before = {
        row["rule_number"]: row["status_detail"] for row in sparql_before[1]
    }
    summary_after = {
        row["rule_number"]: row["status_detail"] for row in sparql_after[1]
    }
    assert fail_nodes_before == {"101"}
    assert fail_nodes_after == {"101", "103"}
    assert summary_before[10] == summary_after[10] == "FAIL"

    print("PASS: GUI analyzer uses ontology metadata and detects component-level changes hidden by aggregate status")


if __name__ == "__main__":
    test_ontology_declares_14_active_rules_and_one_prototype()
    test_ontology_dependency_metadata_covers_active_sparql_predicates()
    test_direct_property_change_selects_only_declared_rules()
    test_flight_move_propagates_to_old_and_new_sibling_sets_without_misses()
    test_reclassification_checks_both_old_and_new_target_classes()
    test_rule9_and_rule10_context_applicability()
    test_ambiguous_or_inconsistent_flight_membership_is_unresolved()
    test_parent_stair_reclassification_propagates_to_child_flights()
    test_flight_reclassification_propagates_to_remaining_siblings()
    test_structural_study_add_move_remove_has_no_misses_or_sparql_disagreement()
    test_72_case_runner_preserves_legacy_gui_comparator()
    test_gui_analyzer_uses_the_ontology_selector()
    print("PASS: dependency-aware selection test suite completed")

