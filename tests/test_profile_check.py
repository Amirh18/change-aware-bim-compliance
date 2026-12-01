from pathlib import Path
from copy import deepcopy
import json
import sys
import pytest
from rdflib import Graph, URIRef, Literal
from rdflib.namespace import RDF
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from profile_check import evaluate_snapshot, compare_snapshots, DRAFT, GENERAL, ISO_PROFILE, OSHA_PROFILE
from semantic_checks import STAIR
F=URIRef('urn:demo:flight'); H=URIRef('urn:demo:handrail'); S=URIRef('urn:demo:stair')
D=ROOT/'data/profile_demo'

def graph(name='before'):
    return Graph().parse(D/f'{name}.ttl')

def ctx(name='straight_before'):
    return json.loads((D/f'{name}.json').read_text())

def rows(g,d):
    return {(r['node'],r['rule_id']):r for r in evaluate_snapshot(g,d)['rows']}

def status(r,n,rid): return r[str(n),rid]['status']


def test_straight_excludes_spiral_and_osha():
    r=rows(graph(),ctx())
    assert status(r,F,1)=='PASS'
    for i in [5,6,7,8]: assert status(r,F,i)=='NOT_APPLICABLE'
    assert status(r,H,12)=='PASS' and status(r,H,14)=='NOT_APPLICABLE'


def test_rdf_bound_rise_and_derived_climb_proposal():
    changes=compare_snapshots(graph(),ctx(),graph('after'),ctx('straight_after'))['changes']
    assert {x['rule_id'] for x in changes if x['status_changed']}=={1,3,9}
    assert next(x for x in changes if x['rule_id']==1)['after']['status']=='FAIL'


def test_spiral_advisory_and_unresolved_overlap():
    r=rows(graph(),ctx('spiral'))
    assert status(r,F,5)=='ADVISORY_REVIEW_REQUIRED'
    assert status(r,F,1)=='INSUFFICIENT_INFORMATION'
    assert status(r,F,6)=='PASS' and status(r,F,7)=='PASS' and status(r,F,8)=='NOT_APPLICABLE'


def test_explicit_overlap_interpretation_controls_general_rule():
    d=ctx('spiral');c=d['targets'][str(F)]['context'];c.update(section6_applies=False,section6_basis='Hypothetical documented interpretation')
    assert status(rows(graph(),d),F,1)=='NOT_APPLICABLE'
    c['section6_applies']=True
    assert status(rows(graph(),d),F,1)=='PASS'


def test_profile_switch_without_graph_change():
    g=graph(); r=compare_snapshots(g,ctx(),g,ctx('osha'))
    assert r['recheck_policy']=='FULL_CONTEXTUAL_RECHECK'
    assert {(x['rule_id'],x['before']['status'],x['after']['status']) for x in r['changes'] if x['status_changed']} >= {(12,'PASS','NOT_APPLICABLE'),(14,'NOT_APPLICABLE','FAIL')}


def test_unselected_and_unknown_profiles():
    d=ctx(); d['profile']=None
    assert {r['status'] for r in rows(graph(),d).values()}=={'INSUFFICIENT_INFORMATION'}
    d['profile']='TYPO'
    with pytest.raises(ValueError):rows(graph(),d)


def test_general_building_explicitly_unsupported():
    d=ctx();d['profile']=GENERAL
    result=evaluate_snapshot(graph(),d)
    assert result['coverage']=='UNSUPPORTED' and set(result['status_counts'])=={'NOT_APPLICABLE'}


def test_missing_or_mismatched_target_scope():
    d=ctx(); del d['targets'][str(F)]['scope_basis']
    assert status(rows(graph(),d),F,1)=='INSUFFICIENT_INFORMATION'
    d['targets'][str(F)].update(scope_basis='General stair',access_use='GENERAL_BUILDING')
    assert status(rows(graph(),d),F,1)=='NOT_APPLICABLE'


