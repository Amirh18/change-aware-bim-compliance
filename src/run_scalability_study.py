"""Controlled RDF/SHACL scalability benchmark for Major Comment 4.

The benchmark scales the semantic target population while keeping the 14 active
rule definitions fixed. It compares exhaustive validation with ontology-driven
rule-instance selection after a compound property edit to one focal flight.

This is a synthetic RDF graph benchmark, not an IFC parsing benchmark or a
collection of independent building projects. The 57.9 MB confidential IFC
remains a separate case study.

Run from the package root:
  python src/run_scalability_study.py --flights 49 100 250 500 --repetitions 3
  python src/run_scalability_study.py --engine sparql --flights 49 100 250 500
"""
from __future__ import annotations

import argparse
import ast
import csv
import gc
import json
import platform
import re
import statistics
import sys
import time
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

from rdflib import BNode, Graph, Literal, Namespace, URIRef
from rdflib.namespace import RDF, XSD

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))

from dependency_engine import select_affected_rule_instances  # noqa: E402
from semantic_checks import classify_rule_contexts  # noqa: E402

EX = Namespace("http://example.com/stairOntology#")
SH = Namespace("http://www.w3.org/ns/shacl#")
ONTOLOGY = SRC / "stair_ontology.ttl"
GUI_SOURCE = SRC / "compliance_gui.py"
RULE_SET_MAP = {
    # Nested, representative subsets of the existing production rule set.
    # Four-rule and eight-rule subsets include both flight and railing targets.
    4: (1, 2, 11, 13),
    8: (1, 2, 3, 4, 11, 12, 13, 14),
    14: tuple(range(1, 15)),
}


def cpu_model_name():
    """Return a best-effort CPU model name without external dependencies."""
    try:
        for line in Path("/proc/cpuinfo").read_text(encoding="utf-8").splitlines():
            if line.lower().startswith("model name") and ":" in line:
                return line.split(":", 1)[1].strip()
    except OSError:
        pass
    return platform.processor() or platform.machine()


def total_memory_gb():
    try:
        page_size = __import__("os").sysconf("SC_PAGE_SIZE")
        page_count = __import__("os").sysconf("SC_PHYS_PAGES")
        return round(page_size * page_count / (1024 ** 3), 2)
    except (ValueError, OSError, AttributeError):
        return None


def load_queries():
    """Extract the 14 active rule definitions without importing the Tk GUI."""
    source = GUI_SOURCE.read_text(encoding="utf-8")
    tree = ast.parse(source)
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name == "evaluate_rules_via_sparql":
            for statement in node.body:
                if (
                    isinstance(statement, ast.Assign)
                    and any(isinstance(t, ast.Name) and t.id == "rule_queries"
                            for t in statement.targets)
                ):
                    return ast.literal_eval(statement.value)
    raise RuntimeError("Could not locate active SPARQL rule queries")


def clone_graph(graph: Graph) -> Graph:
    clone = Graph()
    for triple in graph:
        clone.add(triple)
    return clone


def filter_rule_metadata(graph: Graph, active_rule_ids) -> Graph:
    """Return a copy whose ontology metadata exposes only selected active rules."""
    active = {int(value) for value in active_rule_ids}
    filtered = clone_graph(graph)
    for resource in list(filtered.subjects(RDF.type, EX.ComplianceRule)):
        raw_id = filtered.value(resource, EX.ruleNumber)
        if raw_id is None or int(raw_id) not in active:
            for triple in list(filtered.triples((resource, None, None))):
                filtered.remove(triple)
            for triple in list(filtered.triples((None, None, resource))):
                filtered.remove(triple)
    return filtered


def set_value(graph: Graph, node, predicate, value, datatype=XSD.float):
    graph.remove((node, predicate, None))
    graph.add((node, predicate, Literal(value, datatype=datatype)))


