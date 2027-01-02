"""Synthetic contract checks: no provider, detector, scientific value or text repair."""
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
import json,socket
import pytest
from src.agent import scientific_review_agent as agent
from src.agent.fact_registry import FactRegistry
from src.agent.scientific_semantics import scientific_role
from src.agent.assessment_contract import role_coverage_issues,prepare_required_plan,required_coverage_issues,ROLE_GUIDANCE
from src.agent.reviewable_assessment import run_reviewable_agent
from src.agent.evaluation_capacity import TOHOKU_B4_FULL_SCOPE
from src.agent.scientific_evidence_tools import compact,object_schema

@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def deny(*a,**k):raise AssertionError('No network/provider')
    monkeypatch.setattr(socket.socket,'connect',deny);monkeypatch.setattr(socket,'create_connection',deny)
    import openai
    monkeypatch.setattr(openai.OpenAI,'__init__',deny)

def synthetic_pattern():
    data=dict(experiment='A',native_alignment=dict(inclusive_utc_hour_slots=48),
        peaks=dict(positive=dict(maximum_grid_points=[dict(latitude=1.,longitude=2.)])),
        source_verification=dict(nearest_epicentral_grid=dict(positive_counts=3.,latitude=4.,longitude=5.,distance_km=6.)))
    other=dict(experiment='A',peaks=dict(negative=dict(maximum_grid_points=[dict(native_observations=7,latitude=8.,longitude=9.)])))
    results={'R1':dict(ok=True,data=data,sources=[]),'R7':dict(ok=True,data=other,sources=[])}
    paths=[('R1','/data/native_alignment/inclusive_utc_hour_slots'),('R1','/data/peaks/positive/maximum_grid_points/0/latitude'),
        ('R1','/data/peaks/positive/maximum_grid_points/0/longitude'),('R1','/data/source_verification/nearest_epicentral_grid/positive_counts'),
        ('R7','/data/peaks/negative/maximum_grid_points/0/native_observations'),('R7','/data/peaks/negative/maximum_grid_points/0/latitude'),
        ('R7','/data/peaks/negative/maximum_grid_points/0/longitude'),('R1','/data/source_verification/nearest_epicentral_grid/latitude'),
        ('R1','/data/source_verification/nearest_epicentral_grid/longitude'),('R1','/data/source_verification/nearest_epicentral_grid/distance_km')]
    reg=FactRegistry(scientific_roles=True,maximum_results=12)
    for rid,result in results.items():reg.register_result(rid,result,tool_name='synthetic')
    ids=[reg.fact_id_for(r,p) for r,p in paths]
    p=agent._abstention('Synthetic review only.')
    p.update(citation_protocol='fact_registry_v1',observed_facts=[],observational_claims=[],follow_up_experiments=[],
        scientific_inferences=[dict(text='Saved metadata '+'; '.join('[['+f+']]' for f in ids[:7]),evidence=[dict(fact_id=ids[0])])],
        limitations=['Saved metadata '+'; '.join('[['+f+']]' for f in ids[7:])])
    return p,reg,results,ids,paths
def test_exact_ten_missing_role_pattern_rejected_and_diagnostic_matches():
    p,reg,results,ids,paths=synthetic_pattern();before=deepcopy(p);data=deepcopy(results)
    evidence=SimpleNamespace(mode='post_spatial',status={},case_config=None,polarity_aligned=True)
    with pytest.raises(agent.AssessmentValidationError) as exc:agent._check_assessment(p,results,evidence,reasoning_enabled=True,fact_registry=reg)
    assert len(exc.value.issues)==10 and {x['fact_id'] for x in exc.value.issues}==set(ids)
    assert role_coverage_issues(p,reg,results)==exc.value.issues
    assert p==before and results==data
def test_synthetic_declared_roles_pass_without_text_or_value_change():
    p,reg,results,ids,paths=synthetic_pattern();before=deepcopy(p);data=deepcopy(results)
    # Synthetic fixture only, not an amendment to a real Agent payload.
    p['observational_claims']=[dict(fact_id=fid,**scientific_role(pointer,results[rid]['data'])) for fid,(rid,pointer) in zip(ids,paths)]
    assert role_coverage_issues(p,reg,results)==[]
    agent._check_assessment(p,results,SimpleNamespace(mode='post_spatial',status={},case_config=None,polarity_aligned=True),reasoning_enabled=True,fact_registry=reg)
    assert {k:v for k,v in p.items() if k!='observational_claims'}=={k:v for k,v in before.items() if k!='observational_claims'} and results==data
def test_schema_instructs_all_roles_and_does_not_raise_limit():
    s=agent._submission_tool('post_spatial',citation_protocol='fact_registry_v1',semantic_claims=True)['parameters']['properties']['observational_claims']
    assert s['maxItems']==24 and 'limitations' in s['description'] and 'not a twelve-claim limit' in s['description']

class Evidence:
    mode='post_spatial';polarity_aligned=True;case_adapter=False;case_config=SimpleNamespace(case_id='tohoku_2011')
    epz_binding=None;reasoning_bindings={};bundle=None;case_binding=None;status={};sources={}
    def __init__(self,root):self.root=root;self.calls=[]
    def recheck(self):pass
    def tool_definitions(self):return [dict(type='function',name=n,parameters=object_schema({}),strict=True) for n in ('get_temporal_summary','get_historical_context','get_evidence_inventory')]
    def call(self,name,args):self.calls.append(name);return dict(ok=True,data=dict(case_id='SYNTHETIC_ONLY'),sources=[])
