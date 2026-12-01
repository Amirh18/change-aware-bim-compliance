"""Compound multi-component graph-change study for change-aware rule selection.

This study supplements the 72 single-edit IFC mutation protocol and the
Rule 9/10 move/add/remove study. It applies compound property, class, and
parent-flight relationship edits to a synthetic RDF graph containing multiple
stairs, flights, guardrails, handrails, and landing handrails. The ontology-
driven selector is compared with exhaustive evaluation of all 14 active
SPARQL rule targets in the before and after graphs.

This is a graph-level controlled experiment. It is not an IFC parsing study,
not a set of independent projects, and not regulatory ground truth.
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

from dependency_engine import select_affected_rule_instances  # noqa: E402
from semantic_checks import classify_rule_contexts  # noqa: E402

EX = Namespace("http://example.com/stairOntology#")
ONTOLOGY = SRC / "stair_ontology.ttl"


def load_queries():
    source = (SRC / "compliance_gui.py").read_text(encoding="utf-8")
    tree = ast.parse(source)
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name == "evaluate_rules_via_sparql":
            for statement in node.body:
                if (isinstance(statement, ast.Assign)
                        and any(isinstance(t, ast.Name) and t.id == "rule_queries"
                                for t in statement.targets)):
                    return ast.literal_eval(statement.value)
    raise RuntimeError("Could not locate active SPARQL rule queries")


def clone(graph: Graph) -> Graph:
    result = Graph()
    for triple in graph:
        result.add(triple)
    return result


def add_storey(graph: Graph, storey):
    graph.add((storey, RDF.type, EX.BuildingStorey))


def add_stair(graph: Graph, stair, storey):
    graph.add((stair, RDF.type, EX.Stair))
    graph.add((stair, EX.isPartOf, storey))


def add_flight(graph: Graph, flight, stair, *, h=175.0, g=280.0, r=15.0, n=16):
    graph.add((flight, RDF.type, EX.StairFlight))
    graph.add((flight, EX.isPartOf, stair))
    graph.add((stair, EX.hasFlight, flight))
    graph.add((flight, EX.isContainedInStorey, EX.Storey_Main))
    values = (
        (EX.hasRiserHeight, h, XSD.float),
        (EX.hasTreadLength, g, XSD.float),
        (EX.hasNosingLength, r, XSD.float),
        (EX.hasNumberOfRisers, n, XSD.integer),
        (EX.hasClimbHeight, h * n, XSD.float),
    )
    for predicate, value, datatype in values:
        graph.add((flight, predicate, Literal(value, datatype=datatype)))


def set_value(graph: Graph, node, predicate, value, datatype=XSD.float):
    graph.remove((node, predicate, None))
    if value is not None:
        graph.add((node, predicate, Literal(value, datatype=datatype)))


def move_flight(graph: Graph, flight, old_parent, new_parent):
    graph.remove((flight, EX.isPartOf, old_parent))
    graph.remove((old_parent, EX.hasFlight, flight))
    graph.add((flight, EX.isPartOf, new_parent))
    graph.add((new_parent, EX.hasFlight, flight))


def remove_flight(graph: Graph, flight):
    for triple in list(graph.triples((flight, None, None))):
        graph.remove(triple)
    for triple in list(graph.triples((None, None, flight))):
        graph.remove(triple)


def add_railing(graph: Graph, node, class_uri, predicate, value):
    graph.add((node, RDF.type, class_uri))
    graph.add((node, predicate, Literal(value, datatype=XSD.float)))


def reclassify_railing(graph: Graph, node, old_class, old_property,
                       new_class, new_property, new_value):
    graph.remove((node, RDF.type, old_class))
    graph.remove((node, old_property, None))
    graph.add((node, RDF.type, new_class))
    if new_value is not None:
        graph.add((node, new_property, Literal(new_value, datatype=XSD.float)))


def make_baseline(unrelated_count: int) -> Graph:
    graph = Graph().parse(str(ONTOLOGY), format="turtle")
    add_storey(graph, EX.Storey_Main)
    add_stair(graph, EX.Stair_A, EX.Storey_Main)
    add_stair(graph, EX.Stair_B, EX.Storey_Main)

    # Three focal flights: two in Stair A and one in Stair B.
    add_flight(graph, EX.Flight_Moved, EX.Stair_A)
    add_flight(graph, EX.Flight_OldSibling, EX.Stair_A)
    add_flight(graph, EX.Flight_NewSibling, EX.Stair_B)

    # Three separately typed railing components exercise rule-target
    # reclassification and role-specific measurement dependencies.
    add_railing(graph, EX.Guardrail_1, EX.Guardrail, EX.hasGuardrailHeight, 1100.0)
    add_railing(graph, EX.Handrail_1, EX.Handrail, EX.hasHandrailHeight, 950.0)
    add_railing(graph, EX.LandingHandrail_1, EX.LandingHandrail,
                EX.hasLandingHandrailHeight, 1100.0)

    # Unrelated single-flight stairs form a controlled background population.
    for index in range(unrelated_count):
        stair = EX[f"UnrelatedStair_{index}"]
        flight = EX[f"UnrelatedFlight_{index}"]
        add_stair(graph, stair, EX.Storey_Main)
        add_flight(graph, flight, stair, h=175.0, g=280.0, r=15.0, n=10)
    return graph


def make_scenario(name: str, unrelated_count: int):
    before = make_baseline(unrelated_count)
    after = clone(before)

    if name == "move_plus_dimensions":
        # One flight is moved to a second parent while its geometry and riser
        # count change. The old and new sibling flights have unchanged data,
        # but their single-/multi-flight rule context changes.
        move_flight(after, EX.Flight_Moved, EX.Stair_A, EX.Stair_B)
        set_value(after, EX.Flight_Moved, EX.hasRiserHeight, 205.0)
        set_value(after, EX.Flight_Moved, EX.hasTreadLength, 200.0)
        set_value(after, EX.Flight_Moved, EX.hasNosingLength, 8.0)
        set_value(after, EX.Flight_Moved, EX.hasNumberOfRisers, 17, XSD.integer)
        set_value(after, EX.Flight_Moved, EX.hasClimbHeight, 205.0 * 17)

    elif name == "add_flight_to_single_parent":
        # Adding a second flight changes the existing flight's applicability,
        # even though its own geometric properties are unchanged.
        add_flight(after, EX.Flight_Added, EX.Stair_B,
                   h=200.0, g=280.0, r=15.0, n=16)

    elif name == "remove_flight_from_multi_parent":
        # Removing one flight changes the surviving sibling's context.
        remove_flight(after, EX.Flight_Moved)

    elif name == "multi_railing_reclassification":
        # Three separate components change role and role-specific property.
        reclassify_railing(
            after, EX.Guardrail_1, EX.Guardrail, EX.hasGuardrailHeight,
            EX.Handrail, EX.hasHandrailHeight, 880.0,
        )
        reclassify_railing(
            after, EX.Handrail_1, EX.Handrail, EX.hasHandrailHeight,
            EX.LandingHandrail, EX.hasLandingHandrailHeight, 1080.0,
        )
        reclassify_railing(
            after, EX.LandingHandrail_1, EX.LandingHandrail,
            EX.hasLandingHandrailHeight, EX.Handrail, EX.hasHandrailHeight, 950.0,
        )

    elif name == "coordinated_multi_component":
        # Combined proposal: two parent stair neighbourhoods change; one
        # flight is moved, another is added, two existing flights receive
        # geometry edits, and three railing components receive role/height
        # or completeness changes.
        move_flight(after, EX.Flight_Moved, EX.Stair_A, EX.Stair_B)
        add_flight(after, EX.Flight_Added, EX.Stair_A,
                   h=180.0, g=270.0, r=15.0, n=16)

        set_value(after, EX.Flight_Moved, EX.hasRiserHeight, 190.0)
        set_value(after, EX.Flight_Moved, EX.hasNumberOfRisers, 17, XSD.integer)
        set_value(after, EX.Flight_Moved, EX.hasClimbHeight, 190.0 * 17)

        set_value(after, EX.Flight_OldSibling, EX.hasRiserHeight, 210.0)
        set_value(after, EX.Flight_OldSibling, EX.hasNosingLength, 8.0)
        set_value(after, EX.Flight_OldSibling, EX.hasClimbHeight, 210.0 * 16)

        set_value(after, EX.Flight_NewSibling, EX.hasTreadLength, 200.0)
        set_value(after, EX.Flight_NewSibling, EX.hasNumberOfRisers, 18, XSD.integer)
        set_value(after, EX.Flight_NewSibling, EX.hasClimbHeight, 175.0 * 18)

        set_value(after, EX.Guardrail_1, EX.hasGuardrailHeight, 1050.0)
        set_value(after, EX.Handrail_1, EX.hasHandrailHeight, 930.0)
        set_value(after, EX.LandingHandrail_1,
                  EX.hasLandingHandrailHeight, None)

    else:
        raise ValueError(f"Unknown scenario: {name}")

    return before, after


def load_statuses(graph: Graph, queries):
    statuses = {}
    eligible_pairs = set()
    for rule_id, rule in queries.items():
        precheck = classify_rule_contexts(graph, rule_id, rule["target"])
        violating = {row[0] for row in graph.query(rule["query"])}
        for focus in precheck["all_targets"]:
            pair = (rule_id, focus)
            if focus in precheck["not_applicable"]:
                status = "NOT_APPLICABLE"
            elif focus in precheck["missing"]:
                status = "INSUFFICIENT_INFORMATION"
            elif focus in precheck["eligible"]:
                status = "FAIL" if focus in violating else "PASS"
                eligible_pairs.add(pair)
            else:
                status = "UNCLASSIFIED"
            statuses[pair] = status
    return statuses, eligible_pairs


def run_case(name: str, unrelated_count: int, queries=None):
    queries = queries or load_queries()
    before, after = make_scenario(name, unrelated_count)
    old_status, old_eligible = load_statuses(before, queries)
    new_status, new_eligible = load_statuses(after, queries)

    all_pairs = old_status.keys() | new_status.keys()
    transitions = {
        pair for pair in all_pairs
        if pair in old_status and pair in new_status
        and old_status[pair] != new_status[pair]
    }
    created = {
        pair for pair in new_eligible - set(old_status)
    }
    removed = {
        pair for pair in old_eligible - set(new_status)
    }
    required = transitions | created | removed

    selected = {
        (item.rule_id, item.focus_node)
        for item in select_affected_rule_instances(before, after)
    }
    missed = required - selected
    extra = selected - required

    full_pairs = old_eligible | new_eligible
    # A selector candidate should never be claimed as an observed transition
    # unless it is in the exhaustive changed/new/removed reference set.
    # Unchanged but selected candidates are counted as extras (conservative
    # over-selection), not as successful transitions.

    return {
        "scenario": name,
        "unrelated_single_flight_stairs": unrelated_count,
        "full_eligible_rule_instance_pairs": len(full_pairs),
        "selected_rule_instance_candidates": len(selected),
        "status_transitions": len(transitions),
        "newly_eligible_pairs": len(created),
        "removed_eligible_pairs": len(removed),
        "required_rule_instance_changes": len(required),
        "missed_required_changes": len(missed),
        "extra_selected_candidates": len(extra),
        "candidate_reduction_percent": round(
            100.0 * (1.0 - len(selected) / len(full_pairs)), 4
        ) if full_pairs else None,
        "candidate_precision_percent": round(
            100.0 * len(required) / len(selected), 4
        ) if selected else None,
        "missed_pairs": [
            {"rule_id": rid, "focus_node": str(node),
             "before": old_status.get((rid, node)),
             "after": new_status.get((rid, node))}
            for rid, node in sorted(missed, key=lambda x: (x[0], str(x[1])))
        ],
        "extra_pairs": [
            {"rule_id": rid, "focus_node": str(node),
             "before": old_status.get((rid, node)),
             "after": new_status.get((rid, node))}
            for rid, node in sorted(extra, key=lambda x: (x[0], str(x[1])))
        ],
        "changed_rule_ids": sorted({rid for rid, _ in required}),
    }


def run_study(unrelated_counts=(20, 100, 500)):
    queries = load_queries()
    scenarios = (
        "move_plus_dimensions",
        "add_flight_to_single_parent",
        "remove_flight_from_multi_parent",
        "multi_railing_reclassification",
        "coordinated_multi_component",
    )
    rows = [
        run_case(name, count, queries)
        for count in unrelated_counts
        for name in scenarios
    ]
    total_full = sum(row["full_eligible_rule_instance_pairs"] for row in rows)
    total_selected = sum(row["selected_rule_instance_candidates"] for row in rows)
    total_required = sum(row["required_rule_instance_changes"] for row in rows)
    total_missed = sum(row["missed_required_changes"] for row in rows)
    total_extra = sum(row["extra_selected_candidates"] for row in rows)
    report = {
        "study": "synthetic_compound_multi_component_graph_change_selection",
        "scope": (
            "Five compound graph-change patterns at each of three background sizes; "
            "all 14 active SPARQL rule targets; ontology-declared dependency selection "
            "compared with exhaustive before/after target evaluation."
        ),
        "not_claimed": [
            "independent IFC projects or independent project samples",
            "IFC parsing or RDF construction performance",
            "runtime speedup",
            "regulatory ground truth or expert adjudication",
            "universal dependency completeness",
            "geometry-derived or unmodeled dependencies",
        ],
        "cases": rows,
        "summary": {
            "n_scenario_size_runs": len(rows),
            "n_compound_patterns": 5,
            "background_sizes": list(unrelated_counts),
            "total_full_eligible_rule_instance_pairs": total_full,
            "total_selected_rule_instance_candidates": total_selected,
            "total_required_rule_instance_changes": total_required,
            "total_missed_required_changes": total_missed,
            "total_extra_selected_candidates": total_extra,
            "total_status_transitions": sum(row["status_transitions"] for row in rows),
            "total_newly_eligible_pairs": sum(row["newly_eligible_pairs"] for row in rows),
            "total_removed_eligible_pairs": sum(row["removed_eligible_pairs"] for row in rows),
            "aggregate_candidate_reduction_percent": round(
                100.0 * (1.0 - total_selected / total_full), 4
            ) if total_full else None,
            "aggregate_candidate_precision_percent": round(
                100.0 * total_required / total_selected, 4
            ) if total_selected else None,
        },
    }
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--unrelated-counts", nargs="+", type=int, default=[20, 100, 500])
    parser.add_argument(
        "--out", default=str(ROOT / "data" / "results" / "compound_change_study.json")
    )
    args = parser.parse_args()
    if any(count < 0 for count in args.unrelated_counts):
        parser.error("unrelated counts must be non-negative")

    report = run_study(args.unrelated_counts)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")

    csv_path = out.with_suffix(".csv")
    fields = [
        "scenario", "unrelated_single_flight_stairs",
        "full_eligible_rule_instance_pairs", "selected_rule_instance_candidates",
        "status_transitions", "newly_eligible_pairs", "removed_eligible_pairs",
        "required_rule_instance_changes", "missed_required_changes",
        "extra_selected_candidates", "candidate_reduction_percent",
        "candidate_precision_percent", "changed_rule_ids",
    ]
    with csv_path.open("w", newline="", encoding="utf-8-sig") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        for row in report["cases"]:
            record = dict(row)
            record["changed_rule_ids"] = ";".join(map(str, row["changed_rule_ids"]))
            writer.writerow({field: record[field] for field in fields})

    print("SUMMARY:", json.dumps(report["summary"], indent=2))
    for row in report["cases"]:
        print(
            f'{row["scenario"]:34s} N={row["unrelated_single_flight_stairs"]:4d} '
            f'full={row["full_eligible_rule_instance_pairs"]:5d} '
            f'selected={row["selected_rule_instance_candidates"]:3d} '
            f'required={row["required_rule_instance_changes"]:3d} '
            f'missed={row["missed_required_changes"]:2d} '
            f'extra={row["extra_selected_candidates"]:2d} '
            f'reduction={row["candidate_reduction_percent"]:7.2f}%'
        )
    print("JSON:", out)
    print("CSV:", csv_path)


if __name__ == "__main__":
    main()
