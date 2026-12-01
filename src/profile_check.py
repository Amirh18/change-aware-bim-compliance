"""Explicit, source-aware checking of RDF targets with a documented context sidecar.

This is a separate research pathway. It never silently substitutes legacy tread
length for source-defined going or treats formula-level SHACL as legal compliance.
The original 14-rule numerical benchmark, shapes and selector are unchanged.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
from collections import Counter
from rdflib import Graph, Literal, URIRef
from rdflib.namespace import RDF
from semantic_checks import STAIR, NUMERIC_DATATYPES, _flight_membership_is_consistent
from regulatory_applicability import (evaluate_rule_with_context, RULE_METADATA,
    INSO_PROFILE, ISO_PROFILE, OSHA_PROFILE, INSUFFICIENT, NOT_APPLICABLE)

DRAFT = 'INSO_DRAFT_PETROLEUM_ACCESS'
GENERAL = 'GENERAL_BUILDING_UNSUPPORTED'
PROFILES = {
    DRAFT: (INSO_PROFILE, 'PETROLEUM_ACCESS', frozenset(range(1,14))),
    ISO_PROFILE: (ISO_PROFILE, 'MACHINERY_ACCESS', frozenset({1,2,3,4,9,10,11,12,13})),
    OSHA_PROFILE: (OSHA_PROFILE, 'US_CONSTRUCTION', frozenset({14})),
    GENERAL: (None, 'GENERAL_BUILDING', frozenset()),
}
USES = {value[1] for value in PROFILES.values()} | {'OTHER'}
TARGETS = {'StairFlight': set(range(1,11)), 'Guardrail': {11},
           'GuardrailZone': {11}, 'Handrail': {12,14}, 'LandingHandrail': {13}}
BINDINGS = {
    'rise_mm': {'hasRiserHeight'}, 'going_mm': {'hasTreadLength'},
    'nosing_overlap_mm': {'hasNosingLength'}, 'number_of_risers': {'hasNumberOfRisers'},
    'guardrail_height_mm': {'hasGuardrailHeight'},
    'stair_handrail_height_mm': {'hasHandrailHeight'},
    'landing_handrail_height_mm': {'hasLandingHandrailHeight'},
    'handrail_height_mm': {'hasHandrailHeight'},
}
# hasTreadLength is permitted as going ONLY when an explicit binding attests
# that the stored value is source-defined going, not raw tread depth.
# GuardrailZone is a manually supplied supplemental assessment entity, not a
# claim that the current IFC extractor identifies every unprotected edge.


def _text(value):
    return isinstance(value, str) and bool(value.strip())


def _project(doc):
    p = doc.get('profile')
    if p is not None and (not isinstance(p,str) or p not in PROFILES):
        raise ValueError(f'Unsupported profile identifier: {p!r}; use an explicit supported identifier or null')
    if not isinstance(doc.get('targets', {}), dict):
        raise ValueError('targets must be an object keyed by RDF node IRI')
    for node,target in doc.get('targets',{}).items():
        if not isinstance(target,dict) or any(not isinstance(target.get(k,{}),dict) for k in ('context','measurements','measurement_basis','measurement_bindings')):
            raise ValueError(f'Invalid target context object: {node}')
    return p


def _row(node, rid, profile, status, reason, **extra):
    return {'node': str(node), 'rule_id': rid, 'profile': profile,
            'status': status, 'reason': reason, **extra}


def _flight_context(graph, node):
    parents = {p for p in graph.objects(node, STAIR.isPartOf)
               if (p, RDF.type, STAIR.Stair) in graph}
    if len(parents) != 1:
        return None
    parent = next(iter(parents))
    if not _flight_membership_is_consistent(graph, parent):
        return None
    return len({c for c in graph.subjects(STAIR.isPartOf, parent)
                if (c, RDF.type, STAIR.StairFlight) in graph})


def _scope_gate(profile, doc, target):
    if profile is None:
        return INSUFFICIENT, 'No governing profile selected.'
    if not _text(doc.get('jurisdiction')) or not _text(doc.get('selection_basis')):
        return INSUFFICIENT, 'Document the jurisdiction and profile-selection basis.'
    if profile == GENERAL:
        return NOT_APPLICABLE, 'General-building regulatory rules are not implemented.'
    use = target.get('access_use')
    if not isinstance(use,str) or use not in USES or not _text(target.get('scope_basis')):
        return INSUFFICIENT, 'Document the actual component use and its scope evidence.'
    if use != PROFILES[profile][1]:
        return NOT_APPLICABLE, 'Documented component use is outside the selected profile.'
    return None, None


def _evaluate(graph, node, rid, kinds, doc, target, profile):
    def row(status, reason, **extra):
        return _row(node, rid, profile, status, reason, **extra)
    if profile is not None and rid not in PROFILES[profile][2]:
        return row(NOT_APPLICABLE, 'Rule not in the implemented subset of the selected profile.')
    status, reason = _scope_gate(profile, doc, target)
    if status:
        return row(status, reason)
    if len(kinds) != 1:
        return row(INSUFFICIENT, 'Conflicting explicit target classifications.')
    c = dict(target.get('context', {}))
    c['regulatory_profile'] = PROFILES[profile][0]
    if rid <= 10:
        configuration = c.get('stair_configuration')
        if configuration not in {'STRAIGHT', 'SPIRAL'} or not _text(c.get('configuration_basis')):
            return row(INSUFFICIENT, 'Documented straight/spiral classification is required; other configurations are unsupported.')
        # Conservative prototype: section 6 is used for straight stairs; no
        # assumption of mutual exclusion as a legal interpretation for spirals.
        if rid in {1,2,4,9,10} and configuration == 'SPIRAL':
            decision = c.get('section6_applies')
            if not isinstance(decision,bool) or not _text(c.get('section6_basis')):
                return row(INSUFFICIENT, 'Potential general/spiral provision overlap needs an explicit source interpretation.')
            if not decision:
                return row(NOT_APPLICABLE, 'General provision excluded by the supplied source interpretation.')
        if rid == 5 and configuration != 'SPIRAL':
            return row(NOT_APPLICABLE, 'Spiral advisory provision is outside this target context.')
        if rid in {6,7,8} and configuration != 'SPIRAL':
            return row(NOT_APPLICABLE, 'Single-flight spiral provision is outside this target context.')
        if rid in {6,7,8,9,10}:
            c['flight_count'] = _flight_context(graph, node)
            if c['flight_count'] is None:
                return row(INSUFFICIENT, 'Missing or inconsistent parent/flight relationships in RDF.')
        if rid == 9:
            fc = c.get('flight_configuration')
            if fc not in {'STRAIGHT','SPIRAL'}:
                return row(INSUFFICIENT, 'Flight configuration is not established.')
        if rid in {7,8} and not _text(c.get('landing_feasibility_basis')):
            c.pop('intermediate_landing_feasibility', None)
    if rid == 14 and c.get('handrail_height_datum') != 'OSHA_TREAD_FORWARD_EDGE':
        return row(INSUFFICIENT, 'OSHA-specific handrail measurement datum must be established.')
    for key in ('landing_present','guardrail_present','top_rail_also_handrail'):
        if key in c and not isinstance(c[key], bool):
            c[key] = None
    # Do not silently use RDF hasTreadLength as going or a uniform rise product
    # as measured climb. A sidecar supplies reviewed numerical inputs and basis.
    raw = target.get('measurements', {})
    evidence = target.get('measurement_basis', {})
    m = {k:v for k,v in raw.items() if isinstance(v,(int,float)) and not isinstance(v,bool)
         and math.isfinite(v) and v >= 0 and _text(evidence.get(k))}
    for key, binding in target.get('measurement_bindings',{}).items():
        # The explicit binding is authoritative; never fall back to a stale
        # manual value if the graph datum is absent, invalid or ambiguous.
        m.pop(key,None)
        if not isinstance(binding,dict) or not _text(binding.get('basis')):
            continue
        prop = binding.get('predicate')
        if key not in BINDINGS or prop not in BINDINGS[key]:
            continue
        expected_unit = 'count' if key=='number_of_risers' else 'mm'
        if binding.get('unit') != expected_unit:
            continue
        values = list(graph.objects(node,STAIR[prop]))
        if len(values)!=1 or not isinstance(values[0],Literal) or values[0].datatype not in NUMERIC_DATATYPES:
            continue
        try:
            v=float(values[0])
        except (ValueError,TypeError,OverflowError):
            continue
        if math.isfinite(v) and v>=0:
            m[key]=v
    if rid == 14 and 'handrail_height_in' in m and 'handrail_height_mm' in m:
        if abs(m['handrail_height_in'] * 25.4 - m['handrail_height_mm']) > 1e-8:
            return row(INSUFFICIENT, 'Conflicting inch and millimetre handrail measurements.')
    result = evaluate_rule_with_context(rid, m, c)
    # The source module includes shared references; retain selected profile and
    # distinguish these provisional source interpretations from benchmark formulas.
    return {'node': str(node), 'profile': profile, **result}


def evaluate_snapshot(graph: Graph, doc: dict) -> dict:
    profile = _project(doc)
    nodes = {}
    for kind in TARGETS:
        for node in graph.subjects(RDF.type, STAIR[kind]):
            nodes.setdefault(node,set()).add(kind)
    unclassified = sorted(str(n) for n in set(graph.subjects(RDF.type, STAIR.Railing))-set(nodes))
    unknown = set(doc.get('targets',{})) - {str(n) for n in nodes}
    if unknown:
        raise ValueError(f'Sidecar references non-target/missing RDF node(s): {sorted(unknown)}')
    rows = []
    for node,kinds in sorted(nodes.items(),key=lambda x:str(x[0])):
        if 'LandingHandrail' in kinds:
            kinds.discard('Handrail')
        target = doc.get('targets',{}).get(str(node),{})
        for rid in sorted(set().union(*(TARGETS[k] for k in kinds))):
            rows.append(_evaluate(graph,node,rid,kinds,doc,target,profile))
    return {'mode':'PROVISIONAL_PROFILE_AWARE_PYTHON_EVALUATION', 'profile':profile,
            'jurisdiction':doc.get('jurisdiction'), 'selection_basis':doc.get('selection_basis'),
            'coverage':'UNSUPPORTED' if profile==GENERAL else 'PARTIAL_IMPLEMENTED_RULES_ONLY',
            'source_status':'DRAFT_SOURCE_NOT_CONFIRMED_ISSUED' if profile==DRAFT else 'EXPERT_APPLICABILITY_REVIEW_PENDING',
            'unclassified_railing_nodes':unclassified, 'status_counts':dict(sorted(Counter(r['status'] for r in rows).items())),
            'rows':rows}


def compare_snapshots(before_graph, before_doc, after_graph, after_doc):
    # Conservative full recheck, including profile/context-only changes which
    # cannot be detected from RDF predicate deltas alone. No incremental claim.
    before = evaluate_snapshot(before_graph,before_doc)
    after = evaluate_snapshot(after_graph,after_doc)
    def index(report):
        return {(r['node'],r['rule_id']):r for r in report['rows']}
    a,b=index(before),index(after)
    changes=[]
    for node,rid in sorted(a.keys() | b.keys()):
        x,y=a.get((node,rid)),b.get((node,rid))
        if x!=y:
            changes.append({'node':node,'rule_id':rid,'before':x,'after':y,
                'status_changed':(x or {}).get('status')!=(y or {}).get('status')})
    return {'recheck_policy':'FULL_CONTEXTUAL_RECHECK', 'before':before,'after':after,'changes':changes}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--graph',required=True,type=Path)
    p.add_argument('--context',required=True,type=Path)
    p.add_argument('--after-graph',type=Path)
    p.add_argument('--after-context',type=Path)
    p.add_argument('--out',required=True,type=Path)
    a=p.parse_args()
    if a.after_graph and not a.after_context:
        p.error('--after-graph requires --after-context')
    inputs=[a.graph,a.context]+([a.after_graph] if a.after_graph else [])+([a.after_context] if a.after_context else [])
    if a.out.resolve() in {x.resolve() for x in inputs}:
        p.error('Output must not replace an input.')
    g=Graph().parse(a.graph); d=json.loads(a.context.read_text(encoding='utf-8-sig'))
    if a.after_context:
        g2=Graph().parse(a.after_graph) if a.after_graph else g
        d2=json.loads(a.after_context.read_text(encoding='utf-8-sig'))
        report=compare_snapshots(g,d,g2,d2)
    else:
        report=evaluate_snapshot(g,d)
    report['input_sha256']={str(x):hashlib.sha256(x.read_bytes()).hexdigest() for x in inputs}
    a.out.parent.mkdir(parents=True,exist_ok=True)
    a.out.write_text(json.dumps(report,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    print('Saved:',a.out)

if __name__=='__main__':
    main()
