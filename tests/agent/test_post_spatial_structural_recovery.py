"""Synthetic reproduction of host-grown Fact-ID citation overflow; offline only."""
from copy import deepcopy
from types import SimpleNamespace
import socket

import pytest

from src.agent import scientific_review_agent as agent
from src.agent.fact_registry import FactRegistry,PROTOCOL


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def forbidden(*a,**k):raise AssertionError('Live transport is forbidden')
    monkeypatch.setattr(agent.OpenAIModel,'__init__',forbidden)
    monkeypatch.setattr(socket,'create_connection',forbidden)
    monkeypatch.setattr(socket.socket,'connect',forbidden)


def setup():
    result=dict(ok=True,data={f'f{i:02d}':i for i in range(17)},sources=[])
    registry=FactRegistry();registry.register_result('R1',result,tool_name='synthetic_values')
    def ref(i):return dict(fact_id=registry.fact_id_for('R1',f'/data/f{i:02d}'))
    def token(i):return '[['+ref(i)['fact_id']+']]'
    p=agent._abstention('Scientific review remains pending.')
    p.update(citation_protocol=PROTOCOL,observed_facts=[ref(0)])
    p['recommendation'].update(action='request_external_evidence',evidence=[ref(0)])
    p['scientific_inferences']=[dict(text='Saved observations require review.',evidence=[ref(0)]),
        dict(text='Values '+', '.join(token(i) for i in range(13))+'.',evidence=[ref(i) for i in [0,1,2,3,13,14,15]])]
    return registry,{'R1':result},p,ref


def context():return SimpleNamespace(mode='post_spatial',case_config=None,status={})


def test_exact_seven_explicit_plus_thirteen_tokens_no_longer_grows_to_sixteen(monkeypatch):
    registry,results,p,ref=setup()
    schema=agent._submission_tool('post_spatial',citation_protocol=PROTOCOL)['parameters']
    agent._schema(p,schema)
    normalized,audit=registry.normalize(p,results)
    assert len(normalized['scientific_inferences'][1]['evidence'])==7
    assert len(audit['numerical_bindings']['/scientific_inferences/1/text'])==13
    old=deepcopy(normalized)
    for b in audit['numerical_bindings']['/scientific_inferences/1/text']:
        r=dict(result_id=b['result_id'],pointer=b['pointer'])
        if r not in old['scientific_inferences'][1]['evidence']:old['scientific_inferences'][1]['evidence'].append(r)
    assert len(old['scientific_inferences'][1]['evidence'])==16
    issues=agent.assessment_structure_issues(old,agent._submission_tool('post_spatial')['parameters'])
    assert issues==[dict(code='invalid_assessment_structure',assessment_location='/scientific_inferences/1/evidence',keyword='maxItems',expected=12,actual=16)]
    observed=[];real_check=agent._framework_claim_issue
    def record(text,refs,*args):
        if text.startswith('Values'):observed.append(len(refs))
        return real_check(text,refs,*args)
    monkeypatch.setattr(agent,'_framework_claim_issue',record)
    checked,flags=agent._check_assessment(p,results,context(),fact_registry=registry)
    assert flags==[] and observed==[16]
    assert len(checked['scientific_inferences'][1]['evidence'])==7
    assert len(checked['fact_resolution']['selected_facts'])==16


@pytest.mark.parametrize('field',['scientific_inferences','recommendation'])
def test_twelve_reference_wire_cap_stays_strict(field):
    registry,results,p,ref=setup()
    target=p['scientific_inferences'][1] if field=='scientific_inferences' else p['recommendation']
    target['evidence']=[ref(i) for i in range(13)]
    with pytest.raises(agent.AssessmentStructureError) as e:agent._check_assessment(p,results,context(),fact_registry=registry)
    assert any(i['keyword']=='maxItems' and i['expected']==12 and i['actual']==13 for i in e.value.issues)


