from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from run_scalability_study import (  # noqa: E402
    build_scaled_graph, load_queries, make_proposal, exhaustive_statuses,
    changed_pairs, group_candidates, select_affected_rule_instances,
    full_sparql, selective_sparql, build_shapes, filter_rule_metadata, EX, RULE_SET_MAP
)
from dependency_engine import load_rule_specs


def test_scaled_graph_has_exact_flight_count_and_both_contexts():
    graph, meta = build_scaled_graph(49)
    assert meta["flights"] == 49
    assert meta["stairs"] > 0
    assert meta["railings"] == round(49 * 59 / 49)
    assert meta["storeys"] > 0
    queries = load_queries()
    assert len(queries) == 14
    single = 0
    multi = 0
    from rdflib.namespace import RDF
    for stair in graph.subjects(RDF.type, EX.Stair):
        n = len(set(graph.subjects(EX.isPartOf, stair)))
        if n == 1:
            single += 1
        elif n > 1:
            multi += 1
    assert single > 0 and multi > 0


def test_compound_property_edit_is_selected_and_sparql_parity_holds():
    queries = load_queries()
    before, meta = build_scaled_graph(49)
    after = make_proposal(before, meta["focal_flight"])
    old_status, old_eligible, _ = exhaustive_statuses(before, queries)
    new_status, new_eligible, _ = exhaustive_statuses(after, queries)
    required = changed_pairs(old_status, new_status, old_eligible, new_eligible)
    candidates = select_affected_rule_instances(before, after)
    selected = {(x.rule_id, x.focus_node) for x in candidates}
    assert required
    assert required.issubset(selected)
    full = full_sparql(after, queries)
    selective = selective_sparql(after, queries, candidates)
    assert selective == full.intersection(selected)


def test_shape_builders_create_full_and_targeted_shape_graphs():
    queries = load_queries()
    full = build_shapes(queries)
    assert len(full) > 0
    before, meta = build_scaled_graph(49)
    after = make_proposal(before, meta["focal_flight"])
    candidates = select_affected_rule_instances(before, after)
    selected = build_shapes(queries, group_candidates(candidates))
    assert len(selected) > 0


def test_scaled_graph_sizes_preserve_exact_counts_and_both_contexts():
    from rdflib.namespace import RDF
    for n in (49, 100, 250, 500, 1000, 2000):
        graph, meta = build_scaled_graph(n)
        assert meta["flights"] == n
        assert meta["stairs"] == max(2, round(n * 17 / 49))
        assert meta["railings"] == round(n * 59 / 49)
        assert meta["storeys"] == max(1, round(n * 26 / 49))
        single = sum(1 for stair in graph.subjects(RDF.type, EX.Stair)
                     if len(set(graph.subjects(EX.isPartOf, stair))) == 1)
        multi = sum(1 for stair in graph.subjects(RDF.type, EX.Stair)
                    if len(set(graph.subjects(EX.isPartOf, stair))) > 1)
        assert single >= 1 and multi >= 1


def test_scaled_graph_exact_large_reference_counts():
    graph, meta = build_scaled_graph(49)
    assert meta["flights"] == 49
    assert meta["stairs"] == 17
    assert meta["railings"] == 59
    assert meta["storeys"] == 26
    assert meta["triples"] == len(graph)


def test_scaled_graph_preserves_requested_flight_count_at_large_scales():
    for n in (100, 500, 1000, 2000):
        graph, meta = build_scaled_graph(n)
        assert meta["flights"] == n
        assert meta["stairs"] > 1
        assert meta["triples"] == len(graph)


def test_nested_rule_count_profiles_use_only_existing_rule_metadata():
    graph, _ = build_scaled_graph(49)
    assert RULE_SET_MAP[4] == (1, 2, 11, 13)
    assert RULE_SET_MAP[8] == (1, 2, 3, 4, 11, 12, 13, 14)
    assert RULE_SET_MAP[14] == tuple(range(1, 15))
    for ids in RULE_SET_MAP.values():
        profile = filter_rule_metadata(graph, ids)
        assert set(load_rule_specs(profile)) == set(ids)
