"""Component-state regression tests, not independent regulatory labels."""
import json
from pathlib import Path
import sys
import pytest
from rdflib import Graph
from rdflib.namespace import RDF
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from run_component_transition_study import (compare, evaluate, aggregate, changed,
    ifc_case, ABSENT, reconstruct)
from run_compound_change_study import (add_stair, add_storey, add_flight, clone,
    set_value, make_scenario, remove_flight, EX)
from run_scalability_study import load_queries
from dependency_engine import select_affected_rule_instances
from run_mutation_study import get_gui


def graph_pair(h=175,g=280):
    g0=Graph().parse(ROOT/'src/stair_ontology.ttl',format='turtle')
    add_storey(g0,EX.Storey_Main); add_stair(g0,EX.A,EX.Storey_Main)
    add_flight(g0,EX.Focal,EX.A,h=h,g=g,n=20)
    add_flight(g0,EX.Sibling,EX.A,h=150,g=280,n=10)
    return g0,clone(g0)


def transition(row,rid,node):
    return next(t for t in row['transitions'] if t['rule_id']==rid and t['component']==str(node))


def assert_rebuilt(row):
    assert row['missed']==[]
    assert row['sparql_reconstructed_parity'] is True


def test_m050_rdf_surrogate_masks_fail_to_unknown():
    before,after=graph_pair(125,250)
    set_value(after,EX.Focal,EX.hasRiserHeight,None)
    set_value(after,EX.Focal,EX.hasClimbHeight,None)
    row=compare(before,after)
    t=transition(row,1,EX.Focal)
    assert (t['before'],t['after'],t['category'])==('FAIL','INSUFFICIENT_INFORMATION','FAIL_TO_UNKNOWN')
    assert t['masked_by_aggregate'] and row['aggregate_changed_rules']==[3,5,10]
    assert row['required_count']==4 and row['masked_count']==1
    assert_rebuilt(row)


def test_new_failure_hidden_under_existing_failure():
    before,after=graph_pair()
    set_value(after,EX.Focal,EX.hasRiserHeight,200)
    set_value(after,EX.Focal,EX.hasClimbHeight,4000)
    row=compare(before,after); t=transition(row,1,EX.Focal)
    assert (t['before'],t['after'],t['category'])==('PASS','FAIL','ENTERED_FAIL')
    assert t['masked_by_aggregate']; assert_rebuilt(row)


def test_resolved_violation_hidden_under_existing_failure():
    before,after=graph_pair(200,280)
    set_value(after,EX.Focal,EX.hasRiserHeight,175)
    set_value(after,EX.Focal,EX.hasClimbHeight,3500)
    row=compare(before,after); t=transition(row,1,EX.Focal)
    assert t['category']=='FAIL_TO_PASS' and t['masked_by_aggregate']
    assert_rebuilt(row)


def test_violation_identity_swap_preserves_aggregate_and_failure_count():
    before,after=graph_pair()
    set_value(after,EX.Focal,EX.hasRiserHeight,200)
    set_value(after,EX.Focal,EX.hasClimbHeight,4000)
    set_value(after,EX.Sibling,EX.hasRiserHeight,175)
    set_value(after,EX.Sibling,EX.hasClimbHeight,1750)
    row=compare(before,after)
    ts=[t for t in row['transitions'] if t['rule_id']==1]
    assert {t['category'] for t in ts}=={'ENTERED_FAIL','FAIL_TO_PASS'}
    assert len(ts)==2 and all(t['masked_by_aggregate'] for t in ts)
    assert_rebuilt(row)


def test_inverse_only_change_selects_rule9_and_rule10():
    before,after=graph_pair(); remove_flight(before,EX.Sibling); after=clone(before)
    after.remove((EX.A,EX.hasFlight,EX.Focal))
    selected={(x.rule_id,x.focus_node) for x in select_affected_rule_instances(before,after)}
    assert {(9,EX.Focal),(10,EX.Focal)}<=selected
    row=compare(before,after)
    assert transition(row,9,EX.Focal)['after']=='INSUFFICIENT_INFORMATION'
    assert transition(row,10,EX.Focal)['before']=='NOT_APPLICABLE'
    assert_rebuilt(row)


def test_inventory_removes_inapplicable_rows():
    before,after=graph_pair(); remove_flight(after,EX.Focal)
    row=compare(before,after)
    t=transition(row,9,EX.Focal)
    assert (t['before'],t['after'])==('NOT_APPLICABLE',ABSENT)
    assert_rebuilt(row)


def test_inventory_adds_nonapplicable_and_incomplete_rows():
    before,after=graph_pair(); add_flight(after,EX.Added,EX.A)
    set_value(after,EX.Added,EX.hasRiserHeight,None)
    set_value(after,EX.Added,EX.hasClimbHeight,None)
    row=compare(before,after)
    assert transition(row,9,EX.Added)['after']=='NOT_APPLICABLE'
    assert transition(row,1,EX.Added)['after']=='INSUFFICIENT_INFORMATION'
    assert_rebuilt(row)


def test_no_change_reconstructs_all_cached_rows():
    before,after=graph_pair(); row=compare(before,after)
    assert row['selected_count']==row['required_count']==0
    assert_rebuilt(row)


@pytest.mark.parametrize('name',['move_plus_dimensions','add_flight_to_single_parent',
    'remove_flight_from_multi_parent','multi_railing_reclassification','coordinated_multi_component'])
def test_compound_inventory_and_full_report_reconstruction(name):
    before,after=make_scenario(name,2); assert_rebuilt(compare(before,after))


def test_actual_m050_ifc_and_shacl():
    pytest.importorskip('ifcopenshell');pytest.importorskip('pyshacl')
    cases=json.loads((ROOT/'data/protocols/mutation_cases_72.json').read_text(encoding='utf-8'))['cases']
    case=next(c for c in cases if c['case_id']=='M050')
    row=ifc_case(case,get_gui(),load_queries(),shacl=True)
    ts=[t for t in row['transitions'] if t['rule_id']==1]
    assert len(ts)==1
    t=ts[0]
    assert t['component'].endswith('Component_'+row['target_global_id'])
    assert (t['before'],t['after'],t['category'])==('FAIL','INSUFFICIENT_INFORMATION','FAIL_TO_UNKNOWN')
    assert t['masked_by_aggregate'] and row['aggregate_changed_rules']==[3,5,10]
    assert row['shacl_status_parity'] and row['shacl_reconstructed_parity']
    assert_rebuilt(row)