class Model:
    config=dict(provider='fake',live=False,history_bytes=524288,response_envelope_bytes=262144,max_retries=0)
    def __init__(self,calls):self.script=calls;self.requests=[]
    def respond(self,history,tools):
        self.requests.append(dict(history=deepcopy(history),tools=deepcopy(tools)))
        n=len(self.requests);name=self.script[n-1] if n<=len(self.script) else 'submit_assessment_draft'
        p=agent._abstention('Synthetic review only.');p.update(citation_protocol='fact_registry_v1',observed_facts=[],observational_claims=[],follow_up_experiments=[],exploratory_hypotheses=[])
        args=compact(p) if name=='submit_assessment_draft' else '{}'
        c=dict(name=name,arguments=args,call_id='SYNTHETIC_'+str(n))
        return dict(calls=[c],assistant_items=[dict(type='function_call',**c)],response_status='completed',usage=None)
PLAN=[dict(tool='get_temporal_summary',arguments={}),dict(tool='get_historical_context',arguments={})]
def test_complete_required_calls_accept_and_schema_guidance_reaches_controller(tmp_path):
    e=Evidence(tmp_path);m=Model([p['tool'] for p in PLAN])
    out=run_reviewable_agent(m,e,'Synthetic only',tmp_path/'out',max_requests=14,max_revisions=1,capacity_policy=TOHOKU_B4_FULL_SCOPE,required_evidence_plan=PLAN)
    assert out['status']=='ready_for_human_review' and out['evidence_coverage_issues']==[] and len(m.requests)==3
    assert ROLE_GUIDANCE in m.requests[0]['history'][0]['content']
def test_early_draft_cannot_claim_complete(tmp_path):
    e=Evidence(tmp_path);m=Model(['get_temporal_summary','submit_assessment_draft'])
    out=run_reviewable_agent(m,e,'Synthetic only',tmp_path/'out',max_revisions=1,capacity_policy=TOHOKU_B4_FULL_SCOPE,required_evidence_plan=PLAN)
    assert out['stop_reason']=='integrity_failure' and out['final_assessment_submissions']==0
    assert (tmp_path/'out/draft_00.arguments.txt').exists() and len(m.requests)==2
def test_required_slots_cannot_be_spent_on_optional_calls(tmp_path):
    e=Evidence(tmp_path);m=Model(['get_evidence_inventory']*11)
    out=run_reviewable_agent(m,e,'Synthetic only',tmp_path/'out',max_revisions=1,capacity_policy=TOHOKU_B4_FULL_SCOPE,required_evidence_plan=PLAN)
    assert len(e.calls)==10 and len(m.requests)==11 and out['stop_reason']=='required_evidence_budget_reserved'
def test_default_capacity_still_eight_ten(tmp_path):
    e=Evidence(tmp_path);e.polarity_aligned=False;m=Model(['get_evidence_inventory']*8)
    # Stop at the default retrieval boundary without a fabricated completion.
    m.script+=['get_evidence_inventory']
    out=run_reviewable_agent(m,e,'Synthetic only',tmp_path/'out')
    assert len(e.calls)==8 and out['budgets']['total_model_requests']==10 and out['stop_reason']=='tool_unavailable_in_phase'
def test_plan_requires_qualified_optin_and_no_duplicate_queries(tmp_path):
    e=Evidence(tmp_path)
    with pytest.raises(ValueError):run_reviewable_agent(Model([]),e,'Synthetic',tmp_path/'absent',required_evidence_plan=PLAN)
    with pytest.raises(ValueError):prepare_required_plan(PLAN+PLAN,e.tool_definitions(),12)

@pytest.mark.parametrize('damage',['none','failed','unregistered','wrong_query'])
def test_only_successful_registered_exact_queries_cover_required_view(tmp_path,damage):
    e=Evidence(tmp_path);result=dict(ok=True,data=dict(case_id='SYNTHETIC_ONLY'),sources=[])
    trace=[dict(calls=[dict(name=PLAN[0]['tool'],arguments='{}')],result=result)]
    results={'R1':result}
    if damage=='failed':result['ok']=False
    elif damage=='unregistered':results={}
    elif damage=='wrong_query':trace[0]['calls'][0]['arguments']='{"altered_selector":true}'
    before=deepcopy((trace,results))
    issues=required_coverage_issues(PLAN[:1],trace,results,e)
    assert bool(issues)==(damage!='none')
    assert (trace,results)==before

@pytest.mark.parametrize('case,mode,aligned',[
    ('afghanistan_2022','post_spatial',True),
    ('tohoku_2011','pre_spatial',False),
    ('tohoku_2011','post_spatial',False)])
def test_required_plan_rejects_cross_condition_or_wrong_polarity_before_client(tmp_path,case,mode,aligned):
    e=Evidence(tmp_path);e.case_config=SimpleNamespace(case_id=case);e.mode=mode;e.polarity_aligned=aligned
    model=Model([])
    with pytest.raises(ValueError):run_reviewable_agent(model,e,'Synthetic',tmp_path/'absent',max_revisions=1,
        capacity_policy=TOHOKU_B4_FULL_SCOPE,required_evidence_plan=PLAN)
    assert model.requests==[] and not (tmp_path/'absent').exists()

def test_only_nonselector_rationale_is_flexible():
    from src.agent.assessment_contract import query_key
    a=dict(experiment='A',reason='one');b=dict(experiment='A',reason='two')
    assert query_key('inspect_opposite_spatial_diagnostics',a)==query_key('inspect_opposite_spatial_diagnostics',b)
    b['experiment']='B'
    assert query_key('inspect_opposite_spatial_diagnostics',a)!=query_key('inspect_opposite_spatial_diagnostics',b)
