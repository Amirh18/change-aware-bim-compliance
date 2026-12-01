"""Read-only, unit-aware IFC-to-RDF formula checking; separate from historical GUI.

Only native stair flight attributes and named occurrence-level lengths/counts
are covered. No inference of physical units from magnitude or conversion ratio.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import platform
import sys
from collections import Counter
from importlib.metadata import version
from decimal import Decimal, InvalidOperation
from pathlib import Path
from rdflib import Graph, Literal
from rdflib.namespace import RDF, XSD
from semantic_checks import STAIR, classify_rule_contexts
from run_scalability_study import load_queries, build_shapes, run_shacl

PREFIX = {None:0, 'EXA':18,'PETA':15,'TERA':12,'GIGA':9,'MEGA':6,'KILO':3,
          'HECTO':2,'DECA':1,'DECI':-1,'CENTI':-2,'MILLI':-3,'MICRO':-6,
          'NANO':-9,'PICO':-12,'FEMTO':-15,'ATTO':-18}
LENGTH_TYPES={'IfcLengthMeasure','IfcPositiveLengthMeasure','IfcNonNegativeLengthMeasure'}
COUNT_TYPES={'IfcCountMeasure','IfcInteger','IfcNonNegativeInteger','IfcPositiveInteger'}
FIELDS={
 'rise': ('RiserHeight', {'riserheight'}, 'hasRiserHeight'),
 'tread': ('TreadLength', {'treadlength'}, 'hasTreadLength'),
 'nosing': (None, {'nosinglength','overlap','nosing'}, 'hasNosingLength'),
 'risers': ('NumberOfRisers', {'numberofrisers','numberofriser'}, 'hasNumberOfRisers'),
 'height': (None, {'height'}, 'hasRailingHeight'),
 'landing_height': (None, {'heightabovelandingwalkinglevel','landinghandrailheight'}, 'hasLandingHandrailHeight'),
}
ABS_TOL=Decimal('0.000001') # mm; source comparison only, not a rule tolerance

class UnitError(ValueError):
    pass

def number(v):
    v=getattr(v,'wrappedValue',v)
    if isinstance(v,bool) or not isinstance(v,(int,float,Decimal)):
        raise UnitError('Not a numeric IFC value')
    try:
        d=Decimal(str(v))
    except InvalidOperation as exc:
        raise UnitError('Invalid numeric value') from exc
    if not d.is_finite():
        raise UnitError('Nonfinite value')
    return d

def length_factor(unit, seen=()):
    """Return exact declared multiplier to mm; never interpret unit names alone."""
    if unit is None:
        raise UnitError('No length unit declared')
    ident=unit.id()
    if ident in seen or len(seen)>=16:
        raise UnitError('Cyclic or excessive conversion chain')
    if getattr(unit,'UnitType',None)!='LENGTHUNIT':
        raise UnitError('Unit is not LENGTHUNIT')
    if unit.is_a('IfcSIUnit'):
        prefix=getattr(unit,'Prefix',None)
        if unit.Name!='METRE' or prefix not in PREFIX:
            raise UnitError('Unsupported SI length unit')
        return Decimal(10)**(3+PREFIX[prefix])
    if unit.is_a('IfcConversionBasedUnitWithOffset'):
        raise UnitError('Offset units unsupported for lengths')
    if unit.is_a('IfcConversionBasedUnit'):
        dims=unit.Dimensions
        exponents=['LengthExponent','MassExponent','TimeExponent','ElectricCurrentExponent',
                   'ThermodynamicTemperatureExponent','AmountOfSubstanceExponent','LuminousIntensityExponent']
        if dims is None or tuple(getattr(dims,x,None) for x in exponents)!=(1,0,0,0,0,0,0):
            raise UnitError('Invalid length dimensional exponents')
        cf=unit.ConversionFactor
        if cf is None or cf.ValueComponent is None or cf.ValueComponent.is_a() not in LENGTH_TYPES:
            raise UnitError('Missing or nonlength conversion factor')
        factor=number(cf.ValueComponent)
        if factor<=0:
            raise UnitError('Nonpositive conversion factor')
        return factor*length_factor(cf.UnitComponent,seen+(ident,))
    raise UnitError('Unsupported length unit entity')

def project_unit(model):
    projects=model.by_type('IfcProject')
    if len(projects)!=1:
        return None,'Expected exactly one IfcProject'
    assignment=projects[0].UnitsInContext
    units=[u for u in (assignment.Units if assignment else ()) if getattr(u,'UnitType',None)=='LENGTHUNIT']
    if len(units)!=1:
        return None,'Expected exactly one project LENGTHUNIT'
    try:
        length_factor(units[0])
    except UnitError as e:
        return None,str(e)
    return units[0],None

def unit_label(u):
    if u is None: return None
    return {'step_id':u.id(),'entity':u.is_a(),'name':getattr(u,'Name',None),
            'prefix':getattr(u,'Prefix',None),'unit_type':getattr(u,'UnitType',None)}

def candidate(raw, source, unit, default, *, field, datatype=None, error=None):
    is_count=field=='risers'
    effective=unit if unit is not None else default
    row={'source':source,'raw':str(getattr(raw,'wrappedValue',raw)), 'datatype':datatype,
         'unit_origin':'DIMENSIONLESS_COUNT' if is_count else ('EXPLICIT' if unit is not None else 'PROJECT'),
         'unit':unit_label(unit if is_count else effective),'factor_to_mm':None,'normalized':None,'error':None}
    try:
        if error: raise UnitError(error)
        d=number(raw)
        if d<0: raise UnitError('Negative dimension/count')
        if is_count:
            if unit is not None or (datatype is not None and datatype not in COUNT_TYPES):
                raise UnitError('Unsupported count unit or datatype')
            if d!=d.to_integral_value(): raise UnitError('Nonintegral riser count')
            row['normalized']=str(int(d))
        else:
            if datatype is not None and datatype not in LENGTH_TYPES and not (datatype in {'IfcReal','IfcInteger'} and unit is not None):
                raise UnitError('Length datatype not established; untyped scalar requires explicit length unit')
            f=length_factor(effective)
            row['factor_to_mm']=str(f)
            row['normalized']=str(d*f)
    except (UnitError, InvalidOperation) as e:
        row['error']=str(e)
    return row

def resolve(candidates,field):
    out={'field':field,'unit':'count' if field=='risers' else 'mm','sources':candidates,
         'status':'MISSING','value':None,'reason':'No supported measurement supplied','ratio_hint':None}
    if not candidates: return out
    valid=[Decimal(c['normalized']) for c in candidates if c['error'] is None]
    if any(c['error'] for c in candidates):
        out.update(status='UNRESOLVED',reason='At least one supplied measurement cannot be interpreted safely')
    elif max(valid)-min(valid) > (0 if field=='risers' else ABS_TOL):
        out.update(status='CONFLICT',reason='Normalized sources disagree; no value chosen')
    else:
        # Do not silently round a borderline result; even tiny differences are
        # withheld if they cross any direct/combined-rule threshold. We use
        # exact agreement here rather than choose an arbitrary source.
        if max(valid)!=min(valid):
            out.update(status='CONFLICT',reason='Sources differ within comparison tolerance; exact agreement required for materialization')
        else:
            out.update(status='RESOLVED',value=str(valid[0]),reason='All supplied sources agree after declared-unit normalization')
    if len(valid)>1 and min(valid)>0 and max(valid)!=min(valid):
        ratio=max(valid)/min(valid)
        out['normalized_max_min_ratio']=str(ratio)
        if abs(ratio-Decimal('304.8'))<=Decimal('0.03048'):
            out['ratio_hint']='Approximate foot-to-mm factor; diagnostic only, never automatic correction'
    return out

def definitions(element):
    for rel in getattr(element,'IsDefinedBy',()) or ():
        if rel.is_a('IfcRelDefinesByProperties'):
            p=rel.RelatingPropertyDefinition
            if p is not None:
                yield p

def items(definition):
    if definition.is_a('IfcElementQuantity'):
        yield from definition.Quantities or ()
    elif definition.is_a('IfcPropertySet'):
        yield from definition.HasProperties or ()

def type_definitions(element):
    rels=list(getattr(element,'IsTypedBy',()) or ())+list(getattr(element,'IsDefinedBy',()) or ())
    for rel in rels:
        if rel.is_a('IfcRelDefinesByType'):
            yield from getattr(rel.RelatingType,'HasPropertySets',()) or ()

def measure(element,field,default):
    native,aliases,_=FIELDS[field]
    sources=[]
    if native and getattr(element,native,None) is not None:
        sources.append(candidate(getattr(element,native),f'#{element.id()}.{native}',None,default,field=field))
    for definition in definitions(element):
        for item in items(definition):
            if (getattr(item,'Name',None) or '').lower() not in aliases: continue
            origin=f'#{definition.id()} {definition.Name}.#{item.id()} {item.Name}'
            u=getattr(item,'Unit',None)
            if item.is_a('IfcQuantityLength') and field!='risers':
                sources.append(candidate(item.LengthValue,origin,u,default,field=field,datatype='IfcLengthMeasure'))
            elif item.is_a('IfcQuantityCount') and field=='risers':
                sources.append(candidate(item.CountValue,origin,u,default,field=field,datatype='IfcCountMeasure'))
            elif item.is_a('IfcPropertySingleValue'):
                raw=item.NominalValue
                sources.append(candidate(raw,origin,u,default,field=field,datatype=raw.is_a() if raw is not None else None))
            else:
                sources.append(candidate(None,origin,u,default,field=field,error='Unsupported measurement entity'))
    # No silent type-inheritance precedence: if a relevant type datum exists,
    # withhold pending a documented occurrence/type mapping.
    for definition in type_definitions(element):
        for item in items(definition):
            if (getattr(item,'Name',None) or '').lower() in aliases:
                sources.append(candidate(None,f'TYPE #{definition.id()} #{item.id()} {item.Name}',None,default,field=field,error='Type-level measurement precedence not implemented'))
    return resolve(sources,field)

def railing_kind(element, landing):
    text=' '.join(str(getattr(element,k,'') or '') for k in ('Name','ObjectType','PredefinedType')).lower()
    text=''.join(c for c in text if c.isalnum())
    # Landing-specific datum or label; never infer type from numeric height.
    if landing['sources'] or 'landinghandrail' in text: return 'LandingHandrail'
    if 'guard' in text and 'handrail' not in text: return 'Guardrail'
    if 'handrail' in text and 'guard' not in text: return 'Handrail'
    return 'Railing'

def normalize_model(model):
    default,unit_error=project_unit(model)
    graph=Graph().parse(Path(__file__).with_name('stair_ontology.ttl'),format='turtle')
    records=[]
    for stair in model.by_type('IfcStair'):
        graph.add((STAIR[f'Stair_{stair.id()}'],RDF.type,STAIR.Stair))
    for typ,fields in [('IfcStairFlight',('rise','tread','nosing','risers')),('IfcRailing',('height','landing_height'))]:
        for element in model.by_type(typ):
            measurements={key:measure(element,key,default) for key in fields}
            kind='StairFlight' if typ=='IfcStairFlight' else railing_kind(element,measurements['landing_height'])
            node=STAIR[f'{kind}_{element.id()}']
            graph.add((node,RDF.type,STAIR[kind]))
            for key,report in measurements.items():
                if report['status']!='RESOLVED': continue
                value=Decimal(report['value'])
                p=FIELDS[key][2]
                graph.add((node,STAIR[p],Literal(int(value),datatype=XSD.integer) if key=='risers' else Literal(value,datatype=XSD.decimal)))
                if key=='height' and kind in ('Guardrail','Handrail'):
                    graph.add((node,STAIR['has'+kind+'Height'],Literal(value,datatype=XSD.decimal)))
            if kind=='StairFlight':
                for rel in getattr(element,'Decomposes',()) or ():
                    if rel.is_a('IfcRelAggregates') and rel.RelatingObject.is_a('IfcStair'):
                        parent=STAIR[f'Stair_{rel.RelatingObject.id()}']
                        graph.add((node,STAIR.isPartOf,parent)); graph.add((parent,STAIR.hasFlight,node))
                h,n=measurements['rise'],measurements['risers']
                if h['status']==n['status']=='RESOLVED':
                    graph.add((node,STAIR.hasClimbHeight,Literal(Decimal(h['value'])*Decimal(n['value']),datatype=XSD.decimal)))
            records.append({'step_id':element.id(),'global_id':element.GlobalId,'ifc_type':typ,
                            'node':str(node),'kind':kind,'measurements':measurements})
    return graph,{'project_length_unit':unit_label(default),'project_unit_error':unit_error,
                  'project_factor_to_mm':str(length_factor(default)) if default is not None else None,
                  'measurements':records,'unclassified_railings':[r['node'] for r in records if r['kind']=='Railing']}

def evaluate_graph(graph,shacl=False):
    queries=load_queries(); sp={}; pre={}
    for rid,rule in queries.items():
        pre[rid]=classify_rule_contexts(graph,rid,rule['target'])
        sp[rid]={r[0] for r in graph.query(rule['query'])} if pre[rid]['eligible'] else set()
    # Target only prechecked eligible instances, not missing inputs or N/A targets.
    sh_pairs=None
    if shacl:
        sh_pairs, _, _ = run_shacl(graph,build_shapes(queries,{r:pre[r]['eligible'] for r in queries}))
        eligible_pairs={(rid,node) for rid,p in pre.items() for node in p['eligible']}
        if not sh_pairs <= eligible_pairs:
            raise RuntimeError('SHACL returned violations outside the eligible target set')
    rows=[]
    for rid,p in pre.items():
        for node in sorted(p['all_targets'],key=str):
            if node in p['missing']: status='INSUFFICIENT_INFORMATION'
            elif node in p['not_applicable']: status='NOT_APPLICABLE'
            else: status='FAIL' if node in sp[rid] else 'PASS'
            sh_status=('FAIL' if (rid,node) in sh_pairs else 'PASS') if shacl and node in p['eligible'] else status if shacl else None
            rows.append({'rule_id':rid,'node':str(node),'sparql':status,'shacl':sh_status})
    return {'rows':rows,'shacl_executed':shacl,'status_parity':all(x['sparql']==x['shacl'] for x in rows) if shacl else None}

def check_file(path,shacl=False):
    import ifcopenshell
    graph,report=normalize_model(ifcopenshell.open(str(path)))
    report.update(file_name=path.name,sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                  mode='UNIT_AWARE_FORMULA_DIAGNOSTIC_NOT_REGULATORY_CERTIFICATION',**evaluate_graph(graph,shacl))
    return graph,report

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--models',type=Path,nargs='+',required=True); p.add_argument('--out',type=Path,required=True)
    p.add_argument('--shacl',action='store_true')
    p.add_argument('--graph-out',type=Path,help='Optional single-model normalized RDF Turtle output')
    a=p.parse_args()
    if a.graph_out and (len(a.models)!=1 or a.graph_out.suffix.lower()!='.ttl' or a.graph_out.resolve() in {a.out.resolve(),*(x.resolve() for x in a.models)}):
        p.error('--graph-out requires one model and a separate .ttl path')
    if a.out.suffix.lower()!='.json' or a.out.resolve() in {x.resolve() for x in a.models}: p.error('Choose separate JSON output')
    reports=[]
    for path in a.models:
        print('Checking:',path.name,flush=True)
        graph,report=check_file(path,a.shacl); reports.append(report)
        counts=Counter(m['status'] for r in report['measurements'] for m in r['measurements'].values())
        print('  measurement statuses:',dict(counts),'SHACL parity:',report['status_parity'],flush=True)
        if a.graph_out:
            a.graph_out.parent.mkdir(parents=True,exist_ok=True)
            graph.serialize(destination=a.graph_out,format='turtle')
    a.out.parent.mkdir(parents=True,exist_ok=True)
    a.out.write_text(json.dumps({'python':sys.version,'platform':platform.platform(),'library_versions':{m:version(m) for m in (('rdflib','ifcopenshell','pyshacl') if a.shacl else ('rdflib','ifcopenshell'))},'models':reports},indent=2,allow_nan=False)+'\n',encoding='utf-8')
    print('Saved:',a.out)
    if a.shacl and not all(r['status_parity'] for r in reports): raise SystemExit(1)

if __name__=='__main__': main()
