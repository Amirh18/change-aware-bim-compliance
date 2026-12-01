"""Pure unit tests plus actual on-disk IFC/SHACL integration checks.
Integration tests require the pinned dependencies; skipped only in development.
"""
from pathlib import Path
import sys
from decimal import Decimal as D
import pytest
from rdflib import Graph, Literal
from rdflib.namespace import RDF, XSD
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from ifc_unit_check import (length_factor, candidate, resolve, normalize_model, evaluate_graph, check_file, UnitError)
from semantic_checks import STAIR

class Entity:
    def __init__(self,kind,ident=1,**attrs): self.kind=kind; self.ident=ident; self.__dict__.update(attrs)
    def id(self): return self.ident
    def is_a(self,kind=None): return self.kind if kind is None else self.kind==kind

def si(prefix=None,ident=1): return Entity('IfcSIUnit',ident,UnitType='LENGTHUNIT',Name='METRE',Prefix=prefix)
def conversion(value,base,ident=2):
    dims=Entity('IfcDimensionalExponents',LengthExponent=1,MassExponent=0,TimeExponent=0,ElectricCurrentExponent=0,ThermodynamicTemperatureExponent=0,AmountOfSubstanceExponent=0,LuminousIntensityExponent=0)
    cf=Entity('IfcMeasureWithUnit',ValueComponent=Entity('IfcLengthMeasure',wrappedValue=value),UnitComponent=base)
    return Entity('IfcConversionBasedUnit',ident,UnitType='LENGTHUNIT',Name='conversion',Dimensions=dims,ConversionFactor=cf)

@pytest.mark.parametrize('unit,expected',[(si('MILLI'),D(1)),(si('CENTI'),D(10)),(si(),D(1000)),(conversion(.3048,si()),D('304.8')),(conversion(.0254,si()),D('25.4'))])
def test_factors(unit,expected): assert length_factor(unit)==expected

def test_explicit_override_and_native_agree():
    a=candidate(152.4,'native',None,si('MILLI'),field='rise')
    b=candidate(.5,'pset',conversion(.3048,si()),si('MILLI'),field='rise',datatype='IfcLengthMeasure')
    r=resolve([a,b],'rise'); assert r['status']=='RESOLVED' and D(r['value'])==D('152.4') and b['unit_origin']=='EXPLICIT'

def test_304_8_conflict_does_not_infer_unit():
    r=resolve([candidate(v,'source',None,si('MILLI'),field='rise') for v in [.5,152.4]],'rise')
    assert r['status']=='CONFLICT' and r['value'] is None and D(r['normalized_max_min_ratio'])==D('304.8') and r['ratio_hint']

def test_missing_or_invalid_unit_never_falls_back():
    area=Entity('IfcSIUnit',2,UnitType='AREAUNIT',Name='SQUARE_METRE',Prefix=None)
    for c in [candidate(1,'x',None,None,field='rise'),candidate(1,'x',area,si('MILLI'),field='rise')]:
        assert resolve([c],'rise')['status']=='UNRESOLVED'
    assert resolve([candidate(1,'x',si('MILLI'),None,field='rise')],'rise')['status']=='RESOLVED'

def test_count_not_scaled_and_not_rounded():
    assert resolve([candidate(16,'x',None,si(),field='risers')],'risers')['value']=='16'
    assert resolve([candidate(16.5,'x',None,si(),field='risers')],'risers')['status']=='UNRESOLVED'

def test_untyped_property_requires_explicit_length_unit():
    assert candidate(1,'x',None,si(),field='rise',datatype='IfcReal')['error']
    assert not candidate(1,'x',si(),None,field='rise',datatype='IfcReal')['error']

def test_no_rounding_near_threshold():
    r=resolve([candidate(v,'x',None,si('MILLI'),field='height') for v in [1099.9999999,1100]],'height')
    assert r['status']=='CONFLICT' and r['value'] is None

def test_invalid_conversion_and_cycle():
    for value in [0,-1]:
        with pytest.raises(UnitError): length_factor(conversion(value,si()))
    u=conversion(1,si()); u.ConversionFactor.UnitComponent=u
    with pytest.raises(UnitError): length_factor(u)

def test_invalid_numeric_and_datatype():
    for v in [True,float('nan'),float('inf'),-1,'42']:
        assert candidate(v,'x',None,si(),field='rise')['error']
    assert candidate(1,'x',si(),None,field='rise',datatype='IfcAreaMeasure')['error']

