"""Portable synthetic capacity and failure-preservation regressions; no real science."""
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
import json
import socket
import pytest
from src.agent.evaluation_capacity import resolve_capacity,TOHOKU_B4_FULL_SCOPE as POLICY
from src.agent.fact_registry import FactRegistry,FactReferenceError
from src.agent.scientific_review_agent import OpenAIModel,_abstention
from src.agent.scientific_evidence_tools import compact,object_schema
from src.agent.reviewable_assessment import run_reviewable_agent

@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def deny(*a,**k):raise AssertionError('No network/provider allowed')
    monkeypatch.setattr(socket,'create_connection',deny)
    monkeypatch.setattr(socket.socket,'connect',deny)
    import openai
    monkeypatch.setattr(openai.OpenAI,'__init__',deny)

class Evidence:
    mode='post_spatial';case_adapter=False;bundle=None;case_binding=None;epz_binding=None
    reasoning_bindings={};status={};sources={};polarity_aligned=True
    case_config=SimpleNamespace(case_id='tohoku_2011')
    def __init__(self,root,fault=None):self.root=root;self.calls=0;self.fault=fault
    def recheck(self):pass
    def tool_definitions(self):return [dict(type='function',name='get_temporal_summary',parameters=object_schema({}),strict=True)]
    def call(self,*args):
        self.calls+=1
        if self.calls==3 and self.fault:raise self.fault('PRIVATE_INERT_MESSAGE')
        return dict(ok=True,data=dict(case_id='SYNTHETIC_ONLY',counts=dict(positive=7)),sources=[])
class Item:
    def __init__(self,data):self.data=data
    def model_dump(self,**kw):return self.data
class Client:
    def __init__(self,retrievals=12,repair=False,overretrieve=False,aligned=True):
        self.responses=self;self.requests=[];self.retrievals=retrievals;self.repair=repair;self.overretrieve=overretrieve;self.aligned=aligned
    def create(self,**kw):
        self.requests.append(deepcopy(kw));n=len(self.requests)
        if n<=self.retrievals or self.overretrieve:
            name,args='get_temporal_summary','{}'
        else:
            views=[json.loads(m['output']) for m in kw['input'] if m.get('type')=='function_call_output']
            views=[v for v in views if 'fact_registry' in v]
            p=_abstention('Synthetic plumbing only.')
            p.update(citation_protocol='fact_registry_v1',exploratory_hypotheses=[],follow_up_experiments=[],observational_claims=[],
                observed_facts=[dict(fact_id=v['fact_registry']['prefix']+':'+v['fact_registry']['tree']['case_id']) for v in views])
            if not self.aligned:p.pop('observational_claims')
            if self.repair and n==self.retrievals+1:p.pop('exploratory_hypotheses')
            name,args='submit_assessment_draft',compact(p)
        return SimpleNamespace(output=[Item(dict(type='function_call',name=name,arguments=args,call_id='synthetic_'+str(n)))],
            id='synthetic_'+str(n),model='gpt-6-astra',usage=None,status='completed',incomplete_details=None)
def execute(tmp_path,*,fault=None,repair=False,aligned=True,overretrieve=False):
    e=Evidence(tmp_path,fault);e.polarity_aligned=aligned
    c=Client(12 if aligned else 8,repair,overretrieve,aligned)
    m=OpenAIModel('gpt-6-astra',profile='astra-high',request_timeout_seconds=600,client=c)
    dest=tmp_path/'synthetic_run'
    out=run_reviewable_agent(m,e,'Synthetic interface test only.',dest,max_revisions=1,
        capacity_policy=POLICY if aligned else None)
    return out,e,c,dest

def test_default_and_optin():
    e=Evidence(Path('.'))
    assert resolve_capacity(None,e)==(8,10,8)
    assert resolve_capacity(POLICY,e)==(12,14,12)
@pytest.mark.parametrize('field,value',[('mode','pre_spatial'),('polarity_aligned',False),
    ('case_config',SimpleNamespace(case_id='afghanistan_2022'))])
def test_wrong_binding(field,value):
    e=Evidence(Path('.'));setattr(e,field,value)
    assert resolve_capacity(None,e)==(8,10,8)
    with pytest.raises(ValueError):resolve_capacity(POLICY,e)
def test_unknown_policy():
    with pytest.raises(ValueError):resolve_capacity('unknown',Evidence(Path('.')))
def test_registry_bounds_identity_and_digest():
    reg=FactRegistry(maximum_results=12);results={}
    for j in range(1,13):
        rid='R'+str(j);results[rid]=dict(ok=True,data=dict(value=j),sources=[])
        reg.register_result(rid,results[rid],tool_name='synthetic')
        fid=reg.fact_id_for(rid,'/data/value');assert reg.resolve(fid,results)['value']==j
    with pytest.raises(FactReferenceError):reg.register_result('R13',results['R1'],tool_name='synthetic')
    with pytest.raises(FactReferenceError):reg.register_result('R12',results['R1'],tool_name='synthetic')
    with pytest.raises(FactReferenceError):reg.resolve('R12:fabricated:ZZ',results)
    results['R10']['data']['value']=99
    with pytest.raises(FactReferenceError):reg.resolve(reg.fact_id_for('R10','/data/value'),results)
    with pytest.raises(FactReferenceError):FactRegistry().register_result('R9',results['R1'],tool_name='synthetic')