def add_flight(graph, flight, stair, storey, index):
    graph.add((flight, RDF.type, EX.StairFlight))
    graph.add((flight, EX.isPartOf, stair))
    graph.add((stair, EX.hasFlight, flight))
    graph.add((flight, EX.isContainedInStorey, storey))

    # Deterministic heterogeneity gives the full rule set both passing and
    # failing targets while preserving complete inputs for the main rules.
    h, g, r, n = 175.0, 280.0, 15.0, 16
    if index % 17 == 0:
        h, g = 220.0, 200.0
    if index % 19 == 0:
        r = 8.0
    if index % 23 == 0:
        n = 23
    if index % 29 == 0:
        h, n = 205.0, 20

    graph.add((flight, EX.hasRiserHeight, Literal(h, datatype=XSD.float)))
    graph.add((flight, EX.hasTreadLength, Literal(g, datatype=XSD.float)))
    graph.add((flight, EX.hasNosingLength, Literal(r, datatype=XSD.float)))
    graph.add((flight, EX.hasNumberOfRisers, Literal(n, datatype=XSD.integer)))
    graph.add((flight, EX.hasClimbHeight, Literal(h * n, datatype=XSD.float)))


def build_scaled_graph(n_flights: int):
    """Build a deterministic stair/railing graph with n_flights exact targets.

    Flight groups include one-flight and multi-flight stairs so that
    Rules 9 and 10 both have applicable contexts. Railing density is calibrated
    to the 59/49 ratio reported for the confidential large-IFC case.
    """
    if n_flights < 3:
        raise ValueError("At least three flights are required to exercise both contexts.")

    graph = Graph()
    graph.parse(str(ONTOLOGY), format="turtle")

    # Match the entity ratios in the confidential case study at the
    # reference scale: 49 flights, 17 stairs, and 26 storeys. Keep one
    # single-flight stair (Rule 9 context) and distribute the remaining
    # flights over multi-flight stairs (Rule 10 context).
    stair_count = max(2, round(n_flights * 17 / 49))
    multi_stair_count = stair_count - 1
    remaining_flights = n_flights - 1
    group_sizes = [1]
    base_per_multi = remaining_flights // multi_stair_count
    remainder = remaining_flights % multi_stair_count
    for i in range(multi_stair_count):
        group_sizes.append(base_per_multi + (1 if i < remainder else 0))

    storey_count = max(1, round(n_flights * 26 / 49))
    storeys = [EX[f"ScaleStorey_{i:05d}"] for i in range(storey_count)]
    for storey in storeys:
        graph.add((storey, RDF.type, EX.BuildingStorey))

    flights = []
    stairs = []
    flight_index = 0
    focal_flight = None
    focal_parent = None

    for stair_index, group_size in enumerate(group_sizes):
        stair = EX[f"ScaleStair_{stair_index:06d}"]
        storey = storeys[stair_index % storey_count]
        graph.add((stair, RDF.type, EX.Stair))
        graph.add((stair, EX.isPartOf, storey))
        stairs.append(stair)

        group_flights = []
        for local_index in range(group_size):
            flight = EX[f"ScaleFlight_{flight_index:07d}"]
            add_flight(graph, flight, stair, storey, flight_index)
            group_flights.append(flight)
            flights.append(flight)
            flight_index += 1

        # Use the first flight in the first multi-flight stair as the focal target.
        if group_size > 1 and focal_flight is None:
            focal_flight = group_flights[0]
            focal_parent = stair

    # Match the observed large-IFC railing/flight density (~1.20), with all
    # three role-specific target classes represented.
    n_railings = round(n_flights * 59 / 49)
    railing_classes = (
        (EX.Guardrail, EX.hasGuardrailHeight, 1050.0),
        (EX.Handrail, EX.hasHandrailHeight, 950.0),
        (EX.LandingHandrail, EX.hasLandingHandrailHeight, 1100.0),
    )
    for i in range(n_railings):
        flight = flights[i % len(flights)]
        railing_class, height_property, height = railing_classes[i % len(railing_classes)]
        railing = EX[f"ScaleRailing_{i:07d}"]
        graph.add((railing, RDF.type, railing_class))
        graph.add((railing, EX.isPartOf, flight))
        graph.add((flight, EX.hasRailing, railing))
        graph.add((railing, height_property, Literal(height, datatype=XSD.float)))
        graph.add((railing, EX.hasRailingHeight, Literal(height, datatype=XSD.float)))

    if focal_flight is None or focal_parent is None:
        raise RuntimeError("Could not construct a multi-flight focal stair.")

    metadata = {
        "flights": len(flights),
        "stairs": len(stairs),
        "railings": n_railings,
        "storeys": storey_count,
        "focal_flight": focal_flight,
        "focal_parent": focal_parent,
        "triples": len(graph),
    }
    return graph, metadata


