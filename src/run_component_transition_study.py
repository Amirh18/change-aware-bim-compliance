"""Component-level formula benchmark, independent of historical aggregate runner.
Controlled IFC mutations use one baseline copy per case and preserve GlobalIds.
Not a regulatory-profile assessment, physical-dimension audit, or timing study.
"""
from __future__ import annotations
import argparse
from collections import Counter, defaultdict
import csv
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import platform
import tempfile
from rdflib import Graph, URIRef
from rdflib.namespace import RDF
from dependency_engine import EX, select_affected_rule_instances
from semantic_checks import classify_rule_contexts
from run_scalability_study import load_queries, query_with_values, build_shapes, run_shacl
from run_mutation_study import (make_state, get_first, set_element_measure,
    set_landing_handrail_measure, extract_graph, get_gui, MEASURE_NAMES)

ROOT = Path(__file__).resolve().parents[1]
ABSENT = 'NOT_TARGETED'


def inventory(graph, queries):
    return {(rid, node) for rid, rule in queries.items()
            for node in graph.subjects(RDF.type, EX[rule['target']])}


def evaluate(graph, queries, pairs=None, *, engine='sparql'):
    """Exhaustive or selected target-rule states; shared formula prechecks.
    Only eligible targets are sent to the violation checker. No result for an
    absent target is represented as NOT_TARGETED, not PASS or N/A.
    """
    if engine not in ('sparql','shacl'):
        raise ValueError(engine)
    wanted = None if pairs is None else set(pairs)
    statuses, eligible = {}, defaultdict(set)
    by_rule = defaultdict(set)
    if wanted is not None:
        for rid, node in wanted:
            if rid not in queries: raise ValueError(f'Unknown rule {rid}')
            by_rule[rid].add(node)
    for rid, rule in queries.items():
        if wanted is not None and rid not in by_rule:
            continue
        p = classify_rule_contexts(graph, rid, rule['target'])
        nodes = p['all_targets'] if wanted is None else p['all_targets'] & by_rule[rid]
        for node in nodes:
            key = rid, node
            if node in p['missing']:
                statuses[key] = 'INSUFFICIENT_INFORMATION'
            elif node in p['not_applicable']:
                statuses[key] = 'NOT_APPLICABLE'
            elif node in p['eligible']:
                statuses[key] = 'PASS'
                eligible[rid].add(node)
            else:
                raise RuntimeError(f'Unclassified pair {key}')
    eligible_pairs = {(rid, n) for rid, nodes in eligible.items() for n in nodes}
    failed = set()
    if engine == 'sparql':
        for rid, nodes in eligible.items():
            query = queries[rid]['query'] if wanted is None else query_with_values(queries[rid]['query'], nodes)
            failed.update((rid, r[0]) for r in graph.query(query) if (rid, r[0]) in eligible_pairs)
    elif eligible_pairs:
        failed, conforms, _ = run_shacl(graph, build_shapes(queries, eligible))
        if not failed <= eligible_pairs or conforms != (not failed):
            raise RuntimeError('Unexpected SHACL report or out-of-scope result')
    for pair in failed:
        statuses[pair] = 'FAIL'
    return statuses


def changed(old, new):
    return {p for p in old.keys() | new.keys() if old.get(p, ABSENT) != new.get(p, ABSENT)}


def aggregate(states, queries):
    # Same precedence as the historical semantic_checks.classify_outcome.
    by_rule = defaultdict(set)
    for (rid, _), status in states.items():
        by_rule[rid].add(status)
    return {rid: next((s for s in ('FAIL','INSUFFICIENT_INFORMATION','PASS')
                       if s in by_rule[rid]), 'NOT_APPLICABLE') for rid in queries}


