"""Reproducible graph-level experiment for dependency-aware rule selection.

The experiment compares ontology-driven selection with exhaustive evaluation of
Rules 9 and 10 after structural changes to synthetic stair-flight relationships.
It measures candidate-set reduction and missed transitions, not wall-clock speed.
"""
from __future__ import annotations

import argparse
import ast
import csv
import json
import sys
from pathlib import Path

from rdflib import Graph, Literal, Namespace
from rdflib.namespace import RDF, XSD

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))

from dependency_engine import select_affected_rule_instances

STAIR = Namespace("http://example.com/stairOntology#")
ONTOLOGY = SRC / "stair_ontology.ttl"



def load_sparql_rule_queries():
    """Read the literal query dictionary from the repository's SPARQL evaluator."""
    source = (SRC / "compliance_gui.py").read_text(encoding="utf-8")
    tree = ast.parse(source)
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name == "evaluate_rules_via_sparql":
            for statement in node.body:
                if (isinstance(statement, ast.Assign)
                        and any(isinstance(target, ast.Name) and target.id == "rule_queries"
                                for target in statement.targets)):
                    return ast.literal_eval(statement.value)
    raise RuntimeError("Could not locate rule_queries in evaluate_rules_via_sparql")


def sparql_violations(graph, rule_id, query_rules):
    """Execute the production SPARQL query and return its violating focus nodes."""
    return {row[0] for row in graph.query(query_rules[rule_id]["query"])}

def clone(graph):
    out = Graph()
    for triple in graph:
        out.add(triple)
    return out


def add_storey(graph, storey):
    graph.add((storey, RDF.type, STAIR.BuildingStorey))


def add_stair(graph, stair, storey):
    graph.add((stair, RDF.type, STAIR.Stair))
    graph.add((stair, STAIR.isPartOf, storey))


def add_flight(graph, flight, stair, h, n):
    graph.add((flight, RDF.type, STAIR.StairFlight))
    graph.add((flight, STAIR.isPartOf, stair))
    graph.add((stair, STAIR.hasFlight, flight))
    graph.add((flight, STAIR.hasRiserHeight, Literal(h, datatype=XSD.float)))
    graph.add((flight, STAIR.hasNumberOfRisers, Literal(n, datatype=XSD.integer)))
    graph.add((flight, STAIR.hasClimbHeight, Literal(h * n, datatype=XSD.float)))
    graph.add((flight, STAIR.isContainedInStorey, STAIR.Storey_1))


def make_baseline(unrelated_count):
    graph = Graph()
    graph.parse(str(ONTOLOGY), format="turtle")
    storey = STAIR.Storey_1
    add_storey(graph, storey)

    stair_a, stair_b = STAIR.Stair_A, STAIR.Stair_B
    add_stair(graph, stair_a, storey)
    add_stair(graph, stair_b, storey)
    add_flight(graph, STAIR.Flight_Moved, stair_a, h=200.0, n=16)       # 3200 mm
    add_flight(graph, STAIR.Flight_OldSibling, stair_a, h=175.0, n=16) # 2800 mm
    add_flight(graph, STAIR.Flight_NewSibling, stair_b, h=200.0, n=16) # 3200 mm

    for i in range(unrelated_count):
        stair = STAIR[f"UnrelatedStair_{i}"]
        flight = STAIR[f"UnrelatedFlight_{i}"]
        add_stair(graph, stair, storey)
        add_flight(graph, flight, stair, h=175.0, n=10)

    return graph


def remove_flight(graph, flight):
    for triple in list(graph.triples((flight, None, None))):
        graph.remove(triple)
    for triple in list(graph.triples((None, None, flight))):
        graph.remove(triple)


def make_scenario(operation, unrelated_count):
    before = make_baseline(unrelated_count)
    after = clone(before)

    moved = STAIR.Flight_Moved
    stair_a, stair_b = STAIR.Stair_A, STAIR.Stair_B

    if operation == "move":
        after.remove((moved, STAIR.isPartOf, stair_a))
        after.add((moved, STAIR.isPartOf, stair_b))
        after.remove((stair_a, STAIR.hasFlight, moved))
        after.add((stair_b, STAIR.hasFlight, moved))
    elif operation == "add":
        add_flight(after, STAIR.Flight_Added, stair_b, h=175.0, n=16)  # 2800 mm
    elif operation == "remove":
        remove_flight(after, moved)
    else:
        raise ValueError(operation)

    return before, after


