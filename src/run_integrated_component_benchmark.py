"""Saved-IFC to component-state-map timing; reuses v1.2.1 formula methods."""
from __future__ import annotations

import argparse
import csv
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import json
from pathlib import Path
import platform
import statistics
import subprocess
import tempfile
from time import perf_counter

import ifcopenshell
from run_component_transition_study import (
    ROOT, stable_graph, inventory, evaluate, reconstruct, changed, state_rows,
)
from run_mutation_study import (
    make_state, get_first, set_element_measure, set_landing_handrail_measure,
    extract_graph, get_gui, MEASURE_NAMES,
)
from dependency_engine import select_affected_rule_instances
from run_scalability_study import load_queries


def prepare(case, p0, p1):
    # Match ifc_case(): edit a copy of the baseline, retaining sibling IDs.
    spec = make_state(case, False, p0)
    model = ifcopenshell.open(str(p0))
    target = get_first(model, 'IfcRailing' if spec['target_rule'] in (11, 12, 13, 14) else 'IfcStairFlight')
    if spec['target_rule'] == 13 and spec['property'] == 'landing handrail height':
        set_landing_handrail_measure(model, target, spec['new_value'])
    else:
        set_element_measure(model, target, MEASURE_NAMES[spec['property']], spec['new_value'])
    model.write(str(p1))
    return spec


def read_graph(ui, path):
    g, components, _ = extract_graph(ui, path)
    return stable_graph(g, components, path)


def run_arm(arm, ui, p1, g0, baseline, queries, engine):
    start = perf_counter()
    g1 = read_graph(ui, p1)
    t_graph = perf_counter()
    selected = None
    if arm == 'selective':
        selected = {(x.rule_id, x.focus_node) for x in select_affected_rule_instances(g0, g1)
                    if x.rule_id in queries}
        selected |= inventory(g0, queries) ^ inventory(g1, queries)
    t_select = perf_counter()
    states = evaluate(g1, queries, selected, engine=engine)
    t_eval = perf_counter()
    report = states if arm == 'full' else reconstruct(baseline, selected, states)
    # Both arms return the same representation: ordered complete report rows.
    rows = state_rows(report)
    end = perf_counter()
    return report, rows, selected, {
        'total_s': end - start,
        'ifc_to_graph_s': t_graph - start,
        'selection_s': t_select - t_graph if arm == 'selective' else 0.0,
        'evaluation_s': t_eval - t_select,
        'report_s': end - t_eval,
    }


def median_iqr(xs):
    # Linear interpolation of quartiles, inclusive endpoints.
    xs = sorted(xs)
    def percentile(q):
        pos = (len(xs) - 1) * q
        i = int(pos)
        return xs[i] + (pos-i)*(xs[min(i+1, len(xs)-1)]-xs[i])
    return statistics.median(xs), percentile(.75)-percentile(.25)


