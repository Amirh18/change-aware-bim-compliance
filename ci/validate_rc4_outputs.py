from __future__ import annotations
import argparse
import json
from pathlib import Path
from importlib.metadata import version as package_version


def read_json(path: str):
    p = Path(path)
    if not p.is_file():
        raise SystemExit(f"Required result file not found: {p}")
    return json.loads(p.read_text(encoding="utf-8"))


def require(condition: bool, message: str):
    if not condition:
        raise SystemExit("VALIDATION FAILED: " + message)


def validate_scalability(path: str, expected_runs: int, label: str):
    report = read_json(path)
    env = report.get("environment", {})
    require(env.get("requested_engine") == "both", f"{label}: requested engine was not 'both'")
    require(env.get("effective_engine") == "both", f"{label}: pySHACL was unavailable; run silently fell back")
    require(bool(env.get("pyshacl")), f"{label}: pySHACL version missing")
    results = report.get("results", [])
    require(len(results) == expected_runs, f"{label}: expected {expected_runs} runs, got {len(results)}")
    for i, item in enumerate(results, 1):
        where = f"{label} run {i} ({item.get('requested_flights')} flights / {item.get('active_rule_count')} rules)"
        require(item.get("dependency_selection", {}).get("missed_required_pairs") == 0,
                where + ": selector missed a required pair")
        checks = item.get("checks", {})
        require(checks.get("selector_missed_no_required_pair") is True, where + ": selector check failed")
        require(checks.get("full_and_selective_sparql_agree_on_selected_pairs") is True,
                where + ": SPARQL selective parity failed")
        require(checks.get("full_and_selective_sparql_pipeline_agree_on_selected_pairs") is True,
                where + ": selector-inclusive SPARQL parity failed")
        shacl = item.get("shacl")
        require(isinstance(shacl, dict), where + ": SHACL results missing")
        require(shacl.get("full_matches_direct_sparql") is True,
                where + ": full SHACL does not match direct SPARQL")
        require(shacl.get("selective_matches_full_on_selected_pairs") is True,
                where + ": targetNode-scoped SHACL does not match full SHACL on selected pairs")
        require(checks.get("full_shacl_matches_direct_sparql") is True,
                where + ": recorded full SHACL/SPARQL check failed")
        require(checks.get("selective_shacl_matches_full_on_selected_pairs") is True,
                where + ": recorded selective/full SHACL check failed")
    print(f"PASS {label}: {expected_runs} runs; pySHACL={env['pyshacl']}; full/selective parity verified")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scale", required=True)
    ap.add_argument("--rule-sensitivity", required=True)
    ap.add_argument("--mutation-72", required=True)
    ap.add_argument("--baseline", required=True)
    args = ap.parse_args()

    require(package_version("pyshacl") == "0.40.2", "expected pyshacl==0.40.2")
    require(package_version("rdflib") == "7.6.0", "expected rdflib==7.6.0")
    require(package_version("ifcopenshell") == "0.9.0.post1", "expected ifcopenshell==0.9.0.post1")

    validate_scalability(args.scale, 6, "graph-size pySHACL benchmark")
    validate_scalability(args.rule_sensitivity, 9, "rule-set pySHACL benchmark")

    mutation = read_json(args.mutation_72)
    summary = mutation.get("summary", {})
    require(summary.get("n_requested") == 72, "72-case mutation run did not request 72 cases")
    require(summary.get("n_completed") == 72, "72-case mutation run did not complete all 72 cases")
    require(summary.get("n_errors") == 0, "72-case mutation run contains execution errors")
    require(summary.get("n_with_shacl_discrepancy") == 0, "72-case run contains SHACL/SPARQL disagreements")
    require(summary.get("n_protocol_expectation_mismatches") == 0, "72-case protocol expectation mismatch")
    require(summary.get("total_class_scoped_missed_outward") == 0, "72-case scoped checker missed outward changes")
    require(all(x.get("status") == "COMPLETED_DIAGNOSTIC" for x in mutation.get("cases", [])),
            "one or more 72-case records are not completed")
    require(all(x.get("shacl_disagreement_rule_ids") == [] for x in mutation.get("cases", [])),
            "one or more 72-case records have SHACL discrepancies")
    print("PASS full IFC/SHACL 72-case mutation regression: 72/72 completed; zero SHACL disagreements")

    baseline = read_json(args.baseline)
    models = baseline.get("models", [])
    require(len(models) == 2, f"baseline: expected two IFC fixtures, got {len(models)}")
    for model in models:
        name = model.get("file_name", "unknown")
        require("error" not in model, f"baseline: {name} failed: {model.get('error')}")
        require(model.get("method_disagreements") == [], f"baseline: checker disagreement for {name}")
        for method in ("procedural", "sparql", "shacl"):
            require(method in model, f"baseline: {method} results missing for {name}")
        require(model["sparql"].get("totals") == model["shacl"].get("totals"),
                f"baseline: SPARQL/SHACL totals differ for {name}")
    print("PASS full IFC baseline regression: both supplied IFC fixtures processed; SPARQL/SHACL totals agree")
    print("ALL RC4 VALIDATION GATES PASSED")


if __name__ == "__main__":
    main()