@pytest.mark.parametrize('repair,expected',[(False,13),(True,14)])
def test_full_synthetic_flow(tmp_path,repair,expected):
    out,e,c,dest=execute(tmp_path,repair=repair)
    assert out['status']=='ready_for_human_review',out['unresolved_issues']
    assert len(c.requests)==expected and e.calls==12 and out['final_assessment_submissions']==1
    assert len(out['drafts'])==(2 if repair else 1)
    assert not out['scientific_approval'] and not out['execution_eligible']
    state=json.loads((dest/'draft_state.json').read_text());assert set(state['results'])=={'R'+str(j) for j in range(1,13)}
    trace=json.loads((dest/'agent_trace.json').read_text());assert [r['turn'] for r in trace[:12]]==list(range(1,13))
def test_default_flow(tmp_path):
    out,e,c,dest=execute(tmp_path,aligned=False)
    assert out['status']=='ready_for_human_review' and e.calls==8 and len(c.requests)==9
    assert out['budgets']['total_model_requests']==10
def test_no_fifteenth_request_after_two_invalid_drafts(tmp_path,monkeypatch):
    original=Client.create
    def invalid(self,**kwargs):
        response=original(self,**kwargs)
        if len(self.requests)>12:
            p=json.loads(response.output[0].data['arguments']);p.pop('exploratory_hypotheses',None)
            response.output[0].data['arguments']=compact(p)
        return response
    monkeypatch.setattr(Client,'create',invalid)
    out,e,c,dest=execute(tmp_path,repair=True)
    assert len(c.requests)==14 and e.calls==12 and out['final_assessment_submissions']==0
    assert out['stop_reason']=='revision_budget_exhausted'
def test_no_thirteenth_retrieval(tmp_path):
    out,e,c,dest=execute(tmp_path,overretrieve=True)
    assert e.calls==12 and len(c.requests)==13 and out['stop_reason']=='tool_unavailable_in_phase'
@pytest.mark.parametrize('settings',[dict(max_requests=15),dict(max_revisions=2),dict(max_revisions=0),
    dict(resume_from='synthetic_missing'),dict(recover_no_draft=True)])
def test_invalid_limits_before_model(tmp_path,settings):
    args=dict(max_requests=14,max_revisions=1,capacity_policy=POLICY);args.update(settings)
    with pytest.raises(ValueError):run_reviewable_agent(SimpleNamespace(),Evidence(tmp_path),'Synthetic',tmp_path/'absent',**args)
    assert not (tmp_path/'absent').exists()
@pytest.mark.parametrize('registry_failure',[False,True])
def test_failure_preserves_prior_state(tmp_path,monkeypatch,registry_failure):
    if registry_failure:
        original=FactRegistry.register_result
        def fail(self,rid,*a,**k):
            if rid=='R3':raise RuntimeError('PRIVATE_INERT_MESSAGE')
            return original(self,rid,*a,**k)
        monkeypatch.setattr(FactRegistry,'register_result',fail)
    out,e,c,dest=execute(tmp_path,fault=None if registry_failure else RuntimeError)
    reason='fact_registry_error' if registry_failure else 'tool_execution_error'
    assert out['stop_reason']==reason and len(c.requests)==e.calls==3
    assert out['model_requests']==out['evidence_retrieval_attempts']==3 and out['final_assessment_submissions']==0
    state=json.loads((dest/'draft_state.json').read_text());trace=json.loads((dest/'agent_trace.json').read_text())
    assert set(state['results'])==set(state['catalogs'])=={'R1','R2'}
    assert len(trace)==3 and trace[-1]['tool_failure']['code']==reason and 'result' not in trace[-1]
    assert not out['scientific_approval'] and not out['execution_eligible']
    assert json.loads((dest/'run_record.json').read_text())['stop_reason']==reason
    assert 'PRIVATE_INERT_MESSAGE' not in ''.join(p.read_text() for p in dest.iterdir())
    from src.agent.replay_view import load_replay
    assert len(load_replay(dest).trace)==3
@pytest.mark.parametrize('error',[PermissionError,KeyboardInterrupt,SystemExit])
def test_authority_and_interrupts_propagate(tmp_path,error):
    with pytest.raises(error):execute(tmp_path,fault=error)
def test_serialization_failure_propagates_and_keeps_draft(tmp_path,monkeypatch):
    original=Path.open
    def fail(self,*a,**kw):
        if self.name=='scientific_assessment.json' and a and a[0]=='x':raise OSError('INERT_STORAGE_FAILURE')
        return original(self,*a,**kw)
    monkeypatch.setattr(Path,'open',fail)
    with pytest.raises(OSError):execute(tmp_path,repair=True)
    d=tmp_path/'synthetic_run'
    assert (d/'agent_trace.json').exists() and (d/'draft_00.arguments.txt').exists() and (d/'draft_00.validation.json').exists()
    before=(d/'draft_00.arguments.txt').read_bytes()
    with pytest.raises(FileExistsError):execute(tmp_path)
    assert (d/'draft_00.arguments.txt').read_bytes()==before
