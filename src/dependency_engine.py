"""Ontology-driven selection of BIM compliance rule instances.

The selector computes a conservative affected set from the RDF delta between a
baseline graph and a proposed graph. Rule definitions and their data/structural
dependencies are read from stair_ontology.ttl; no Python parameter-to-rule lookup
is used by this module.

Supported dependency modes:
- direct: a changed data property affects the rule on the changed focus node;
- parent_flight_cardinality: a change to a flight/stair membership relation may
  change single-/multi-flight applicability for every flight in the old/new parent;
- storey_aggregation: a change to a derived flight property or containment path
  may affect the containing storey aggregate (prototype Rule 15).

This module selects candidate rule instances. It does not itself determine
regulatory applicability or execute SPARQL/SHACL constraints.
"""
from __future__ import annotations

from collections import defaultdict, deque
from dataclasses import dataclass
from rdflib import Graph, Namespace, URIRef
from rdflib.namespace import RDF, RDFS
from rdflib.term import Node

EX = Namespace("http://example.com/stairOntology#")
STAIR = EX


@dataclass(frozen=True)
class RuleSpec:
    rule_id: int
    resource: URIRef
    target_class: URIRef
    properties: frozenset[URIRef]
    relations: frozenset[URIRef]
    context_mode: str
    context_value: str | None
    excluded_classes: frozenset[URIRef]
    status: str


@dataclass(frozen=True)
class AffectedRuleInstance:
    rule_id: int
    focus_node: URIRef
    reasons: tuple[str, ...]


def _objects(graph: Graph, subject: Node, predicate: URIRef) -> set[Node]:
    return set(graph.objects(subject, predicate))


def _union_graph(before: Graph, after: Graph) -> Graph:
    merged = Graph()
    for triple in before:
        merged.add(triple)
    for triple in after:
        merged.add(triple)
    return merged


def _is_instance_of(graph: Graph, node: Node, target_class: URIRef) -> bool:
    """Check explicit rdf:type plus transitive rdfs:subClassOf membership."""
    class_queue = deque(_objects(graph, node, RDF.type))
    visited: set[Node] = set()
    while class_queue:
        cls = class_queue.popleft()
        if cls == target_class:
            return True
        if cls in visited:
            continue
        visited.add(cls)
        class_queue.extend(_objects(graph, cls, RDFS.subClassOf))
    return False


def load_rule_specs(graph: Graph, include_prototype: bool = False) -> dict[int, RuleSpec]:
    """Read active rule dependency metadata from the ontology graph."""
    specs: dict[int, RuleSpec] = {}
    for resource in graph.subjects(RDF.type, EX.ComplianceRule):
        raw_id = graph.value(resource, EX.ruleNumber)
        target = graph.value(resource, EX.targetClass)
        if raw_id is None or target is None:
            raise ValueError(f"Incomplete compliance-rule metadata: {resource}")
        status = str(graph.value(resource, EX.ruleStatus) or "active").lower()
        if status != "active" and not (include_prototype and status == "prototype"):
            continue
        raw_mode = graph.value(resource, EX.contextMode)
        raw_context_value = graph.value(resource, EX.contextValue)
        spec = RuleSpec(
            rule_id=int(raw_id),
            resource=resource,
            target_class=target,
            properties=frozenset(_objects(graph, resource, EX.usesProperty)),
            relations=frozenset(_objects(graph, resource, EX.usesRelation)),
            context_mode=str(raw_mode or "direct"),
            context_value=str(raw_context_value) if raw_context_value is not None else None,
            excluded_classes=frozenset(_objects(graph, resource, EX.excludesTargetClass)),
            status=status,
        )
        if spec.rule_id in specs:
            raise ValueError(f"Duplicate compliance rule number: {spec.rule_id}")
        specs[spec.rule_id] = spec
    return dict(sorted(specs.items()))


def _property_closure(graph: Graph, changed_property: URIRef) -> set[URIRef]:
    """Return the changed property and every derived property depending on it.

    Ontology direction: derivedProperty :derivedFrom sourceProperty.
    """
    result = {changed_property}
    queue = deque([changed_property])
    while queue:
        source = queue.popleft()
        for derived in graph.subjects(EX.derivedFrom, source):
            if isinstance(derived, URIRef) and derived not in result:
                result.add(derived)
                queue.append(derived)
    return result


def _allowed_target(graph: Graph, spec: RuleSpec, node: Node) -> bool:
    if not _is_instance_of(graph, node, spec.target_class):
        return False
    return not any(_is_instance_of(graph, node, excluded) for excluded in spec.excluded_classes)


def _allowed_in_either_state(before: Graph, after: Graph, spec: RuleSpec, node: Node) -> bool:
    """A target is relevant if it qualified in either the baseline or proposal."""
    return _allowed_target(before, spec, node) or _allowed_target(after, spec, node)