def make_proposal(before: Graph, focal_flight: URIRef):
    after = clone_graph(before)
    # One coordinated edit to three direct properties. The resulting status
    # transitions exercise dimensional, riser-count, and multi-flight rules.
    set_value(after, focal_flight, EX.hasRiserHeight, 220.0)
    set_value(after, focal_flight, EX.hasTreadLength, 200.0)
    set_value(after, focal_flight, EX.hasNumberOfRisers, 18, XSD.integer)
    set_value(after, focal_flight, EX.hasClimbHeight, 3960.0)
    return after


def exhaustive_statuses(graph: Graph, queries):
    statuses = {}
    eligible_pairs = set()
    violations = set()
    for rule_id, rule in queries.items():
        precheck = classify_rule_contexts(graph, rule_id, rule["target"])
        try:
            violating = {row[0] for row in graph.query(rule["query"])}
        except Exception as exc:
            raise RuntimeError(f"SPARQL rule {rule_id} failed: {exc}") from exc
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
            if focus in violating:
                violations.add(pair)
    return statuses, eligible_pairs, violations


def changed_pairs(before_status, after_status, before_eligible, after_eligible):
    all_pairs = before_status.keys() | after_status.keys()
    transitions = {
        pair for pair in all_pairs
        if pair in before_status and pair in after_status
        and before_status[pair] != after_status[pair]
    }
    created = {pair for pair in after_eligible - set(before_status)}
    removed = {pair for pair in before_eligible - set(after_status)}
    return transitions | created | removed


def group_candidates(candidates):
    by_rule = defaultdict(set)
    for item in candidates:
        by_rule[item.rule_id].add(item.focus_node)
    return by_rule


def query_with_values(query: str, nodes):
    if not nodes:
        return None
    values = "VALUES ?this { " + " ".join(f"<{node}>" for node in sorted(nodes, key=str)) + " } "
    marker = "WHERE {"
    if marker not in query:
        raise ValueError("Expected SELECT query with WHERE {")
    return query.replace(marker, marker + " " + values, 1)


def full_sparql(graph, queries):
    violations = set()
    for rule_id, rule in queries.items():
        violations.update((rule_id, row[0]) for row in graph.query(rule["query"]))
    return violations


def selective_sparql(graph, queries, candidates):
    violations = set()
    by_rule = group_candidates(candidates)
    for rule_id, nodes in by_rule.items():
        query = query_with_values(queries[rule_id]["query"], nodes)
        if query:
            violations.update((rule_id, row[0]) for row in graph.query(query))
    return violations


def build_shapes(queries, targets_by_rule=None):
    """Create class-targeted full shapes or targetNode-scoped selective shapes."""
    shapes = Graph()
    for rule_id, rule in queries.items():
        if targets_by_rule is not None and not targets_by_rule.get(rule_id):
            continue
        shape = BNode()
        shapes.add((shape, RDF.type, SH.NodeShape))
        if targets_by_rule is None:
            shapes.add((shape, SH.targetClass, EX[rule["target"]]))
        else:
            for focus in targets_by_rule[rule_id]:
                shapes.add((shape, SH.targetNode, focus))
        constraint = BNode()
        shapes.add((shape, SH.sparql, constraint))
        shapes.add((constraint, SH.message, Literal(f"Rule {rule_id}")))
        shapes.add((constraint, SH.select, Literal(rule["query"])))
    return shapes


def prepare_validation_graph(graph):
    """Mirror the study's SHACL graph-copy and containment preparation stage."""
    prepared = clone_graph(graph)
    for flight in list(prepared.subjects(RDF.type, EX.StairFlight)):
        for stair in prepared.objects(flight, EX.isPartOf):
            for storey in prepared.objects(stair, EX.isPartOf):
                if (storey, RDF.type, EX.BuildingStorey) in prepared:
                    prepared.add((flight, EX.isContainedInStorey, storey))
    return prepared


