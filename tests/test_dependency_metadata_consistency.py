"""Cross-check ontology dependency declarations against active SPARQL rules.

This test uses the rule-query dictionary in compliance_gui.py as the canonical
constraint source and checks that the ontology metadata consumed by the
incremental selector declares the same target classes and data properties.
It also checks that structural predicates appearing in SPARQL are declared as
rule relations. Rule 9 may declare an additional relation used by the external
applicability pre-check rather than the SPARQL expression itself.
"""
from __future__ import annotations

import ast
import re
import sys
from pathlib import Path

from rdflib import Graph, Namespace
from rdflib.namespace import RDF, RDFS, OWL

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))

from dependency_engine import load_rule_specs  # noqa: E402

EX = Namespace("http://example.com/stairOntology#")


def _load_query_definitions(function_name):
    source = (SRC / "compliance_gui.py").read_text(encoding="utf-8")
    module = ast.parse(source)
    function = next(
        node for node in module.body
        if isinstance(node, ast.FunctionDef)
        and node.name == function_name
    )
    assignment = next(
        node for node in function.body
        if isinstance(node, ast.Assign)
        and any(isinstance(target, ast.Name) and target.id == "rule_queries"
                for target in node.targets)
    )
    return ast.literal_eval(assignment.value)


def test_ontology_dependencies_match_active_sparql_rules():
    ontology = Graph().parse(str(SRC / "stair_ontology.ttl"), format="turtle")
    specs = load_rule_specs(ontology)
    sparql_queries = _load_query_definitions("evaluate_rules_via_sparql")
    shacl_queries = _load_query_definitions("evaluate_rules_via_shacl")

    assert set(specs) == set(range(1, 15))
    assert set(sparql_queries) == set(range(1, 15))
    assert set(shacl_queries) == set(range(1, 15))
    for rule_id in range(1, 15):
        assert shacl_queries[rule_id]["target"] == sparql_queries[rule_id]["target"], rule_id
        assert shacl_queries[rule_id]["query"] == sparql_queries[rule_id]["query"], rule_id

    object_properties = set(ontology.subjects(RDF.type, OWL.ObjectProperty))
    classes = set(ontology.subjects(RDF.type, OWL.Class)) | set(ontology.subjects(RDF.type, RDFS.Class))
    for rule_id, query_spec in sparql_queries.items():
        spec = specs[rule_id]
        assert spec.target_class == EX[query_spec["target"]], (
            rule_id, spec.target_class, query_spec["target"]
        )

        used_predicates = {
            EX[name]
            for name in re.findall(r"stair:([A-Za-z][A-Za-z0-9_]*)", query_spec["query"])
        }
        query_data_properties = used_predicates - object_properties - classes
        query_object_properties = used_predicates & object_properties

        assert query_data_properties == set(spec.properties), (
            rule_id,
            sorted(map(str, query_data_properties)),
            sorted(map(str, spec.properties)),
        )
        assert query_object_properties.issubset(set(spec.relations)), (
            rule_id,
            sorted(map(str, query_object_properties - set(spec.relations))),
        )

    # The single-/multi-flight context is applied by the semantic pre-check.
    assert specs[9].context_mode == "parent_flight_cardinality"
    assert specs[10].context_mode == "parent_flight_cardinality"
    assert EX.isPartOf in specs[9].relations
    assert {EX.isPartOf, EX.hasFlight}.issubset(specs[10].relations)
    print("PASS: ontology dependency metadata and SPARQL/SHACL query definitions match all 14 active rules")


if __name__ == "__main__":
    test_ontology_dependencies_match_active_sparql_rules()
