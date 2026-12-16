"""Frozen synthetic fixture and guards; every provider response is fabricated."""
import json
import socket
from copy import deepcopy
import pytest
from src.agent import synthetic_pilot as pilot
from src.agent.scientific_review_agent import _abstention


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def forbidden(*a,**k):raise AssertionError('No network/inference permitted')
    monkeypatch.setattr(socket,'create_connection',forbidden)
    monkeypatch.setattr(socket.socket,'connect',forbidden)


def draft(history):
    p=_abstention('Synthetic evidence is insufficient; human review is required.')
    p.update(citation_protocol='fact_registry_v1',follow_up_experiments=[],exploratory_hypotheses=[])
    views=[json.loads(x['output']) for x in history if x.get('type')=='function_call_output' and 'fact_registry' in x['output']]
    if views:
        v=views[0];fid=v['fact_registry']['prefix']+':'+v['fact_registry']['tree']['counts'][1]['positive']
        p['observed_facts']=[dict(fact_id=fid)]
        p['scientific_inferences']=[dict(text='Fabricated count [['+fid+']].',evidence=[dict(fact_id=fid)])]
    return p


def run(tmp_path,actions):
    requests=[]
    def transport(endpoint,body,timeout,cap):
        requests.append(json.loads(body));action=actions[len(requests)-1]
        if type(action) is bytes:return action
        name,payload=action if type(action) is tuple else ('submit_assessment_draft',action)
        if callable(payload):payload=payload(requests[-1])
        return json.dumps(dict(model='qwen3:14b',done=True,done_reason='stop',message=dict(role='assistant',content='',
            tool_calls=[dict(id='pilot_'+str(len(requests)),function=dict(index=0,name=name,arguments=payload))]))).encode()
    return pilot.run_pilot(tmp_path/'out',transport=transport,model_digest='sha256:'+'b'*64,runtime_version='0.40.22'),requests


def payload(request):
    # Convert tool messages to canonical outputs just for constructing fake drafts.
    return draft([dict(type='function_call_output',output=m['content']) for m in request['messages'] if m['role']=='tool'])


def invalid(request):
    p=payload(request);p.pop('limitations');return p


def test_fixture_frozen_and_independently_published():
    fixture,pin=pilot.validate_fixture()
    assert pin['fixture_bytes']==2033 and pin['fixture_sha256']==pilot.FIXTURE_SHA256
    assert set(fixture['tools'])=={t['name'] for t in pilot.definitions('pre_spatial')}
    assert max(e['view_bytes'] for e in pin['examples'].values())==490


def test_changed_fixture_rejected(tmp_path):
    path=tmp_path/'fixture.json';path.write_bytes(pilot.FIXTURE.read_bytes()+b' ')
    with pytest.raises(pilot.PilotStop,match='fixture_hash_mismatch'):pilot.validate_fixture(path)


def test_two_retrievals_and_one_revision(tmp_path):
    r,requests=run(tmp_path,[('get_temporal_summary',{}),('get_historical_context',{}),invalid,payload])
    assert r['stop_reason']=='validated' and r['requests']==4 and r['retrievals']==2 and r['draft_calls']==2
    assert r['outcome']['status']=='ready_for_human_review'
    assert not r['outcome']['scientific_approval'] and not r['outcome']['execution_eligible']
    assert r['model']['provider']=='ollama' and r['model']['live'] is False
    assert r['model']['identity_status']['independently_verified'] is False
    assert r['model']['sampling_configuration']['effective_values'] is None
    assert len(requests[0]['tools'])==6  # five complete evidence definitions plus draft
    assert requests[-1]['tools'][0]['function']['name']=='submit_assessment_draft'
    assert all(x['admission_units']<=40960 for x in r['audit'])


@pytest.mark.parametrize('actions,reason,retrievals',[
    ([('get_temporal_summary',{})]*3,'retrieval_limit',2),
    ([('run_framework_d',{})],'adapter_invalid_native_function',0),
    ([('inspect_anomaly_interval',dict(start_utc='wrong',end_utc='wrong'))],'unavailable_synthetic_arguments',0),
    ([b'{'],'adapter_transport_or_protocol_error',0),
    ([json.dumps(dict(model='qwen3:14b',done=False,done_reason='length')).encode()],'adapter_invalid_completion',0),
    ([invalid,invalid],'revision_budget_exhausted',0),
])
def test_stop_policies(tmp_path,actions,reason,retrievals):
    r,requests=run(tmp_path,actions)
    assert r['stop_reason']==reason and r['retrievals']==retrievals
    assert not r['scientific_approval'] and not r['execution_eligible']
    assert len(requests)<=len(actions)


def test_insufficient_evidence_abstention_without_retrieval(tmp_path):
    r,_=run(tmp_path,[payload]);assert r['stop_reason']=='validated' and r['retrievals']==0
    assert r['outcome']['assessment']['recommendation']['action']=='abstain'