def save(out, report):
    out.write_text(json.dumps(report, indent=2, allow_nan=False)+'\n', encoding='utf-8')
    for suffix, key, fields in [
        ('.csv', 'samples', ['case_id','engine','repetition','order','arm','total_s','ifc_to_graph_s','selection_s','evaluation_s','report_s','baseline_preparation_s','selected_count','required_count','report_pair_count','parity']),
        ('.summary.csv','summary',['case_id','engine','repetitions','full_median_s','full_iqr_s','selective_median_s','selective_iqr_s','full_to_selective_ratio','baseline_preparation_s','selected_count','required_count','report_pair_count','parity'])
    ]:
        with out.with_suffix(suffix).open('w',newline='',encoding='utf-8') as f:
            w=csv.DictWriter(f, fieldnames=fields)
            w.writeheader(); w.writerows(report[key])


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--cases',nargs='+',default=['M050'])
    p.add_argument('--repetitions',type=int,default=2)
    p.add_argument('--out',type=Path,required=True)
    args=p.parse_args()
    if not 1 <= args.repetitions <= 50: p.error('repetitions must be 1..50')
    if args.out.suffix.lower() != '.json': p.error('--out must end in .json')
    for path in [args.out,args.out.with_suffix('.csv'),args.out.with_suffix('.summary.csv')]:
        if path.exists(): p.error(f'Refusing to overwrite {path}')
    protocol=json.loads((ROOT/'data/protocols/mutation_cases_72.json').read_text(encoding='utf-8'))['cases']
    cases=[c for c in protocol if args.cases==['all'] or c['case_id'] in args.cases]
    if not cases or (args.cases!=['all'] and set(args.cases)!={c['case_id'] for c in cases}):
        p.error('Unknown case ID')
    queries=load_queries(); ui=get_gui()
    if set(queries)!=set(range(1,15)): raise RuntimeError('Expected rules 1..14')
    args.out.parent.mkdir(parents=True,exist_ok=True)
    inputs=[
        'src/'+name for name in ['run_integrated_component_benchmark.py','run_component_transition_study.py',
        'run_mutation_study.py','run_scalability_study.py','dependency_engine.py','semantic_checks.py',
        'ifc_extractor.py','rdf_mapper.py','compliance_gui.py','stair_ontology.ttl']
    ]+['data/fixtures/stair_mep_mutation_base.ifc','data/protocols/mutation_cases_72.json']
    report={
        'status':'IN_PROGRESS','timestamp_utc':datetime.now(timezone.utc).isoformat(),
        'scope':'Saved synthetic proposal IFC to complete in-memory component formula-state report; not GUI or regulatory certification.',
        'excluded':'Proposal file generation, baseline caching, initial module loading, exhaustive parity verification, serialization to disk, GUI, regulatory-profile and strict unit diagnostic integration.',
        'protocol':{'case_ids':[c['case_id'] for c in cases],'repetitions':args.repetitions,
                    'warmups_per_arm':1,'order':'alternate full/selective and selective/full; first order alternates by case index','engines':['sparql','shacl']},
        'environment':{'python':platform.python_version(),'platform':platform.platform(),'processor':platform.processor(),
                       'packages':{x:importlib.metadata.version(x) for x in ['ifcopenshell','rdflib','pyshacl','pytest']}},
        'git_head':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
        'git_status':subprocess.check_output(['git','status','--porcelain'],cwd=ROOT,text=True).splitlines(),
        'input_sha256':{x:hashlib.sha256((ROOT/x).read_bytes()).hexdigest() for x in inputs},
        'samples':[],'summary':[],'case_inputs':[], 'errors':[],
    }
    try:
        for i,case in enumerate(cases):
            cid=case['case_id']
            with tempfile.TemporaryDirectory(prefix='jcem_integrated_') as td:
                p0,p1=Path(td)/'before.ifc',Path(td)/'after.ifc'
                spec=prepare(case,p0,p1)
                report['case_inputs'].append({'case_id':cid,'parameters':spec,'before_sha256':hashlib.sha256(p0.read_bytes()).hexdigest(),'after_sha256':hashlib.sha256(p1.read_bytes()).hexdigest()})
                # Separate baseline preparation for each engine; not timed as proposal work.
                reference=None
                reference_baseline=None
                for engine in ('sparql','shacl'):
                    print(f'[{i+1}/{len(cases)}] {cid} {engine}',flush=True)
                    t=perf_counter(); g0=read_graph(ui,p0); baseline=evaluate(g0,queries,engine=engine); base_s=perf_counter()-t
                    if reference_baseline is None: reference_baseline=baseline
                    elif baseline!=reference_baseline: raise RuntimeError(f'{cid}: baseline engine disagreement')
                    # Each pair of executions has identical input bytes and a fresh proposal graph.
                    local=[]
                    for rep in range(args.repetitions+1):
                        order=('full','selective') if (i+rep)%2==0 else ('selective','full')
                        outcomes={arm:run_arm(arm,ui,p1,g0,baseline,queries,engine) for arm in order}
                        full,full_rows,_,_=outcomes['full']; rebuilt,rebuilt_rows,selected,_=outcomes['selective']
                        required=changed(baseline,full)
                        parity=(full==rebuilt and full_rows==rebuilt_rows and required<=selected)
                        if reference is None: reference=full
                        parity=parity and full==reference
                        # Keep measured samples even if a correctness gate fails.
                        if rep:
                            for arm in order:
                                timing=outcomes[arm][3]
                                row=dict(case_id=cid,engine=engine,repetition=rep,order='-then-'.join(order),arm=arm,
                                         **timing,baseline_preparation_s=base_s,selected_count=len(selected),required_count=len(required),
                                         report_pair_count=len(full),parity=parity)
                                local.append(row); report['samples'].append(row)
                        if not parity:
                            raise RuntimeError(f'{cid}/{engine}/rep={rep}: state-map or selector parity failure')
                        print(f'  {"warmup" if rep==0 else "rep "+str(rep)}: parity PASS',flush=True)
                    fm,fi=median_iqr([r['total_s'] for r in local if r['arm']=='full'])
                    sm,si=median_iqr([r['total_s'] for r in local if r['arm']=='selective'])
                    row=dict(case_id=cid,engine=engine,repetitions=args.repetitions,full_median_s=fm,full_iqr_s=fi,
                             selective_median_s=sm,selective_iqr_s=si,full_to_selective_ratio=fm/sm,
                             baseline_preparation_s=base_s,selected_count=len(selected),required_count=len(required),
                             report_pair_count=len(full),parity=True)
                    report['summary'].append(row)
                    print(f'  full={fm:.6f}s selective={sm:.6f}s ratio={fm/sm:.3f}x selected={len(selected)} required={len(required)}',flush=True)
                    save(args.out,report)
        report['status']='PASS'
    except Exception as exc:
        report['status']='FAIL'; report['errors'].append(repr(exc)); raise
    finally:
        save(args.out,report)
        print('Saved:',args.out,args.out.with_suffix('.csv'),args.out.with_suffix('.summary.csv'),flush=True)
        print('BENCHMARK STATUS:',report['status'],flush=True)

if __name__=='__main__': main()
