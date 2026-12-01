from pathlib import Path
import sys

SRC = Path(__file__).resolve().parent.parent / "src"
sys.path.insert(0, str(SRC))

from regulatory_applicability import (
    APPLICABLE, INSUFFICIENT, NOT_APPLICABLE,
    INSO_PROFILE, ISO_PROFILE, OSHA_PROFILE,
    assess_rule_applicability, evaluate_rule_with_context,
)


def ctx(**updates):
    value = {"regulatory_profile": INSO_PROFILE}
    value.update(updates)
    return value


def test_rules_5_to_8_require_spiral_context():
    assert assess_rule_applicability(5, ctx())["applicability"] == INSUFFICIENT
    assert assess_rule_applicability(5, ctx(stair_configuration="STRAIGHT"))["applicability"] == NOT_APPLICABLE
    assert assess_rule_applicability(5, ctx(stair_configuration="SPIRAL"))["applicability"] == APPLICABLE


def test_rules_6_to_8_require_single_flight_spiral_stair():
    assert assess_rule_applicability(6, ctx(stair_configuration="SPIRAL"))["applicability"] == INSUFFICIENT
    assert assess_rule_applicability(6, ctx(stair_configuration="SPIRAL", flight_count=2))["applicability"] == NOT_APPLICABLE
    assert assess_rule_applicability(6, ctx(stair_configuration="SPIRAL", flight_count=1))["applicability"] == APPLICABLE


def test_rule5_is_advisory_not_pass_fail():
    c = ctx(stair_configuration="SPIRAL", stair_use_category="SEMI_PUBLIC")
    result = evaluate_rule_with_context(5, {"rise_mm": 175, "going_mm": 250}, c)
    assert result["status"] == "ADVISORY_REVIEW_REQUIRED"
    assert result["within_480_800"] is True
    assert result["status"] not in {"PASS", "FAIL"}


def test_rule6_minimum_three_risers():
    c = ctx(stair_configuration="SPIRAL", flight_count=1)
    assert evaluate_rule_with_context(6, {"number_of_risers": 2}, c)["status"] == "FAIL"
    assert evaluate_rule_with_context(6, {"number_of_risers": 3}, c)["status"] == "PASS"


def test_rules7_and_8_are_conditional_and_mutually_exclusive():
    c = ctx(stair_configuration="SPIRAL", flight_count=1, intermediate_landing_feasibility="FEASIBLE")
    assert evaluate_rule_with_context(7, {"number_of_risers": 17}, c)["status"] == "FAIL"
    assert evaluate_rule_with_context(8, {"number_of_risers": 17}, c)["status"] == NOT_APPLICABLE

    c["intermediate_landing_feasibility"] = "IMPRACTICABLE"
    assert evaluate_rule_with_context(7, {"number_of_risers": 17}, c)["status"] == NOT_APPLICABLE
    assert evaluate_rule_with_context(8, {"number_of_risers": 17}, c)["status"] == "PASS"
    assert evaluate_rule_with_context(8, {"number_of_risers": 22}, c)["status"] == "PASS"
    assert evaluate_rule_with_context(8, {"number_of_risers": 23}, c)["status"] == "FAIL"

    c["intermediate_landing_feasibility"] = "UNKNOWN"
    assert evaluate_rule_with_context(7, {"number_of_risers": 17}, c)["status"] == INSUFFICIENT
    assert evaluate_rule_with_context(8, {"number_of_risers": 17}, c)["status"] == INSUFFICIENT


def test_rule3_is_classifier_not_compliance_result():
    result = evaluate_rule_with_context(3, {"rise_mm": 175, "going_mm": 280}, ctx())
    assert result["status"] == "CLASSIFIED_AS_STAIR"
    assert result["status"] not in {"PASS", "FAIL"}


def test_rule9_requires_single_straight_flight_context():
    c = ctx(flight_count=1, flight_configuration="STRAIGHT")
    assert evaluate_rule_with_context(9, {"climb_height_mm": 4000}, c)["status"] == "PASS"
    c["flight_count"] = 2
    assert assess_rule_applicability(9, c)["applicability"] == NOT_APPLICABLE


def test_rule10_requires_landing_and_minimum_dimension():
    c = ctx(flight_count=2, landing_present=True)
    m = {"climb_height_mm": 2900, "landing_length_mm": 800, "stair_width_mm": 900}
    assert evaluate_rule_with_context(10, m, c)["status"] == "FAIL"
    m["landing_length_mm"] = 900
    assert evaluate_rule_with_context(10, m, c)["status"] == "PASS"
    c["landing_present"] = False
    assert evaluate_rule_with_context(10, m, c)["status"] == "FAIL"


def test_rule11_requires_fall_trigger_and_guardrail_presence():
    c = ctx(guardrail_present=False)
    assert evaluate_rule_with_context(11, {"potential_fall_height_mm": 501}, c)["status"] == "FAIL"
    assert evaluate_rule_with_context(11, {"potential_fall_height_mm": 500}, c)["status"] == NOT_APPLICABLE
    c["guardrail_present"] = True
    assert evaluate_rule_with_context(11, {"potential_fall_height_mm": 501, "guardrail_height_mm": 1099}, c)["status"] == "FAIL"
    assert evaluate_rule_with_context(11, {"potential_fall_height_mm": 501, "guardrail_height_mm": 1100}, c)["status"] == "PASS"


def test_rule14_uses_exact_inch_boundaries_and_c7_alternative():
    c = {"regulatory_profile": OSHA_PROFILE, "top_rail_also_handrail": False}
    assert evaluate_rule_with_context(14, {"handrail_height_in": 30}, c)["status"] == "PASS"
    assert evaluate_rule_with_context(14, {"handrail_height_in": 37}, c)["status"] == "PASS"
    assert evaluate_rule_with_context(14, {"handrail_height_in": 29.99}, c)["status"] == "FAIL"
    c["top_rail_also_handrail"] = True
    assert evaluate_rule_with_context(14, {"handrail_height_in": 35.99}, c)["status"] == "FAIL"
    assert evaluate_rule_with_context(14, {"handrail_height_in": 36}, c)["status"] == "PASS"


def test_profile_separation():
    assert assess_rule_applicability(14, ctx())["applicability"] == NOT_APPLICABLE
    assert assess_rule_applicability(5, {"regulatory_profile": ISO_PROFILE, "stair_configuration": "SPIRAL"})["applicability"] == NOT_APPLICABLE