def test_iso_excludes_draft_specific_spiral_rules():
    d=ctx('spiral');d['profile']=ISO_PROFILE;d['targets'][str(F)]['access_use']='MACHINERY_ACCESS'
    assert all(status(rows(graph(),d),F,i)=='NOT_APPLICABLE' for i in range(5,9))


def test_unreviewed_tread_mapping_does_not_infer_going():
    d=ctx(); del d['targets'][str(F)]['measurement_bindings']['going_mm']['basis']
    assert status(rows(graph(),d),F,1)=='INSUFFICIENT_INFORMATION'


def test_removed_and_ambiguous_measurements_do_not_fall_back():
    d=ctx();g=graph(); d['targets'][str(F)]['measurements']['rise_mm']=175; d['targets'][str(F)]['measurement_basis']['rise_mm']='Old manual observation'
    g.remove((F,STAIR.hasRiserHeight,None));assert status(rows(g,d),F,1)=='INSUFFICIENT_INFORMATION'
    g.add((F,STAIR.hasRiserHeight,Literal(175)));g.add((F,STAIR.hasRiserHeight,Literal(180)))
    assert status(rows(g,d),F,1)=='INSUFFICIENT_INFORMATION'


def test_missing_inverse_prevents_cardinality_decision():
    g=graph();g.remove((S,STAIR.hasFlight,F))
    assert status(rows(g,ctx()),F,9)=='INSUFFICIENT_INFORMATION'


def test_exception_requires_documented_feasibility():
    d=ctx('spiral');g=graph();g.set((F,STAIR.hasNumberOfRisers,Literal(17)))
    c=d['targets'][str(F)]['context']; c['intermediate_landing_feasibility']='IMPRACTICABLE'
    assert status(rows(g,d),F,8)=='INSUFFICIENT_INFORMATION'
    c['landing_feasibility_basis']='Synthetic assumption of impracticability'
    r=rows(g,d);assert status(r,F,7)=='NOT_APPLICABLE' and status(r,F,8)=='PASS'
    c['intermediate_landing_feasibility']='FEASIBLE';r=rows(g,d)
    assert status(r,F,7)=='FAIL' and status(r,F,8)=='NOT_APPLICABLE'


def test_osha_datum_and_top_edge_alternative():
    d=ctx('osha');g=graph();g.set((H,STAIR.hasHandrailHeight,Literal(900)))
    assert status(rows(g,d),H,14)=='PASS'
    c=d['targets'][str(H)]['context'];c['top_rail_also_handrail']=True
    assert status(rows(g,d),H,14)=='FAIL'
    c['handrail_height_datum']='STAIR_NOSING'
    assert status(rows(g,d),H,14)=='INSUFFICIENT_INFORMATION'


def test_landing_target_not_stair_handrail():
    g=graph();g.add((H,RDF.type,STAIR.LandingHandrail));r=rows(g,ctx())
    assert (str(H),12) not in r and (str(H),14) not in r
    assert status(r,H,13)=='INSUFFICIENT_INFORMATION'


def test_guardrail_zone_checks_absence():
    g=graph();d=ctx();z=URIRef('urn:demo:zone');g.add((z,RDF.type,STAIR.GuardrailZone))
    d['targets'][str(z)]={'access_use':'PETROLEUM_ACCESS','scope_basis':'Synthetic edge','context':{'guardrail_present':False},'measurements':{'potential_fall_height_mm':501},'measurement_basis':{'potential_fall_height_mm':'Synthetic drop'}}
    assert status(rows(g,d),z,11)=='FAIL'


def test_missing_target_context_is_not_pass_and_unclassified_rail_reported():
    g=graph();g.add((URIRef('urn:demo:unknownrail'),RDF.type,STAIR.Railing));d=ctx();del d['targets'][str(H)]
    r=evaluate_snapshot(g,d)
    assert 'urn:demo:unknownrail' in r['unclassified_railing_nodes']
    assert status(rows(g,d),H,12)=='INSUFFICIENT_INFORMATION'