def instance_status(graph, rule_id, flight):
    if (flight, RDF.type, STAIR.StairFlight) not in graph:
        return "NOT_PRESENT"

    parents = {
        parent for parent in graph.objects(flight, STAIR.isPartOf)
        if (parent, RDF.type, STAIR.Stair) in graph
    }
    if len(parents) != 1:
        return "INSUFFICIENT_INFORMATION"

    parent = next(iter(parents))
    canonical_children = {
        child for child in graph.subjects(STAIR.isPartOf, parent)
        if (child, RDF.type, STAIR.StairFlight) in graph
    }
    reverse_children = {
        child for child in graph.objects(parent, STAIR.hasFlight)
        if (child, RDF.type, STAIR.StairFlight) in graph
    }
    if canonical_children != reverse_children:
        return "INSUFFICIENT_INFORMATION"
    sibling_count = len(canonical_children)

    if rule_id == 9 and sibling_count != 1:
        return "NOT_APPLICABLE"
    if rule_id == 10 and sibling_count <= 1:
        return "NOT_APPLICABLE"

    h_values = list(graph.objects(flight, STAIR.hasRiserHeight))
    n_values = list(graph.objects(flight, STAIR.hasNumberOfRisers))
    if not h_values or not n_values:
        return "INSUFFICIENT_INFORMATION"

    climb = float(h_values[0]) * float(n_values[0])
    threshold = 4000.0 if rule_id == 9 else 3000.0
    return "PASS" if climb <= threshold else "FAIL"