def parse_shacl_violations(results_graph):
    result_pairs = set()
    for result in results_graph.subjects(RDF.type, SH.ValidationResult):
        message = results_graph.value(result, SH.resultMessage)
        focus = results_graph.value(result, SH.focusNode)
        match = re.search(r"Rule\s+(\d+)", str(message or ""))
        if match and focus is not None:
            result_pairs.add((int(match.group(1)), focus))
    return result_pairs


def run_shacl(graph, shapes):
    try:
        from pyshacl import validate
    except ImportError as exc:
        raise RuntimeError(
            "pySHACL is not installed. Install the pinned requirements before running --engine shacl/both."
        ) from exc
    prepared = prepare_validation_graph(graph)
    conforms, results_graph, results_text = validate(
        prepared,
        shacl_graph=shapes,
        inference="rdfs",
        abort_on_first=False,
        allow_infinite=True,
        advanced=True,
    )
    return parse_shacl_violations(results_graph), bool(conforms), str(results_text)


def median_timing(fn, repetitions):
    values = []
    last = None
    for _ in range(repetitions):
        gc.collect()
        start = time.perf_counter()
        last = fn()
        values.append(time.perf_counter() - start)
    return {
        "median_seconds": statistics.median(values),
        "mean_seconds": statistics.mean(values),
        "stdev_seconds": statistics.stdev(values) if len(values) > 1 else 0.0,
        "min_seconds": min(values),
        "max_seconds": max(values),
        "samples_seconds": values,
    }, last