def category(old, new):
    if new == 'FAIL': return 'ENTERED_FAIL'
    if old == 'FAIL':
        return {'PASS':'FAIL_TO_PASS', 'INSUFFICIENT_INFORMATION':'FAIL_TO_UNKNOWN',
                'NOT_APPLICABLE':'FAIL_TO_NOT_APPLICABLE', ABSENT:'FAIL_TO_NOT_TARGETED'}[new]
    if old == ABSENT: return 'TARGET_ADDED'
    if new == ABSENT: return 'TARGET_REMOVED'
    return 'OTHER_STATUS_CHANGE'


def reconstruct(old, selected, new_subset):
    if not set(new_subset) <= selected:
        raise ValueError('Selective evaluation returned unselected pairs')
    result = {k:v for k,v in old.items() if k not in selected}
    result.update(new_subset)
    return result


def ordered(pairs):
    return sorted(pairs, key=lambda p:(p[0],str(p[1])))


def pair_rows(pairs):
    return [{'rule_id':r,'component':str(n)} for r,n in ordered(pairs)]


def state_rows(states):
    return [{'rule_id':r,'component':str(n),'status':states[r,n]} for r,n in ordered(states)]


def compare(before, after, queries=None, *, shacl=False):
    queries = queries or load_queries()
    old = evaluate(before, queries)
    new = evaluate(after, queries)
    required = changed(old,new)
    candidates = {(x.rule_id,x.focus_node):list(x.reasons)
                  for x in select_affected_rule_instances(before,after) if x.rule_id in queries}
    raw = set(candidates)
    # Scope inventory includes N/A and missing pairs. The original selector
    # prunes permanently nonapplicable candidates; reporting still needs
    # to insert/delete those rows if their target class membership changes.
    inventory_delta = inventory(before,queries) ^ inventory(after,queries)
    for p in inventory_delta:
        candidates.setdefault(p,[]).append('report_target_inventory_change')
    selected = set(candidates)
    a0,a1 = aggregate(old,queries),aggregate(new,queries)
    transitions=[]
    for r,n in ordered(required):
        s0,s1=old.get((r,n),ABSENT),new.get((r,n),ABSENT)
        transitions.append({'rule_id':r,'component':str(n),'before':s0,'after':s1,
            'category':category(s0,s1),'aggregate_before':a0[r], 'aggregate_after':a1[r],
            'masked_by_aggregate':a0[r]==a1[r],'selected':(r,n) in selected})
    selective=evaluate(after,queries,selected)
    rebuilt=reconstruct(old,selected,selective)
    parity_sp=not changed(rebuilt,new)
    record={'before':state_rows(old),'after':state_rows(new),
        'aggregate_before':a0,'aggregate_after':a1,
        'aggregate_changed_rules':[r for r in queries if a0[r]!=a1[r]],
        'transitions':transitions,'required_count':len(required),
        'masked_count':sum(x['masked_by_aggregate'] for x in transitions),
        'transition_categories':dict(Counter(x['category'] for x in transitions)),
        'exhaustive_pair_count':len(old.keys() | new.keys()),
        'selector_pair_count':len(raw),'selected_count':len(selected),
        'inventory_added_candidates':pair_rows(selected-raw),
        'selector_missed':pair_rows(required-raw),
        'missed':pair_rows(required-selected),'extra':pair_rows(selected-required),
        'candidates':[{'rule_id':r,'component':str(n),'reasons':candidates[r,n]} for r,n in ordered(selected)],
        'sparql_reconstructed_parity':parity_sp,
        'sparql_reconstructed_mismatches':pair_rows(changed(rebuilt,new)),
        'shacl_executed':shacl,'shacl_status_parity':None,'shacl_reconstructed_parity':None}
    if shacl:
        h0,h1=evaluate(before,queries,engine='shacl'),evaluate(after,queries,engine='shacl')
        hs=evaluate(after,queries,selected,engine='shacl')
        hr=reconstruct(h0,selected,hs)
        record.update(shacl_before=state_rows(h0),shacl_after=state_rows(h1),
            shacl_status_parity=(h0==old and h1==new),
            shacl_before_mismatches=pair_rows(changed(h0,old)),
            shacl_after_mismatches=pair_rows(changed(h1,new)),
            shacl_reconstructed_parity=hr==h1,
            shacl_reconstructed_mismatches=pair_rows(changed(hr,h1)))
    return record


