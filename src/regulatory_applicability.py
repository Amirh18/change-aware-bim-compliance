"""Source-aware regulatory applicability and interpretation gate.

This module is deliberately separate from the legacy formula-level SPARQL/SHACL
benchmarks. It prevents numerical agreement between implementations from being
reported as legal applicability or regulatory compliance when required project
context is absent.

The module encodes only the source interpretation documented in
``docs/MAJOR_COMMENT_2_REGULATORY_SOURCE_AUDIT.md``. It is a conservative
pre-evaluation layer, not a substitute for professional code interpretation.
"""
from __future__ import annotations

import math
from typing import Any, Dict

INSUFFICIENT = "INSUFFICIENT_INFORMATION"
NOT_APPLICABLE = "NOT_APPLICABLE"
APPLICABLE = "APPLICABLE"

INSO_PROFILE = "INSO_2021_PETROLEUM"
ISO_PROFILE = "ISO_14122_MACHINERY"
OSHA_PROFILE = "OSHA_1926_CONSTRUCTION"

RULE_METADATA: Dict[int, Dict[str, str]] = {
    1: {"nature": "mandatory_numeric", "source": "INSO 2021 §6-1; ISO 14122-3 §5.1"},
    2: {"nature": "mandatory_numeric", "source": "INSO 2021 §6-2; ISO 14122-3 §5.2"},
    3: {"nature": "definition_classifier", "source": "INSO 2021 §3-14; ISO 14122-1 §3.3/Fig. 3"},
    4: {"nature": "mandatory_numeric", "source": "INSO 2021 §6-3; ISO 14122-3 §5.3"},
    5: {"nature": "advisory_design_guidance", "source": "INSO 2021 §7-1-3; Table 3; Fig. 15"},
    6: {"nature": "mandatory_conditional", "source": "INSO 2021 §7-1-2"},
    7: {"nature": "mandatory_conditional_default", "source": "INSO 2021 §7-1-2"},
    8: {"nature": "mandatory_conditional_exception", "source": "INSO 2021 §7-1-2"},
    9: {"nature": "mandatory_numeric", "source": "INSO 2021 §6-9; ISO 14122-3 §5.9"},
    10: {"nature": "mandatory_numeric_plus_landing", "source": "INSO 2021 §6-9; ISO 14122-3 §5.9"},
    11: {"nature": "mandatory_numeric_plus_presence_trigger", "source": "INSO 2021 §§8-1-1, 8-1-3; ISO 14122-3 §7.1.3"},
    12: {"nature": "mandatory_numeric", "source": "INSO 2021 §8-2-4; ISO 14122-3 §7.2.1.4"},
    13: {"nature": "mandatory_numeric", "source": "INSO 2021 §8-2-4; ISO 14122-3 §7.2.1.4"},
    14: {"nature": "mandatory_profile_specific", "source": "29 CFR 1926.1052(c)(6); alternatively (c)(7)"},
}


def _normalise(value: Any) -> str | None:
    if value is None:
        return None
    return str(value).strip().upper().replace("-", "_").replace(" ", "_")