def run_size(n_flights, all_queries, repetitions, engine, active_rule_ids):
    graph_build_start = time.perf_counter()
    before_full, meta = build_scaled_graph(n_flights)
    after_full = make_proposal(before_full, meta["focal_flight"])
    graph_build_seconds = time.perf_counter() - graph_build_start
    serialized_ntriples_bytes = len(after_full.serialize(format="nt").encode("utf-8"))
    # Rule-count sensitivity is implemented by exposing a nested subset of the
    # already defined 14 rules, not by inventing or adding unvalidated rules.
    queries = {rid: all_queries[rid] for rid in active_rule_ids}
    before = filter_rule_metadata(before_full, active_rule_ids)
    after = filter_rule_metadata(after_full, active_rule_ids)
    del before_full, after_full

    old_status, old_eligible, _ = exhaustive_statuses(before, queries)
    new_status, new_eligible, after_sparql_violations = exhaustive_statuses(after, queries)
    required = changed_pairs(old_status, new_status, old_eligible, new_eligible)

    selector_timing, candidates = median_timing(
        lambda: select_affected_rule_instances(before, after), repetitions
    )
    selected_pairs = {(item.rule_id, item.focus_node) for item in candidates}
    missed = required - selected_pairs
    extra = selected_pairs - required

    all_rule_pairs = set(new_status)
    reduction = 100.0 * (1.0 - len(selected_pairs) / max(1, len(all_rule_pairs)))

    full_sparql_timing, full_sparql_result = median_timing(
        lambda: full_sparql(after, queries), repetitions
    )
    selective_sparql_timing, selective_sparql_result = median_timing(
        lambda: selective_sparql(after, queries, candidates), repetitions
    )
    def selective_sparql_pipeline():
        selected = select_affected_rule_instances(before, after)
        return selected, selective_sparql(after, queries, selected)
    selective_sparql_total_timing, selective_sparql_total_result = median_timing(
        selective_sparql_pipeline, repetitions
    )
    sparql_expected = full_sparql_result.intersection(selected_pairs)
    sparql_parity = selective_sparql_result == sparql_expected
    selective_total_candidates, selective_total_violations = selective_sparql_total_result
    selective_total_pairs = {(x.rule_id, x.focus_node) for x in selective_total_candidates}
    selective_total_expected = full_sparql_result.intersection(selective_total_pairs)
    selective_total_parity = selective_total_violations == selective_total_expected

    record = {
        "requested_flights": n_flights,
        "active_rule_count": len(active_rule_ids),
        "active_rule_ids": list(active_rule_ids),
        "graph": {
            "rdf_triples": meta["triples"],
            "rdf_ntriples_serialized_bytes": serialized_ntriples_bytes,
            "graph_build_seconds_excluded_from_validation_timing": graph_build_seconds,
            "flights": meta["flights"],
            "stairs": meta["stairs"],
            "railings": meta["railings"],
            "storeys": meta["storeys"],
        },
        "change": {
            "changed_properties": [
                "hasRiserHeight", "hasTreadLength", "hasNumberOfRisers", "hasClimbHeight"
            ],
            "focal_flight": str(meta["focal_flight"]),
            "focal_parent": str(meta["focal_parent"]),
        },
        "dependency_selection": {
            "all_target_rule_pairs": len(all_rule_pairs),
            "required_changed_pairs": len(required),
            "selected_candidates": len(selected_pairs),
            "missed_required_pairs": len(missed),
            "extra_candidates": len(extra),
            "candidate_precision": (
                len(selected_pairs - extra) / len(selected_pairs) if selected_pairs else 1.0
            ),
            "candidate_set_reduction_percent": reduction,
            "selector_timing": selector_timing,
            "missed_pairs": [
                {"rule_id": rid, "focus_node": str(node)}
                for rid, node in sorted(missed, key=lambda x: (x[0], str(x[1])))
            ],
        },
        "sparql": {
            "full": full_sparql_timing,
            "selective": selective_sparql_timing,
            "speedup_full_over_selective_query_only": (
                full_sparql_timing["median_seconds"] /
                selective_sparql_timing["median_seconds"]
                if selective_sparql_timing["median_seconds"] else None
            ),
            "selective_pipeline_including_selector": selective_sparql_total_timing,
            "speedup_full_over_selective_pipeline": (
                full_sparql_timing["median_seconds"] /
                selective_sparql_total_timing["median_seconds"]
                if selective_sparql_total_timing["median_seconds"] else None
            ),
            "selective_matches_full_on_selected_pairs": sparql_parity,
            "selective_pipeline_matches_full_on_selected_pairs": selective_total_parity,
            "full_violation_pairs": len(full_sparql_result),
            "selective_violation_pairs": len(selective_sparql_result),
        },
    }

    if engine in ("shacl", "both"):
        def full_shacl_pipeline():
            return run_shacl(after, build_shapes(queries))
        def selective_shacl_pipeline():
            selected = select_affected_rule_instances(before, after)
            shapes = build_shapes(queries, group_candidates(selected))
            return selected, run_shacl(after, shapes)

        # Warm-up runs are excluded from timing; shape construction is included
        # in the repeated pipeline timing for both arms.
        full_shacl_result, _, _ = full_shacl_pipeline()
        selective_shacl_candidates, selective_shacl_result = selective_shacl_pipeline()

        full_shacl_timing, full_shacl_last = median_timing(
            full_shacl_pipeline, repetitions
        )
        selective_shacl_timing, selective_shacl_last = median_timing(
            selective_shacl_pipeline, repetitions
        )
        full_shacl_pairs = full_shacl_last[0]
        selective_shacl_candidates, selective_shacl_last_value = selective_shacl_last
        selective_shacl_pairs = selective_shacl_last_value[0]
        shacl_selected_pairs = {(x.rule_id, x.focus_node) for x in selective_shacl_candidates}
        shacl_expected = full_shacl_pairs.intersection(shacl_selected_pairs)

        record["shacl"] = {
            "full": full_shacl_timing,
            "selective_including_selector_and_shape_construction": selective_shacl_timing,
            "speedup_full_over_selective": (
                full_shacl_timing["median_seconds"] /
                selective_shacl_timing["median_seconds"]
                if selective_shacl_timing["median_seconds"] else None
            ),
            "full_conforms": full_shacl_last[1],
            "selective_conforms": selective_shacl_last_value[1],
            "selective_matches_full_on_selected_pairs": selective_shacl_pairs == shacl_expected,
            "full_matches_direct_sparql": full_shacl_pairs == full_sparql_result,
            "full_violation_pairs": len(full_shacl_pairs),
            "selective_violation_pairs": len(selective_shacl_pairs),
        }

    record["checks"] = {
        "selector_missed_no_required_pair": len(missed) == 0,
        "full_and_selective_sparql_agree_on_selected_pairs": sparql_parity,
        "full_and_selective_sparql_pipeline_agree_on_selected_pairs": selective_total_parity,
    }
    if "shacl" in record:
        record["checks"].update({
            "full_shacl_matches_direct_sparql": record["shacl"]["full_matches_direct_sparql"],
            "selective_shacl_matches_full_on_selected_pairs":
                record["shacl"]["selective_matches_full_on_selected_pairs"],
        })

    del before, after
    gc.collect()
    return record