def stable_graph(graph, components, path):
    """Canonicalize mapper's class/STEP-ID URIs by actual IFC GlobalId.
    Reject absent/duplicate identities. No heuristic matching across exports.
    """
    import ifcopenshell
    from rdf_mapper import get_individual_uri, extract_railing_classification
    model=ifcopenshell.open(str(path)); mapping={}; seen=set()
    for (typ,step), data in components.items():
        entity=model.by_id(int(step))
        guid=getattr(entity,'GlobalId',None)
        if not guid or guid in seen:
            raise RuntimeError(f'Missing/duplicate GlobalId for {typ} #{step}')
        seen.add(guid)
        old=get_individual_uri(typ,step,extract_railing_classification(data) if typ=='IfcRailing' else None)
        # Percent encoding prevents unsafe URI characters in malformed IDs.
        from urllib.parse import quote
        mapping[old]=EX['Component_'+quote(guid,safe='')]
    result=Graph()
    for s,p,o in graph:
        result.add((mapping.get(s,s),p,mapping.get(o,o)))
    for _,node in inventory(result,load_queries()):
        if node not in set(mapping.values()):
            raise RuntimeError(f'Unmapped target identity {node}')
    return result


def ifc_case(case, ui, queries, *, shacl):
    import ifcopenshell
    with tempfile.TemporaryDirectory(prefix='jcem_component_') as td:
        p0=Path(td)/'before.ifc'; p1=Path(td)/'after.ifc'
        spec=make_state(case,False,p0)
        model=ifcopenshell.open(str(p0))
        target=get_first(model,'IfcRailing' if spec['target_rule'] in (11,12,13,14) else 'IfcStairFlight')
        guid=target.GlobalId
        # Same baseline copy retains generated sibling identity; only edit the
        # specified measurement. Do not independently regenerate the sibling.
        if spec['target_rule']==13 and spec['property']=='landing handrail height':
            set_landing_handrail_measure(model,target,spec['new_value'])
        else:
            set_element_measure(model,target,MEASURE_NAMES[spec['property']],spec['new_value'])
        model.write(str(p1))
        g0,c0,_=extract_graph(ui,p0); g1,c1,_=extract_graph(ui,p1)
        result=compare(stable_graph(g0,c0,p0),stable_graph(g1,c1,p1),queries,shacl=shacl)
        result.update(case_id=case['case_id'],target_global_id=guid,case_parameters=spec)
        return result


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--cases',nargs='+',default=['all'],help='all or explicit IDs, e.g. M050')
    ap.add_argument('--no-shacl',action='store_true')
    ap.add_argument('--out',type=Path,required=True)
    args=ap.parse_args()
    import ifcopenshell, rdflib
    if not args.no_shacl: import pyshacl
    queries=load_queries(); ui=get_gui()
    protocol=json.loads((ROOT/'data/protocols/mutation_cases_72.json').read_text(encoding='utf-8'))['cases']
    cases=[c for c in protocol if args.cases==['all'] or c['case_id'] in args.cases]
    if not cases or (args.cases!=['all'] and set(args.cases)!={c['case_id'] for c in cases}):
        ap.error('Unknown case ID; use all or explicit M001 ... M072')
    historical=json.loads((ROOT/'data/results/windows_2026-11-30/full_ifc_shacl_72case.json').read_text(encoding='utf-8'))
    reference={c['case_id']:c for c in historical['cases']}
    report={'scope':'CONTROLLED IFC FORMULA-LEVEL COMPONENT TRANSITIONS; NOT REGULATORY VALIDATION',
            'timestamp_utc':datetime.now(timezone.utc).isoformat(),'python':platform.python_version(),
            'platform':platform.platform(),'rdflib':rdflib.__version__,'ifcopenshell':ifcopenshell.version,
            'pyshacl':None if args.no_shacl else pyshacl.__version__,
            'input_hashes':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in
                [ROOT/'src/stair_ontology.ttl',ROOT/'src/compliance_gui.py',ROOT/'src/run_mutation_study.py',
                 ROOT/'src/run_component_transition_study.py',ROOT/'src/dependency_engine.py',ROOT/'src/semantic_checks.py',
                 ROOT/'data/fixtures/stair_mep_mutation_base.ifc',ROOT/'data/protocols/mutation_cases_72.json']},
            'cases':[]}
    for i,case in enumerate(cases,1):
        print(f'[{i}/{len(cases)}] {case["case_id"]}',flush=True)
        row=ifc_case(case,ui,queries,shacl=not args.no_shacl)
        ref=reference[case['case_id']]
        row['historical_aggregate_parity']=(
            {str(k):v for k,v in row['aggregate_before'].items()}==ref['old_full_status'] and
            {str(k):v for k,v in row['aggregate_after'].items()}==ref['new_full_status'])
        row['historical_gui_changed_rules']=ref['gui_analyzer_changed_rule_ids']
        row['historical_gui_extra_outward']=ref['gui_analyzer_extra_outward']
        report['cases'].append(row)
        print('  transitions=',row['required_count'],'masked=',row['masked_count'],
              'missed=',len(row['missed']),'SPARQL reconstruction=',row['sparql_reconstructed_parity'],
              'SHACL parity=',row['shacl_status_parity'],'SHACL reconstruction=',row['shacl_reconstructed_parity'],
              'historical aggregate=',row['historical_aggregate_parity'],flush=True)
    rows=report['cases']
    summary={'n_requested':len(cases),'n_completed':len(rows),
        'total_exhaustive_pairs':sum(r['exhaustive_pair_count'] for r in rows),
        'total_selected':sum(r['selected_count'] for r in rows),
        'total_required':sum(r['required_count'] for r in rows),
        'total_masked':sum(r['masked_count'] for r in rows),
        'transition_categories':dict(Counter(t['category'] for r in rows for t in r['transitions'])),
        'masked_categories':dict(Counter(t['category'] for r in rows for t in r['transitions'] if t['masked_by_aggregate'])),
        'total_inventory_added_candidates':sum(len(r['inventory_added_candidates']) for r in rows),
        'total_selector_missed':sum(len(r['selector_missed']) for r in rows),
        'total_missed':sum(len(r['missed']) for r in rows),
        'total_extra':sum(len(r['extra']) for r in rows),
        'sparql_reconstruction_matches':sum(r['sparql_reconstructed_parity'] for r in rows),
        'shacl_status_matches':None if args.no_shacl else sum(r['shacl_status_parity'] for r in rows),
        'shacl_reconstruction_matches':None if args.no_shacl else sum(r['shacl_reconstructed_parity'] for r in rows),
        'historical_aggregate_matches':sum(r['historical_aggregate_parity'] for r in rows)}
    report['summary']=summary
    args.out.parent.mkdir(parents=True,exist_ok=True)
    args.out.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    csv_path=args.out.with_suffix('.csv')
    with csv_path.open('w',newline='',encoding='utf-8') as f:
        fields=['case_id','rule_id','component','before','after','category','aggregate_before','aggregate_after','masked_by_aggregate','selected']
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader()
        for row in rows:
            for t in row['transitions']: w.writerow({'case_id':row['case_id'],**t})
    print('Saved:',args.out,csv_path); print('SUMMARY:',json.dumps(summary,indent=2))
    if (summary['total_missed'] or summary['sparql_reconstruction_matches']!=len(rows) or
        summary['historical_aggregate_matches']!=len(rows) or (not args.no_shacl and
        (summary['shacl_status_matches']!=len(rows) or summary['shacl_reconstruction_matches']!=len(rows)))):
        raise SystemExit('VALIDATION GATE FAILED; inspect saved results')

if __name__=='__main__': main()