def assess_rule_applicability(rule_id: int, context: Dict[str, Any]) -> Dict[str, str]:
    """Return APPLICABLE, NOT_APPLICABLE, or INSUFFICIENT_INFORMATION.

    Required profile names are explicit. Rules 5-8 additionally require the
    spiral-stair context; Rules 6-8 are limited to a single-flight spiral stair.
    """
    if rule_id not in RULE_METADATA:
        raise ValueError(f"Unknown rule id: {rule_id}")

    profile = _normalise(context.get("regulatory_profile"))
    if profile is None:
        return {"applicability": INSUFFICIENT, "reason": "Project/jurisdiction profile has not been selected."}

    if rule_id == 14:
        if profile != OSHA_PROFILE:
            return {"applicability": NOT_APPLICABLE, "reason": "Rule 14 is specific to the OSHA construction profile."}
        return {"applicability": APPLICABLE, "reason": "OSHA construction profile selected."}

    accepted = {INSO_PROFILE, ISO_PROFILE}
    if profile not in accepted:
        return {"applicability": NOT_APPLICABLE, "reason": "The selected profile does not include this INSO/ISO rule."}

    if rule_id in (5, 6, 7, 8):
        if profile != INSO_PROFILE:
            return {"applicability": NOT_APPLICABLE, "reason": "Rules 5-8 are sourced from INSO 2021 Section 7."}
        configuration = _normalise(context.get("stair_configuration"))
        if configuration in (None, "UNKNOWN", "NOTDEFINED", "USERDEFINED"):
            return {"applicability": INSUFFICIENT, "reason": "Spiral-stair configuration is not established."}
        if configuration not in {"SPIRAL", "SPIRAL_STAIR"}:
            return {"applicability": NOT_APPLICABLE, "reason": "INSO 2021 Section 7 concerns spiral stairs."}
        if rule_id in (6, 7, 8):
            flight_count = context.get("flight_count")
            if flight_count is None:
                return {"applicability": INSUFFICIENT, "reason": "Parent-stair flight count is not established."}
            try:
                flight_count = int(flight_count)
            except (TypeError, ValueError):
                return {"applicability": INSUFFICIENT, "reason": "Parent-stair flight count is invalid."}
            if flight_count != 1:
                return {"applicability": NOT_APPLICABLE, "reason": "INSO 2021 §7-1-2 states the riser-count limits for a single-flight stair."}

    if rule_id == 9:
        flight_count = context.get("flight_count")
        flight_configuration = _normalise(context.get("flight_configuration"))
        if flight_count is None or flight_configuration is None:
            return {"applicability": INSUFFICIENT, "reason": "Single-flight and straight-flight context is required by INSO §6-9 / ISO §5.9."}
        if int(flight_count) != 1 or flight_configuration not in {"STRAIGHT", "STRAIGHT_RUN"}:
            return {"applicability": NOT_APPLICABLE, "reason": "Rule 9 is limited to a single separate straight flight."}

    if rule_id == 10:
        flight_count = context.get("flight_count")
        if flight_count is None:
            return {"applicability": INSUFFICIENT, "reason": "Parent-stair flight count is required to establish the multiple-flight context."}
        try:
            flight_count = int(flight_count)
        except (TypeError, ValueError):
            return {"applicability": INSUFFICIENT, "reason": "Parent-stair flight count is invalid."}
        if flight_count <= 1:
            return {"applicability": NOT_APPLICABLE, "reason": "Rule 10 applies to stairs with multiple flights."}

    return {"applicability": APPLICABLE, "reason": "Selected profile and available context support evaluation."}


def _number(measurements: Dict[str, Any], key: str) -> float | None:
    value = measurements.get(key)
    if value is None:
        return None
    try:
        value = float(value)
    except (TypeError, ValueError):
        return None
    return value if math.isfinite(value) else None


