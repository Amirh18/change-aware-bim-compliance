"""Cross-rule SPARQL transition coverage for ontology-driven selection.

The test constructs a small synthetic RDF model, applies one data-property edit
at a time, computes before/after outcomes for every active SPARQL rule and focus
node, and verifies that every changed rule-instance pair is present in the
selector's candidate set. These are formalized synthetic outcomes, not legal
or regulatory ground truth.
"""
from __future__ import annotations

import ast
import sys
from pathlib import Path

from rdflib import Graph, Literal, Namespace
from rdflib.namespace import RDF, XSD

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))

from dependency_engine import select_affected_rule_instances  # noqa: E402
from semantic_checks import classify_rule_contexts  # noqa: E402

EX = Namespace("http://example.com/stairOntology#")


def _queries():
    tree = ast.parse((SRC / "compliance_gui.py").read_text(encoding="utf-8"))
    fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef)
              and n.name == "evaluate_rules_via_sparql")
    assignment = next(n for n in fn.body if isinstance(n, ast.Assign)
                      and any(isinstance(t, ast.Name) and t.id == "rule_queries"
                              for t in n.targets))
    return ast.literal_eval(assignment.value)


def _baseline():
    graph = Graph().parse(str(SRC / "stair_ontology.ttl"), format="turtle")
    storey, stair_single, stair_multi = (
        EX.Storey_Coverage, EX.Stair_Single, EX.Stair_Multi
    )
    graph.add((storey, RDF.type, EX.BuildingStorey))
    for stair in (stair_single, stair_multi):
        graph.add((stair, RDF.type, EX.Stair))
        graph.add((stair, EX.isPartOf, storey))

    for flight, stair in (
        (EX.Flight_Single, stair_single),
        (EX.Flight_MultiA, stair_multi),
        (EX.Flight_MultiB, stair_multi),
    ):
        graph.add((flight, RDF.type, EX.StairFlight))
        graph.add((flight, EX.isPartOf, stair))
        graph.add((stair, EX.hasFlight, flight))
        for predicate, value, datatype in (
            (EX.hasRiserHeight, 175.0, XSD.float),
            (EX.hasTreadLength, 280.0, XSD.float),
            (EX.hasNosingLength, 15.0, XSD.float),
            (EX.hasNumberOfRisers, 16, XSD.integer),
        ):
            graph.add((flight, predicate, Literal(value, datatype=datatype)))

    for node, cls, predicate, value in (
        (EX.Guardrail_1, EX.Guardrail, EX.hasGuardrailHeight, 1099.0),
        (EX.Handrail_1, EX.Handrail, EX.hasHandrailHeight, 900.0),
        (EX.LandingHandrail_1, EX.LandingHandrail,
         EX.hasLandingHandrailHeight, 1099.0),
    ):
        graph.add((node, RDF.type, cls))
        graph.add((node, predicate, Literal(value, datatype=XSD.float)))
    return graph


def _clone(graph):
    result = Graph()
    for triple in graph:
        result.add(triple)
    return result


def _statuses(graph, queries):
    statuses = {}
    for rule_id, rule in queries.items():
        precheck = classify_rule_contexts(graph, rule_id, rule["target"])
        violating = {row[0] for row in graph.query(rule["query"])}
        for focus in precheck["all_targets"]:
            if focus in precheck["not_applicable"]:
                status = "NOT_APPLICABLE"
            elif focus in precheck["missing"]:
                status = "INSUFFICIENT_INFORMATION"
            elif focus in precheck["eligible"]:
                status = "FAIL" if focus in violating else "PASS"
            else:
                status = "UNCLASSIFIED"
            statuses[(rule_id, focus)] = status
    return statuses


def test_every_sparql_transition_is_selected_for_supported_property_edits():
    queries = _queries()
    mutations = [
        (EX.Flight_Single, EX.hasRiserHeight, Literal(270.0, datatype=XSD.float)),
        (EX.Flight_Single, EX.hasTreadLength, Literal(150.0, datatype=XSD.float)),
        (EX.Flight_Single, EX.hasNosingLength, Literal(5.0, datatype=XSD.float)),
        (EX.Flight_Single, EX.hasNumberOfRisers, Literal(25, datatype=XSD.integer)),
        (EX.Flight_Single, EX.hasNumberOfRisers, Literal(2, datatype=XSD.integer)),
        (EX.Flight_MultiA, EX.hasRiserHeight, Literal(190.0, datatype=XSD.float)),
        (EX.Guardrail_1, EX.hasGuardrailHeight, Literal(1100.0, datatype=XSD.float)),
        (EX.Handrail_1, EX.hasHandrailHeight, Literal(950.0, datatype=XSD.float)),
        (EX.Handrail_1, EX.hasHandrailHeight, Literal(1010.0, datatype=XSD.float)),
        (EX.LandingHandrail_1, EX.hasLandingHandrailHeight,
         Literal(1100.0, datatype=XSD.float)),
    ]

    total_transitions = 0
    covered_rule_ids = set()
    for focus, predicate, new_value in mutations:
        before = _baseline()
        after = _clone(before)
        after.remove((focus, predicate, None))
        after.add((focus, predicate, new_value))

        old = _statuses(before, queries)
        new = _statuses(after, queries)
        transitions = {
            pair for pair in old.keys() | new.keys()
            if old.get(pair) != new.get(pair)
        }
        selected = {
            (item.rule_id, item.focus_node)
            for item in select_affected_rule_instances(before, after)
        }
        missed = transitions - selected
        assert not missed, (predicate, sorted((rid, str(node)) for rid, node in missed))
        total_transitions += len(transitions)
        covered_rule_ids.update(rule_id for rule_id, _ in transitions)

    # Missing-value edits must also select rules whose status becomes unknown.
    before = _baseline()
    after = _clone(before)
    after.remove((EX.Flight_Single, EX.hasRiserHeight, None))
    old = _statuses(before, queries)
    new = _statuses(after, queries)
    transitions = {
        pair for pair in old.keys() | new.keys()
        if old.get(pair) != new.get(pair)
    }
    selected = {
        (item.rule_id, item.focus_node)
        for item in select_affected_rule_instances(before, after)
    }
    missed = transitions - selected
    assert not missed, sorted((rid, str(node)) for rid, node in missed)
    total_transitions += len(transitions)
    covered_rule_ids.update(rule_id for rule_id, _ in transitions)
    assert covered_rule_ids == set(range(1, 15)), sorted(covered_rule_ids)

    print(
        "PASS: all 14 active rules were exercised by property-value or missing-value edits; "
        f"{total_transitions} SPARQL status transitions, 0 missed"
    )


if __name__ == "__main__":
    test_every_sparql_transition_is_selected_for_supported_property_edits()