def run_case(operation, unrelated_count):
    before, after = make_scenario(operation, unrelated_count)
    selected = select_affected_rule_instances(before, after)
    selected_pairs = {
        (item.rule_id, item.focus_node)
        for item in selected if item.rule_id in (9, 10)
    }
    query_rules = load_sparql_rule_queries()
    sparql_before = {rid: sparql_violations(before, rid, query_rules) for rid in (9, 10)}
    sparql_after = {rid: sparql_violations(after, rid, query_rules) for rid in (9, 10)}

    all_flights = (
        set(before.subjects(RDF.type, STAIR.StairFlight))
        | set(after.subjects(RDF.type, STAIR.StairFlight))
    )
    potential_pairs = {(rid, flight) for rid in (9, 10) for flight in all_flights}

    # Independent exhaustive reference: determine applicability and outcomes
    # directly from the graph structure and the formalized Rule 9/10 formulas.
    # This deliberately does NOT call dependency_engine.rule_instance_applicable,
    # avoiding circular validation of the selector's applicability pruning.
    full_pairs = set()
    changed_pairs = set()
    created_pairs = set()
    removed_pairs = set()
    sparql_mismatches = set()
    for rule_id, flight in potential_pairs:
        old = instance_status(before, rule_id, flight)
        new = instance_status(after, rule_id, flight)
        # Cross-check the independent reference formula against the actual
        # production SPARQL query whenever the rule is applicable and complete.
        if old in ("PASS", "FAIL") and ((flight in sparql_before[rule_id]) != (old == "FAIL")):
            sparql_mismatches.add((rule_id, flight, "before", old))
        if new in ("PASS", "FAIL") and ((flight in sparql_after[rule_id]) != (new == "FAIL")):
            sparql_mismatches.add((rule_id, flight, "after", new))
        old_present = old != "NOT_PRESENT"
        new_present = new != "NOT_PRESENT"
        old_eligible = old not in ("NOT_PRESENT", "NOT_APPLICABLE")
        new_eligible = new not in ("NOT_PRESENT", "NOT_APPLICABLE")

        if old_eligible or new_eligible:
            full_pairs.add((rule_id, flight))

        if not old_present and new_present and new_eligible:
            created_pairs.add((rule_id, flight))
        elif old_present and not new_present and old_eligible:
            removed_pairs.add((rule_id, flight))
        elif old_present and new_present and old != new:
            changed_pairs.add((rule_id, flight))

    required_pairs = changed_pairs | created_pairs | removed_pairs
    missed = required_pairs - selected_pairs
    extra = selected_pairs - required_pairs
    return {
        "operation": operation,
        "unrelated_single_flight_stairs": unrelated_count,
        "flight_count_union": len(all_flights),
        "potential_rule_instance_pairs": len(potential_pairs),
        "full_rule_instance_candidates": len(full_pairs),
        "selected_rule_instance_candidates": len(selected_pairs),
        "actual_status_transitions": len(changed_pairs),
        "newly_created_eligible_pairs": len(created_pairs),
        "removed_eligible_pairs": len(removed_pairs),
        "required_rule_instance_changes": len(required_pairs),
        "missed_transitions": len(missed),
        "sparql_discrepancies": len(sparql_mismatches),
        "sparql_mismatch_details": [
            {"rule_id": rid, "focus_node": str(node), "state": state, "reference_status": status}
            for rid, node, state, status in sorted(
                sparql_mismatches, key=lambda item: (item[0], str(item[1]), item[2])
            )
        ],
        "extra_selected_pairs": len(extra),
        "candidate_reduction_percent": round(
            100.0 * (1.0 - len(selected_pairs) / len(full_pairs)), 4
        ) if full_pairs else 0.0,
        "missed_pair_ids": [
            {"rule_id": rid, "focus_node": str(node)}
            for rid, node in sorted(missed, key=lambda x: (x[0], str(x[1])))
        ],
        "selected_pairs": [
            {"rule_id": rid, "focus_node": str(node)}
            for rid, node in sorted(selected_pairs, key=lambda x: (x[0], str(x[1])))
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--unrelated-counts", nargs="+", type=int,
        default=[20, 100, 500],
        help="Number of unrelated one-flight stairs in each synthetic graph",
    )
    parser.add_argument(
        "--out", default=str(ROOT / "data" / "results" / "dependency_study.json")
    )
    args = parser.parse_args()

    rows = []
    for count in args.unrelated_counts:
        if count < 0:
            parser.error("unrelated counts must be non-negative")
        for operation in ("move", "add", "remove"):
            row = run_case(operation, count)
            rows.append(row)
            print(
                f'{operation:6s} N={count:4d} '
                f'full={row["full_rule_instance_candidates"]:4d} '
                f'selected={row["selected_rule_instance_candidates"]:2d} '
                f'changed={row["actual_status_transitions"]:2d} '
                f'missed={row["missed_transitions"]:2d} '
                f'SPARQL_mismatch={row["sparql_discrepancies"]:2d} '
                f'reduction={row["candidate_reduction_percent"]:7.2f}%'
            )

    report = {
        "study": "synthetic_structural_dependency_selection",
        "scope": "Rules 9 and 10 only; graph-level candidate selection and exhaustive outcome comparison",
        "not_claimed": [
            "regulatory ground truth",
            "IFC parsing or RDF construction speedup",
            "SPARQL/SHACL execution speedup",
            "validation on independently collected projects",
        ],
        "cases": rows,
        "summary": {
            "n_cases": len(rows),
            "n_with_missed_transitions": sum(r["missed_transitions"] > 0 for r in rows),
            "total_missed_transitions": sum(r["missed_transitions"] for r in rows),
            "n_cases_with_sparql_discrepancy": sum(r["sparql_discrepancies"] > 0 for r in rows),
            "total_sparql_discrepancies": sum(r["sparql_discrepancies"] for r in rows),
            "total_full_rule_instance_candidates": sum(
                r["full_rule_instance_candidates"] for r in rows
            ),
            "total_selected_rule_instance_candidates": sum(
                r["selected_rule_instance_candidates"] for r in rows
            ),
            "total_actual_status_transitions": sum(
                r["actual_status_transitions"] for r in rows
            ),
            "total_newly_created_eligible_pairs": sum(
                r["newly_created_eligible_pairs"] for r in rows
            ),
            "total_removed_eligible_pairs": sum(
                r["removed_eligible_pairs"] for r in rows
            ),
            "total_required_rule_instance_changes": sum(
                r["required_rule_instance_changes"] for r in rows
            ),
            "total_extra_selected_pairs": sum(r["extra_selected_pairs"] for r in rows),
            "aggregate_candidate_reduction_percent": round(
                100.0 * (
                    1.0 - sum(r["selected_rule_instance_candidates"] for r in rows)
                    / sum(r["full_rule_instance_candidates"] for r in rows)
                ), 4
            ) if rows else None,
            "candidate_precision_percent": round(
                100.0 * (
                    sum(r["required_rule_instance_changes"] for r in rows)
                    / sum(r["selected_rule_instance_candidates"] for r in rows)
                ), 4
            ) if rows and sum(r["selected_rule_instance_candidates"] for r in rows) else None,
            "min_candidate_reduction_percent": min(
                r["candidate_reduction_percent"] for r in rows
            ) if rows else None,
            "max_candidate_reduction_percent": max(
                r["candidate_reduction_percent"] for r in rows
            ) if rows else None,
        },
    }

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")

    csv_path = out.with_suffix(".csv")
    fields = [
        "operation", "unrelated_single_flight_stairs", "flight_count_union",
        "potential_rule_instance_pairs", "full_rule_instance_candidates",
        "selected_rule_instance_candidates", "actual_status_transitions",
        "newly_created_eligible_pairs", "removed_eligible_pairs",
        "required_rule_instance_changes", "missed_transitions",
        "sparql_discrepancies", "extra_selected_pairs", "candidate_reduction_percent",
    ]
    with csv_path.open("w", newline="", encoding="utf-8-sig") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            writer.writerow({field: row[field] for field in fields})

    print("JSON:", out)
    print("CSV:", csv_path)
    print("SUMMARY:", json.dumps(report["summary"], indent=2))


if __name__ == "__main__":
    main()