def _flight_children(graph: Graph, stair: Node) -> set[Node]:
    """Return canonical flight membership through child-to-parent isPartOf."""
    return {
        child for child in graph.subjects(STAIR.isPartOf, stair)
        if _is_instance_of(graph, child, STAIR.StairFlight)
    }


def _flight_membership_is_consistent(graph: Graph, stair: Node) -> bool:
    """Check that materialized hasFlight links match canonical isPartOf links."""
    canonical = _flight_children(graph, stair)
    reverse = {
        child for child in graph.objects(stair, STAIR.hasFlight)
        if _is_instance_of(graph, child, STAIR.StairFlight)
    }
    return canonical == reverse


def _parent_stairs(graph: Graph, flight: Node) -> set[Node]:
    return {
        parent for parent in graph.objects(flight, STAIR.isPartOf)
        if _is_instance_of(graph, parent, STAIR.Stair)
    }


def _storeys_for_node(graph: Graph, node: Node) -> set[Node]:
    storeys = {
        storey for storey in graph.objects(node, STAIR.isContainedInStorey)
        if _is_instance_of(graph, storey, STAIR.BuildingStorey)
    }
    # Support graphs where the materialized property-chain result is absent.
    stack = list(graph.objects(node, STAIR.isPartOf))
    visited = set()
    while stack:
        current = stack.pop()
        if current in visited:
            continue
        visited.add(current)
        if _is_instance_of(graph, current, STAIR.BuildingStorey):
            storeys.add(current)
        stack.extend(graph.objects(current, STAIR.isPartOf))
    return storeys


def _add_candidate(
    candidates: dict[tuple[int, URIRef], set[str]],
    rule_id: int,
    focus: Node,
    reason: str,
) -> None:
    if isinstance(focus, URIRef):
        candidates[(rule_id, focus)].add(reason)


