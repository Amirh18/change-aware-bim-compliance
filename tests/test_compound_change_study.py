"""Regression tests for compound, multi-component graph changes."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))

from run_compound_change_study import (
    EX, load_queries, load_statuses, make_scenario, run_case,
)  # noqa: E402


def test_compound_scenarios_have_no_missed_rule_instance_changes():
    scenarios = (
        "move_plus_dimensions",
        "add_flight_to_single_parent",
        "remove_flight_from_multi_parent",
        "multi_railing_reclassification",
        "coordinated_multi_component",
    )
    for scenario in scenarios:
        result = run_case(scenario, unrelated_count=20)
        assert result["missed_required_changes"] == 0, result["missed_pairs"]
        assert result["required_rule_instance_changes"] > 0


def test_move_plus_dimensions_propagates_to_unchanged_siblings():
    result = run_case("move_plus_dimensions", unrelated_count=20)
    assert result["missed_required_changes"] == 0
    # The moved flight changes parent membership; the old and new siblings
    # change rule context even though their own geometry is unchanged.
    before, after = make_scenario("move_plus_dimensions", unrelated_count=20)
    queries = load_queries()
    old, _ = load_statuses(before, queries)
    new, _ = load_statuses(after, queries)
    assert old[(10, EX.Flight_OldSibling)] == "PASS"
    assert new[(10, EX.Flight_OldSibling)] == "NOT_APPLICABLE"
    assert old[(9, EX.Flight_OldSibling)] == "NOT_APPLICABLE"
    assert new[(9, EX.Flight_OldSibling)] == "PASS"
    assert old[(9, EX.Flight_NewSibling)] == "PASS"
    assert new[(9, EX.Flight_NewSibling)] == "NOT_APPLICABLE"
    assert old[(10, EX.Flight_NewSibling)] == "NOT_APPLICABLE"
    assert new[(10, EX.Flight_NewSibling)] == "PASS"


def test_compound_scenario_includes_multiple_rule_families():
    result = run_case("coordinated_multi_component", unrelated_count=20)
    assert {1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14}.intersection(
        set(result["changed_rule_ids"])
    )
    assert len(result["changed_rule_ids"]) >= 8


def test_compound_patterns_cover_all_active_rule_ids():
    scenarios = (
        "move_plus_dimensions",
        "add_flight_to_single_parent",
        "remove_flight_from_multi_parent",
        "multi_railing_reclassification",
        "coordinated_multi_component",
    )
    changed = set()
    for scenario in scenarios:
        result = run_case(scenario, unrelated_count=20)
        changed.update(result["changed_rule_ids"])
    assert changed == set(range(1, 15)), sorted(changed)