def test_diagnostics_report_all_independent_defects_and_supported_action():
    registry,results,p,ref=setup()
    schema=agent._submission_tool('post_spatial',citation_protocol=PROTOCOL)['parameters']
    assert 'request_external_evidence' in schema['properties']['recommendation']['properties']['action']['enum']
    p['recommendation']['action']='unsupported_action'
    p['observed_facts'][0]['pointer']='/invented'
    del p['limitations']
    p['unknown_field']=True
    issues=agent.assessment_structure_issues(p,schema)
    paths={i['assessment_location'] for i in issues}
    assert paths=={'/recommendation/action','/observed_facts/0/pointer','/limitations','/unknown_field'}
    assert len(issues)==4


@pytest.mark.parametrize('kind',['unknown_token','unbound_number','raw_pointer','wrong_scalar'])
def test_normalization_fix_cannot_bypass_source_and_narrative_validation(kind):
    registry,results,p,ref=setup()
    if kind=='unknown_token':p['scientific_inferences'][1]['text']='Unknown [[R8:invented:01]].'
    if kind=='unbound_number':p['scientific_inferences'][1]['text']='Invented total 999.'
    if kind=='raw_pointer':p['observed_facts'][0]['pointer']='/data/f00'
    if kind=='wrong_scalar':results['R1']['data']['f00']=999
    with pytest.raises((agent.AssessmentValidationError,agent.AssessmentStructureError)):
        agent._check_assessment(p,results,context(),fact_registry=registry)


def test_coverage_limitation_is_not_causal_proof_and_later_claims_still_fail():
    text='This overlaps some early positive temporal observations, but not all persistence and does not establish a storm mechanism.'
    assert not agent._causal_language_requires_review(text)
    assert agent._causal_language_requires_review(text+' The evidence proves unique causality.')
    assert agent._causal_language_requires_review('It is not true that '+text)


class EmptyEvidence:
    mode='post_spatial';case_adapter=False;bundle=None;case_config=None;status={};sources={};reasoning_bindings={}
    def tool_definitions(self):return[]
    def recheck(self):pass


def test_structural_feedback_has_field_location_is_bounded_and_never_retries():
    p=agent._abstention('Synthetic rejection only.');p['citation_protocol']=PROTOCOL
    p['X'*3000]=True
    scripted=[[dict(name='submit_assessment',arguments=agent.compact(p),call_id='one')]]
    run=agent.run_agent(agent.FakeModel(scripted),EmptyEvidence(),'Reject malformed structure.',citation_protocol=PROTOCOL)
    assert len(run['trace'])==1 and run['status']=='rejected_assessment'
    err=run['trace'][0]['calls'][0]['result']['error']
    assert err['code']=='invalid_assessment_structure' and err['assessment_location'].startswith('/X')
    assert err['locations_truncated'] and not err['resubmission_allowed']
    assert len(agent.compact(err).encode())<=agent.MAX_VALIDATION_FEEDBACK_BYTES


def test_effective_framework_support_includes_checked_token_sources():
    results={
        'R1':dict(ok=True,data=dict(counts={},analysis={},checked=True),sources=[]),
        'R2':dict(ok=True,data=dict(population_baseline={},anchors=[],checked=True),sources=[]),
        'R3':dict(ok=True,data=dict(peaks={},experiment='A',checked=True),sources=[]),
        'R4':dict(ok=True,data=dict(experiments={},record_type='case_epz_diagnostic',checked=True),sources=[])}
    registry=FactRegistry()
    for rid,result in results.items():registry.register_result(rid,result,tool_name='synthetic_'+rid)
    ids={rid:registry.fact_id_for(rid,'/data/checked') for rid in results}
    p=agent._abstention('Synthetic criteria support check only.')
    p.update(citation_protocol=PROTOCOL,observed_facts=[dict(fact_id=ids['R1'])],
        scientific_inferences=[dict(text='A PEIA has been identified according to the published framework. Checked statuses: '+', '.join('[['+ids[r]+']]' for r in results)+'.',
            evidence=[dict(fact_id=ids['R1'])])])
    tools=SimpleNamespace(mode='post_spatial',case_config=None,status=dict(spatial='validated_snapshot',epz_diagnostic='validated_snapshot'))
    agent._check_assessment(p,results,tools,fact_registry=registry)
    p['scientific_inferences'][0]['text']='A PEIA has been identified according to the published framework.'
    checked,flags=agent._check_assessment(p,results,tools,fact_registry=registry)
    assert not flags and checked['scientific_review_issues'][0]['advisory']