def evaluate_rule_with_context(
    rule_id: int,
    measurements: Dict[str, Any],
    context: Dict[str, Any],
) -> Dict[str, Any]:
    """Evaluate a selected rule without conflating missing context and failure.

    Rule 3 returns a classification result, not PASS/FAIL. Rule 5 returns an
    advisory screen, not PASS/FAIL. Rules 7 and 8 implement the conditional
    16/22-riser exception as mutually exclusive branches. Rule 10 includes the
    landing requirement in INSO 2021 §6-9. Rule 11 includes the >500 mm fall
    trigger in §8-1-1 as well as the height requirement in §8-1-3.
    """
    app = assess_rule_applicability(rule_id, context)
    base = {
        "rule_id": rule_id,
        "source": RULE_METADATA[rule_id]["source"],
        "nature": RULE_METADATA[rule_id]["nature"],
        "applicability": app["applicability"],
        "reason": app["reason"],
    }
    if app["applicability"] != APPLICABLE:
        base["status"] = app["applicability"]
        return base

    def result(status: str, reason: str, **extra: Any) -> Dict[str, Any]:
        return {**base, "status": status, "reason": reason, **extra}

    if rule_id == 1:
        h, g = _number(measurements, "rise_mm"), _number(measurements, "going_mm")
        if h is None or g is None:
            return result(INSUFFICIENT, "Rise and going are both required.")
        total = g + 2 * h
        return result("PASS" if 600 <= total <= 660 else "FAIL", "INSO §6-1 / ISO §5.1: 600 ≤ g + 2h ≤ 660 mm.", value_mm=total)

    if rule_id == 2:
        g = _number(measurements, "going_mm")
        if g is None:
            return result(INSUFFICIENT, "Going is required.")
        return result("PASS" if 210 <= g <= 310 else "FAIL", "INSO §6-2 / ISO §5.2: 210–310 mm.", value_mm=g)

    if rule_id == 3:
        h, g = _number(measurements, "rise_mm"), _number(measurements, "going_mm")
        if h is None or g is None or g <= 0:
            return result(INSUFFICIENT, "Positive going and rise are required to calculate pitch.")
        angle = math.degrees(math.atan(h / g))
        status = "CLASSIFIED_AS_STAIR" if 20 < angle <= 45 else "OUTSIDE_DEFINED_STAIR_PITCH"
        return result(status, "This is a definition/classifier, not an independent compliance PASS/FAIL rule.", pitch_degrees=angle)

    if rule_id == 4:
        overlap = _number(measurements, "nosing_overlap_mm")
        if overlap is None:
            return result(INSUFFICIENT, "Nosing overlap is required.")
        return result("PASS" if overlap >= 10 else "FAIL", "INSO §6-3 / ISO §5.3: overlap ≥10 mm.", value_mm=overlap)

    if rule_id == 5:
        h, g = _number(measurements, "rise_mm"), _number(measurements, "going_mm")
        category = _normalise(context.get("stair_use_category"))
        if h is None or g is None:
            return result(INSUFFICIENT, "Rise and going are required for the advisory screen.")
        screen_value = 2 * h + g
        if category not in {"PRIVATE", "SEMI_PUBLIC", "PUBLIC"}:
            return result("ADVISORY_CONTEXT_INCOMPLETE", "The 480–800 mm expression is only an advisory screen; INSO Table 3/Fig. 15 also distinguishes private, semi-public, and public stairs.", screen_value_mm=screen_value, within_480_800=(480 <= screen_value <= 800))
        return result("ADVISORY_REVIEW_REQUIRED", "Do not report PASS/FAIL. Review the category-specific rise/going limits in INSO Table 3 and Fig. 15; 480–800 mm is a recommendation aid, not a standalone mandatory limit.", screen_value_mm=screen_value, within_480_800=(480 <= screen_value <= 800), stair_use_category=category)

    if rule_id in (6, 7, 8):
        n = _number(measurements, "number_of_risers")
        if n is None or not n.is_integer():
            return result(INSUFFICIENT, "An integer riser count is required.")
        n = int(n)
        if rule_id == 6:
            return result("PASS" if n >= 3 else "FAIL", "INSO §7-1-2: at least three risers in a single-flight spiral stair.", number_of_risers=n)
        feasibility = _normalise(context.get("intermediate_landing_feasibility"))
        if n <= 16:
            if rule_id == 7:
                return result("PASS", "Default 16-riser limit is met; the exception is not invoked.", number_of_risers=n)
            return result(NOT_APPLICABLE, "The 22-riser exception is not invoked when n ≤16.", number_of_risers=n)
        if feasibility in (None, "UNKNOWN", "UNASSESSED"):
            return result(INSUFFICIENT, "For more than 16 risers, evidence is required on whether an intermediate landing can practicably be provided within the 16-riser interval.", number_of_risers=n)
        if feasibility in {"FEASIBLE", "POSSIBLE", "YES"}:
            if rule_id == 7:
                return result("FAIL", "More than 16 risers are not permitted under the default condition when an intermediate landing is feasible.", number_of_risers=n)
            return result(NOT_APPLICABLE, "The impracticability exception is not available because an intermediate landing is feasible.", number_of_risers=n)
        if feasibility in {"IMPRACTICABLE", "NOT_FEASIBLE", "NO"}:
            if rule_id == 7:
                return result(NOT_APPLICABLE, "The default 16-riser limit is displaced by the documented impracticability exception.", number_of_risers=n)
            return result("PASS" if n <= 22 else "FAIL", "The exception permits up to 22 risers only when an intermediate landing within the 16-riser interval is impracticable.", number_of_risers=n)
        return result(INSUFFICIENT, "Unrecognised intermediate-landing feasibility value.", number_of_risers=n)

    if rule_id == 9:
        climb = _number(measurements, "climb_height_mm")
        if climb is None:
            return result(INSUFFICIENT, "Measured total vertical climb height is required; h×n is only valid when uniform rises are established.")
        return result("PASS" if climb <= 4000 else "FAIL", "INSO §6-9 / ISO §5.9: single separate straight flight ≤4000 mm.", climb_height_mm=climb)

    if rule_id == 10:
        climb = _number(measurements, "climb_height_mm")
        if climb is None:
            return result(INSUFFICIENT, "Measured per-flight climb height is required.")
        if climb > 3000:
            return result("FAIL", "INSO §6-9: a flight in a multiple-flight stair must not exceed 3000 mm.", climb_height_mm=climb)
        landing_present = context.get("landing_present")
        if landing_present is None:
            return result(INSUFFICIENT, "Landing presence before the next flight must be established.", climb_height_mm=climb)
        if landing_present is False:
            return result("FAIL", "INSO §6-9 requires a landing before the next flight.", climb_height_mm=climb)
        landing_length = _number(measurements, "landing_length_mm")
        stair_width = _number(measurements, "stair_width_mm")
        if landing_length is None or stair_width is None:
            return result(INSUFFICIENT, "Landing length and stair width are required to check the minimum landing dimension.", climb_height_mm=climb)
        minimum_landing = max(stair_width, 800)
        return result("PASS" if landing_length >= minimum_landing else "FAIL", "INSO §6-9: landing length must be at least the stair width and at least 800 mm.", climb_height_mm=climb, landing_length_mm=landing_length, required_landing_length_mm=minimum_landing)

    if rule_id == 11:
        fall_height = _number(measurements, "potential_fall_height_mm")
        guardrail_present = context.get("guardrail_present")
        if fall_height is None or guardrail_present is None:
            return result(INSUFFICIENT, "Potential fall height and guardrail presence are required to apply the >500 mm installation trigger.")
        if fall_height > 500 and guardrail_present is False:
            return result("FAIL", "INSO §8-1-1 requires a guardrail where potential fall height exceeds 500 mm.", potential_fall_height_mm=fall_height)
        if guardrail_present is False:
            return result(NOT_APPLICABLE, "No guardrail is required by the >500 mm trigger for the supplied fall height.", potential_fall_height_mm=fall_height)
        height = _number(measurements, "guardrail_height_mm")
        if height is None:
            return result(INSUFFICIENT, "Guardrail height is required when a guardrail is present.")
        return result("PASS" if height >= 1100 else "FAIL", "INSO §8-1-3 / ISO §7.1.3: guardrail height ≥1100 mm.", guardrail_height_mm=height)

    if rule_id == 12:
        height = _number(measurements, "stair_handrail_height_mm")
        datum = _normalise(context.get("handrail_height_datum"))
        if height is None or datum != "STAIR_NOSING":
            return result(INSUFFICIENT, "Handrail height measured vertically above the relevant stair nosing is required.")
        return result("PASS" if 900 <= height <= 1000 else "FAIL", "INSO §8-2-4 / ISO §7.2.1.4: 900–1000 mm above stair nosings.", handrail_height_mm=height)

    if rule_id == 13:
        height = _number(measurements, "landing_handrail_height_mm")
        datum = _normalise(context.get("landing_handrail_height_datum"))
        if height is None or datum != "LANDING_WALKING_SURFACE":
            return result(INSUFFICIENT, "Landing handrail height measured above the landing walking surface is required.")
        return result("PASS" if height >= 1100 else "FAIL", "INSO §8-2-4 / ISO §7.2.1.4: at least 1100 mm above landing walking level.", landing_handrail_height_mm=height)

    if rule_id == 14:
        height_in = _number(measurements, "handrail_height_in")
        if height_in is None:
            height_mm = _number(measurements, "handrail_height_mm")
            if height_mm is not None:
                height_in = height_mm / 25.4
        top_rail = context.get("top_rail_also_handrail")
        if height_in is None or top_rail is None:
            return result(INSUFFICIENT, "Handrail height and whether the top stairrail edge also serves as the handrail are required.")
        if top_rail:
            return result("PASS" if 36 <= height_in <= 37 else "FAIL", "OSHA 29 CFR 1926.1052(c)(7): top stairrail edge serving as handrail must be 36–37 in.", handrail_height_in=height_in, converted_range_mm=[914.4, 939.8])
        return result("PASS" if 30 <= height_in <= 37 else "FAIL", "OSHA 29 CFR 1926.1052(c)(6): handrail must be 30–37 in.", handrail_height_in=height_in, converted_range_mm=[762.0, 939.8])

    raise ValueError(f"Rule {rule_id} is not implemented")