def select_affected_rule_instances(
    before_graph: Graph,
    after_graph: Graph,
    *,
    include_prototype: bool = False,
) -> list[AffectedRuleInstance]:
    """Select rule/focus-node pairs potentially affected by a graph modification.

    The result is deliberately conservative: false-positive candidates are
    acceptable; omitting a genuinely affected rule instance is not.
    """
    merged = _union_graph(before_graph, after_graph)
    specs = load_rule_specs(merged, include_prototype=include_prototype)
    candidates: dict[tuple[int, URIRef], set[str]] = defaultdict(set)

    removed = set(before_graph) - set(after_graph)
    added = set(after_graph) - set(before_graph)
    delta = removed | added
    if not delta:
        return []

    # Group the RDF delta by (subject, predicate), so a value replacement is
    # treated as one semantic change rather than two unrelated events.
    changed_keys = {(s, p) for s, p, _ in delta}
    for subject, predicate in changed_keys:
        old_values = {o for s, p, o in removed if s == subject and p == predicate}
        new_values = {o for s, p, o in added if s == subject and p == predicate}

        # A class change can alter which rule target class applies to a node.
        if predicate == RDF.type:
            for spec in specs.values():
                if _allowed_in_either_state(before_graph, after_graph, spec, subject):
                    _add_candidate(
                        candidates, spec.rule_id, subject,
                        f"class_membership_change:{','.join(sorted(map(str, old_values | new_values)))}",
                    )

                # Reclassifying a parent stair or one of its flights can alter
                # single-/multi-flight applicability for every sibling flight.
                if spec.context_mode != "parent_flight_cardinality":
                    continue
                affected_parents: set[Node] = set()
                if any(_is_instance_of(g, subject, STAIR.StairFlight)
                       for g in (before_graph, after_graph)):
                    for g in (before_graph, after_graph):
                        affected_parents.update(_parent_stairs(g, subject))
                if any(_is_instance_of(g, subject, STAIR.Stair)
                       for g in (before_graph, after_graph)):
                    affected_parents.add(subject)
                for parent in affected_parents:
                    for g in (before_graph, after_graph):
                        for flight in _flight_children(g, parent):
                            if _allowed_in_either_state(before_graph, after_graph, spec, flight):
                                _add_candidate(
                                    candidates, spec.rule_id, flight,
                                    f"structural_context_change:parent_or_flight_class_membership;parent:{parent}",
                                )
            continue

        # Data-property changes: direct dependencies plus ontology-declared
        # derived-property dependencies.
        if isinstance(predicate, URIRef):
            affected_properties = _property_closure(merged, predicate)
            for spec in specs.values():
                matched = affected_properties.intersection(spec.properties)
                if not matched:
                    continue
                if spec.context_mode == "storey_aggregation":
                    for storey in _storeys_for_node(before_graph, subject) | _storeys_for_node(after_graph, subject):
                        if _allowed_target(merged, spec, storey):
                            for prop in sorted(matched, key=str):
                                reason = (
                                    f"derived_or_direct_property_change:{predicate};"
                                    f"dependency:{prop};scope:storey"
                                )
                                _add_candidate(candidates, spec.rule_id, storey, reason)
                elif _allowed_in_either_state(before_graph, after_graph, spec, subject):
                    for prop in sorted(matched, key=str):
                        _add_candidate(
                            candidates, spec.rule_id, subject,
                            f"direct_or_derived_property_change:{predicate};dependency:{prop}",
                        )

        # Structural context: a flight moved between stairs can change the
        # single-/multi-flight scope of every flight belonging to either stair.
        for spec in specs.values():
            if spec.context_mode != "parent_flight_cardinality" or predicate not in spec.relations:
                continue

            affected_parents: set[Node] = set()
            if predicate == STAIR.isPartOf and _is_instance_of(merged, subject, STAIR.StairFlight):
                for g in (before_graph, after_graph):
                    affected_parents.update(_parent_stairs(g, subject))
                affected_parents.update(
                    obj for obj in old_values | new_values
                    if _is_instance_of(merged, obj, STAIR.Stair)
                )
            elif predicate == STAIR.hasFlight and _is_instance_of(merged, subject, STAIR.Stair):
                affected_parents.add(subject)
                affected_parents.update(
                    obj for obj in old_values | new_values
                    if _is_instance_of(merged, obj, STAIR.Stair)
                )

            for parent in affected_parents:
                for g in (before_graph, after_graph):
                    for flight in _flight_children(g, parent):
                        if _allowed_in_either_state(before_graph, after_graph, spec, flight):
                            _add_candidate(
                                candidates, spec.rule_id, flight,
                                f"structural_context_change:{predicate};parent:{parent}",
                            )

        # Storey aggregate scope: changes in containment can affect the storey
        # totals even if no data property on the storey itself changes.
        for spec in specs.values():
            if spec.context_mode != "storey_aggregation" or predicate not in spec.relations:
                continue
            affected_storeys = _storeys_for_node(before_graph, subject) | _storeys_for_node(after_graph, subject)
            if predicate == STAIR.isPartOf:
                for obj in old_values | new_values:
                    if _is_instance_of(merged, obj, STAIR.BuildingStorey):
                        affected_storeys.add(obj)
                    affected_storeys.update(_storeys_for_node(before_graph, obj))
                    affected_storeys.update(_storeys_for_node(after_graph, obj))
            for storey in affected_storeys:
                if _allowed_target(merged, spec, storey):
                    _add_candidate(
                        candidates, spec.rule_id, storey,
                        f"structural_aggregation_context_change:{predicate}",
                    )

    selected = []
    for (rule_id, node), reasons in sorted(
        candidates.items(), key=lambda item: (item[0][0], str(item[0][1]))
    ):
        spec = specs[rule_id]
        # For context-dependent rules, retain the pair only if it is applicable
        # or unresolved in at least one state. This removes candidates that are
        # outside the rule's scope both before and after the change.
        if spec.context_mode in ("parent_flight_cardinality", "storey_aggregation"):
            old_applicable = _rule_instance_applicable_with_spec(before_graph, spec, node)
            new_applicable = _rule_instance_applicable_with_spec(after_graph, spec, node)
            if old_applicable is False and new_applicable is False:
                continue
        selected.append(
            AffectedRuleInstance(rule_id=rule_id, focus_node=node, reasons=tuple(sorted(reasons)))
        )
    return selected


def _rule_instance_applicable_with_spec(
    graph: Graph, spec: RuleSpec, focus_node: URIRef
) -> bool | None:
    """Return True/False for known context, or None when context is unresolved."""
    if not _allowed_target(graph, spec, focus_node):
        return False

    if spec.context_mode == "parent_flight_cardinality":
        parents = _parent_stairs(graph, focus_node)
        # IFC stair flights are expected to have one unambiguous parent stair.
        # Multiple parents or inconsistent materialized reverse links are not
        # treated as a valid single-/multi-flight context.
        if len(parents) != 1:
            return None
        parent = next(iter(parents))
        if not _flight_membership_is_consistent(graph, parent):
            return None
        count = len(_flight_children(graph, parent))
        if spec.context_value == "single":
            return count == 1
        if spec.context_value == "multi":
            return count > 1
        raise ValueError(f"Unsupported parent-flight context value: {spec.context_value}")

    if spec.context_mode == "storey_aggregation":
        return _is_instance_of(graph, focus_node, STAIR.BuildingStorey)

    return True


def rule_instance_applicable(graph: Graph, rule_id: int, focus_node: URIRef) -> bool | None:
    """Return True/False for known context, or None when context is unresolved."""
    specs = load_rule_specs(graph, include_prototype=True)
    spec = specs.get(rule_id)
    if spec is None:
        raise KeyError(f"Rule {rule_id} is not declared in the ontology")
    return _rule_instance_applicable_with_spec(graph, spec, focus_node)