@pytest.mark.parametrize('limit,value,reason',[
    ('raw_result_bytes',100,'raw_result_limit'),('cumulative_raw_result_bytes',100,'cumulative_raw_result_limit'),
    ('view_bytes',100,'view_limit'),('cumulative_view_bytes',100,'cumulative_view_limit'),
    ('history_bytes',100,'history_limit'),('draft_bytes',100,'draft_limit'),
    ('feedback_bytes',100,'feedback_limit'),('request_bytes',1024,'request_size_limit')])
def test_size_guards(tmp_path,monkeypatch,limit,value,reason):
    # Validate frozen input before reducing a runtime ceiling to test its guard.
    fixture,pin=pilot.validate_fixture()
    monkeypatch.setattr(pilot,'validate_fixture',lambda *a:(deepcopy(fixture),deepcopy(pin)))
    monkeypatch.setitem(pilot.LIMITS,limit,value)
    r,_=run(tmp_path,[('get_temporal_summary',{}),invalid,payload])
    assert r['stop_reason']==reason


def test_request_limit_stops_controller_without_extra_transport(tmp_path,monkeypatch):
    monkeypatch.setitem(pilot.LIMITS,'requests',1)
    r,requests=run(tmp_path,[invalid])
    assert len(requests)==1 and r['requests']==1 and r['stop_reason']=='model_budget'


def test_no_live_transport_without_separate_authorization(tmp_path):
    with pytest.raises(ValueError,match='Separate explicit live authorization'):
        pilot.run_pilot(tmp_path/'out')


def test_four_request_exhaustion_keeps_draft_rejected(tmp_path):
    r,requests=run(tmp_path,[('get_temporal_summary',{}),('get_historical_context',{}),invalid,invalid])
    assert len(requests)==4 and r['requests']==4
    assert r['stop_reason']=='revision_budget_exhausted' and not r['outcome']['assessment']


def test_guard_refuses_fifth_request_without_transport(tmp_path):
    fixture,pin=pilot.validate_fixture();e=pilot.SyntheticEvidence(fixture,pin,tmp_path)
    e.fixture_canonical_hash=pilot.hashlib.sha256(pilot._json(fixture).encode()).hexdigest()
    adapter=pilot.OllamaModel('qwen3:14b',transport=lambda *a:pytest.fail('Extra request executed'))
    model=pilot.GuardedModel(adapter,e);model.requests=4
    with pytest.raises(pilot.PilotStop,match='request_limit'):model.respond([],[])


def test_unsafe_live_identity_preparation_rejected(tmp_path):
    with pytest.raises(ValueError,match='external runtime/model'):
        pilot.run_pilot(tmp_path/'out',live_authorization='future approval placeholder')


def large(request):
    p=payload(request)
    p['limitations']=['Unverified synthetic evidence and unresolved scientific uncertainty. '*16]*4
    p['uncertainties']=['Fabricated observations cannot establish real scientific conclusions. '*10]*2
    return p


def large_invalid(request):
    p=large(request);p.pop('missing_evidence');return p


def test_large_complete_draft_and_revision_fit_40k(tmp_path):
    r,requests=run(tmp_path,[('get_temporal_summary',{}),('get_historical_context',{}),large_invalid,large])
    assert r['stop_reason']=='validated' and r['requests']==4
    assert r['model']['num_ctx']==40960 and r['model']['max_output_tokens']==8192
    sizes=[p.stat().st_size for p in (tmp_path/'out').glob('draft_*.arguments.txt')]
    assert all(4096<n<=8192 for n in sizes)
    assert max(x['history_bytes'] for x in r['audit'])<=32768
    assert max(x['admission_units'] for x in r['audit'])<=40960


def test_actual_over_8k_draft_rejected_without_repair(tmp_path):
    def oversized(request):
        p=large(request);p['limitations']*=2;return p
    r,requests=run(tmp_path,[oversized])
    assert r['stop_reason']=='draft_limit' and len(requests)==1


def boundary_draft(request):
    p=large(request)
    # Whitespace padding tests the exact byte boundary; no scientific assertion
    # or numeric claim is added. The host still validates every full draft.
    remaining=8192-len(pilot._json(p).encode())
    for i,text in enumerate(p['limitations']):
        extra=min(remaining,1600-len(text));p['limitations'][i]+=' '*extra;remaining-=extra
    assert remaining==0 and len(pilot._json(p).encode())==8192
    return p


def boundary_invalid(request):
    p=boundary_draft(request);p.pop('missing_evidence');return p


def test_exact_8192_byte_draft_and_full_retained_history(tmp_path):
    r,requests=run(tmp_path,[('get_temporal_summary',{}),('get_historical_context',{}),boundary_invalid,boundary_draft])
    assert r['stop_reason']=='validated' and len(requests)==4
    assert (tmp_path/'out/draft_01.arguments.txt').stat().st_size==8192
    assert max(a['request_bytes'] for a in r['audit'])<=30000