def write_csv(path, records):
    columns = [
        "requested_flights", "active_rule_count", "active_rule_ids", "rdf_triples", "rdf_ntriples_serialized_bytes", "graph_build_seconds_excluded_from_validation_timing", "flights", "stairs", "railings", "storeys",
        "all_target_rule_pairs", "required_changed_pairs", "selected_candidates",
        "missed_required_pairs", "extra_candidates", "candidate_set_reduction_percent",
        "selector_median_seconds", "full_sparql_median_seconds",
        "selective_sparql_median_seconds", "selective_pipeline_median_seconds", "sparql_speedup",
        "full_shacl_median_seconds", "selective_shacl_median_seconds", "shacl_speedup",
        "selector_missed_no_required_pair", "sparql_parity", "shacl_parity",
    ]
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=columns)
        writer.writeheader()
        for item in records:
            row = {
                "requested_flights": item["requested_flights"],
                "active_rule_count": item["active_rule_count"],
                "active_rule_ids": ";".join(map(str, item["active_rule_ids"])),
                "rdf_triples": item["graph"]["rdf_triples"],
                "rdf_ntriples_serialized_bytes": item["graph"]["rdf_ntriples_serialized_bytes"],
                "graph_build_seconds_excluded_from_validation_timing": item["graph"]["graph_build_seconds_excluded_from_validation_timing"],
                "flights": item["graph"]["flights"],
                "stairs": item["graph"]["stairs"],
                "railings": item["graph"]["railings"],
                "storeys": item["graph"]["storeys"],
                "all_target_rule_pairs": item["dependency_selection"]["all_target_rule_pairs"],
                "required_changed_pairs": item["dependency_selection"]["required_changed_pairs"],
                "selected_candidates": item["dependency_selection"]["selected_candidates"],
                "missed_required_pairs": item["dependency_selection"]["missed_required_pairs"],
                "extra_candidates": item["dependency_selection"]["extra_candidates"],
                "candidate_set_reduction_percent": item["dependency_selection"]["candidate_set_reduction_percent"],
                "selector_median_seconds": item["dependency_selection"]["selector_timing"]["median_seconds"],
                "full_sparql_median_seconds": item["sparql"]["full"]["median_seconds"],
                "selective_sparql_median_seconds": item["sparql"]["selective"]["median_seconds"],
                "selective_pipeline_median_seconds": item["sparql"]["selective_pipeline_including_selector"]["median_seconds"],
                "sparql_speedup": item["sparql"]["speedup_full_over_selective_pipeline"],
                "full_shacl_median_seconds": item.get("shacl", {}).get("full", {}).get("median_seconds"),
                "selective_shacl_median_seconds": item.get("shacl", {}).get("selective_including_selector_and_shape_construction", {}).get("median_seconds"),
                "shacl_speedup": item.get("shacl", {}).get("speedup_full_over_selective"),
                "selector_missed_no_required_pair": item["checks"]["selector_missed_no_required_pair"],
                "sparql_parity": item["checks"]["full_and_selective_sparql_agree_on_selected_pairs"],
                "shacl_parity": item.get("checks", {}).get("selective_shacl_matches_full_on_selected_pairs"),
            }
            writer.writerow(row)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--flights", nargs="+", type=int, default=[49, 100, 250, 500],
                        help="Number of synthetic stair-flight targets at each graph size.")
    parser.add_argument("--repetitions", type=int, default=3)
    parser.add_argument("--rule-counts", nargs="+", type=int, choices=(4, 8, 14), default=[14],
                        help="Nested subsets of the existing 14 rules: 4, 8, or 14.")
    parser.add_argument("--engine", choices=("sparql", "shacl", "both"), default="both")
    parser.add_argument("--out", default="data/results/scalability_study.json")
    parser.add_argument("--csv", default="data/results/scalability_study.csv")
    args = parser.parse_args()

    all_queries = load_queries()
    if len(all_queries) != 14:
        raise RuntimeError(f"Expected 14 active core rules, found {len(all_queries)}.")

    effective_engine = args.engine
    if args.engine in ("shacl", "both"):
        try:
            import pyshacl
            pyshacl_version = getattr(pyshacl, "__version__", "unknown")
        except ImportError:
            pyshacl_version = None
            if args.engine == "shacl":
                raise SystemExit("pySHACL is unavailable. Install requirements.txt or use --engine sparql.")
            effective_engine = "sparql"
            print("WARNING: pySHACL unavailable; running SPARQL-only portions.", flush=True)
    else:
        pyshacl_version = None

    output = {
        "study": "Controlled semantic-graph and rule-set-size scalability benchmark",
        "status": "SYNTHETIC_GRAPH_BENCHMARK_NOT_IFC_PROJECT_VALIDATION",
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "environment": {
            "python": sys.version,
            "platform": platform.platform(),
            "processor": cpu_model_name(),
            "machine": platform.machine(),
            "visible_cpu_count": __import__("os").cpu_count(),
            "total_memory_gb": total_memory_gb(),
            "rdflib": __import__("rdflib").__version__,
            "pyshacl": pyshacl_version,
            "requested_engine": args.engine,
            "effective_engine": effective_engine,
            "repetitions": args.repetitions,
            "available_active_rules": len(all_queries),
            "rule_count_sensitivity_levels": args.rule_counts,
        },
        "design": {
            "scale_axis": "number of stair-flight targets and associated stair/railing/storey entities",
            "available_rule_dictionary": 14,
            "rule_count_sensitivity_levels": args.rule_counts,
            "edit": "one focal flight receives simultaneous riser-height, tread-length, riser-count, and derived climb-height edits",
            "full_path": "all selected SPARQL rules over all targets; matching class-targeted SHACL shapes when available",
            "selective_path": "ontology-declared affected rule-instance candidates; targetNode-scoped SHACL shapes when available",
            "timing_boundary": "validation-stage graph preparation, shape construction, evaluation, and result parsing; excludes IFC parsing and RDF graph construction",
            "caveat": "synthetic RDF graphs are not IFC files, independent projects, or regulatory ground truth",
            "candidate_reduction_denominator": "all target-rule pairs enumerated in the exhaustive status map, including not-applicable and insufficient-information contexts",
            "rule_count_scaling": "nested subsets of the existing 14 active rules: 4, 8, or 14; no additional unvalidated rules are introduced",
            "timing_scope_detail": "full SPARQL timing runs the selected 4-, 8-, or 14-rule subset; selective pipeline timing includes ontology selector graph-delta work plus VALUES-restricted queries; both operate on prebuilt RDF graphs",
        },
        "results": [],
    }

    for n in args.flights:
        for rule_count in args.rule_counts:
            active_rule_ids = RULE_SET_MAP[rule_count]
            print(f"Running scale point: {n} flights; {rule_count} active rules", flush=True)
            item = run_size(n, all_queries, args.repetitions, effective_engine, active_rule_ids)
            output["results"].append(item)
            print(
                "  triples=%s candidates=%s/%s missed=%s SPARQL full/selective-pipeline=%.4f/%.4f s"
                % (
                    item["graph"]["rdf_triples"],
                    item["dependency_selection"]["selected_candidates"],
                    item["dependency_selection"]["all_target_rule_pairs"],
                    item["dependency_selection"]["missed_required_pairs"],
                    item["sparql"]["full"]["median_seconds"],
                    item["sparql"]["selective_pipeline_including_selector"]["median_seconds"],
                ),
                flush=True,
            )
            if "shacl" in item:
                print(
                    "  SHACL full/selective=%.4f/%.4f s parity=%s"
                    % (
                        item["shacl"]["full"]["median_seconds"],
                        item["shacl"]["selective_including_selector_and_shape_construction"]["median_seconds"],
                        item["shacl"]["selective_matches_full_on_selected_pairs"],
                    ),
                    flush=True,
                )

    out_path = (ROOT / args.out).resolve()
    csv_path = (ROOT / args.csv).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(output, indent=2, ensure_ascii=False), encoding="utf-8")
    write_csv(csv_path, output["results"])
    print("Saved:", out_path)
    print("Saved:", csv_path)


if __name__ == "__main__":
    main()