def test_missing_measurement_propagates_through_real_sparql():
    g=Graph().parse(ROOT/'src/stair_ontology.ttl'); f=STAIR.StairFlight_9; s=STAIR.Stair_8
    for triple in [(f,RDF.type,STAIR.StairFlight),(s,RDF.type,STAIR.Stair),(f,STAIR.isPartOf,s),(s,STAIR.hasFlight,f),(f,STAIR.hasNumberOfRisers,Literal(16)),(f,STAIR.hasTreadLength,Literal(D('304.8'),datatype=XSD.decimal))]: g.add(triple)
    rows={r['rule_id']:r['sparql'] for r in evaluate_graph(g)['rows']}
    assert all(rows[r]=='INSUFFICIENT_INFORMATION' for r in [1,3,5,9]); assert rows[2]=='PASS' and rows[6]=='PASS' and rows[10]=='NOT_APPLICABLE'


def test_model_normalization_withholds_conflicted_native_and_pset_datum():
    mm=si('MILLI'); stair=Entity('IfcStair',8,GlobalId='stair')
    q=Entity('IfcQuantityLength',12,Name='RiserHeight',LengthValue=152.4,Unit=None)
    t=Entity('IfcQuantityLength',13,Name='TreadLength',LengthValue=304.8,Unit=None)
    qset=Entity('IfcElementQuantity',16,Name='BaseQuantities',Quantities=[q,t])
    relation=Entity('IfcRelDefinesByProperties',17,RelatingPropertyDefinition=qset)
    parent=Entity('IfcRelAggregates',10,RelatingObject=stair)
    f=Entity('IfcStairFlight',9,GlobalId='flight',RiserHeight=.5,TreadLength=304.8,NumberOfRisers=16,IsDefinedBy=[relation],Decomposes=[parent])
    project=Entity('IfcProject',1,UnitsInContext=Entity('IfcUnitAssignment',45,Units=[mm]))
    class Model:
        def by_type(self,typ): return {'IfcProject':[project],'IfcStair':[stair],'IfcStairFlight':[f],'IfcRailing':[]}[typ]
    g,r=normalize_model(Model()); m=r['measurements'][0]['measurements']
    assert m['rise']['status']=='CONFLICT' and m['rise']['ratio_hint']
    assert not list(g.objects(STAIR.StairFlight_9,STAIR.hasRiserHeight))
    assert not list(g.objects(STAIR.StairFlight_9,STAIR.hasClimbHeight))
    assert (STAIR.Stair_8,STAIR.hasFlight,STAIR.StairFlight_9) in g
    status={r['rule_id']:r['sparql'] for r in evaluate_graph(g)['rows']}
    assert status[1]==status[9]=='INSUFFICIENT_INFORMATION' and status[2]=='PASS'

DEMO=ROOT/'data/unit_demo'
CASES={**{f'equivalent_{u}':('RESOLVED','PASS','PASS') for u in ['mm','cm','m','foot','inch']},
       'explicit_override':('RESOLVED','PASS','PASS'), 'conflict_304_8':('CONFLICT','INSUFFICIENT_INFORMATION','PASS'),
       'missing_unit':('UNRESOLVED','INSUFFICIENT_INFORMATION','INSUFFICIENT_INFORMATION'),
       'duplicate_unit':('UNRESOLVED','INSUFFICIENT_INFORMATION','INSUFFICIENT_INFORMATION'),
       'invalid_override':('UNRESOLVED','INSUFFICIENT_INFORMATION','PASS'),
       'fractional_count':('RESOLVED','PASS','PASS'), 'landing':('RESOLVED','PASS',None),
       'boundary_1099_m':('RESOLVED','PASS','FAIL'),'boundary_1100_m':('RESOLVED','PASS','PASS')}
@pytest.mark.parametrize('name',sorted(CASES))
def test_actual_ifc_fixture_and_shacl(name):
    pytest.importorskip('ifcopenshell'); pytest.importorskip('pyshacl')
    graph,report=check_file(DEMO/f'{name}.ifc',True)
    assert report['status_parity'] is True
    flight=next(r for r in report['measurements'] if r['kind']=='StairFlight'); m=flight['measurements']
    rs,r1,r11=CASES[name]; assert m['rise']['status']==rs
    rows={r['rule_id']:r['sparql'] for r in report['rows']}
    assert rows[1]==r1 and rows.get(11)==r11
    if name.startswith('equivalent_') or name=='explicit_override':
        assert [D(m[k]['value']) for k in ('rise','tread','nosing','risers')]==[D('152.4'),D('304.8'),D('38.1'),D(16)]
        assert rows[2]==rows[3]==rows[4]==rows[9]=='PASS'
    if name=='explicit_override': assert len(m['rise']['sources'])==3 and sum(s['unit_origin']=='EXPLICIT' for s in m['rise']['sources'])==2
    if name=='conflict_304_8': assert m['rise']['ratio_hint'] and not list(graph.objects(STAIR.StairFlight_9,STAIR.hasRiserHeight)) and rows[9]=='INSUFFICIENT_INFORMATION'
    if name=='fractional_count': assert rows[6]==rows[9]=='INSUFFICIENT_INFORMATION'
    if name=='landing': assert rows[13]=='PASS' and 12 not in rows and 14 not in rows
