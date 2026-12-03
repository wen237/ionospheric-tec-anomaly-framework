from copy import deepcopy
import json
from pathlib import Path
from types import SimpleNamespace
import pytest
from src.agent.scientific_review_agent import OpenAIModel,_abstention
from src.agent.scientific_evidence_tools import EvidenceTools,compact
from src.agent.reviewable_assessment import run_reviewable_agent
from tests.agent.test_reviewable_assessment import Item,offline
ROOT=Path(__file__).resolve().parents[2]
LIVE=ROOT/'outputs/mvp04_final_20261202/live_preparation_v1/live_final_tohoku_01'
pytestmark=pytest.mark.skipif(not LIVE.exists(),reason='Local-only preserved no-draft timeout state is not distributed')

def evidence():
    r=ROOT/'outputs/e2e04_phase5_verification_20261123/agent_evidence_v2'
    e=EvidenceTools(r,'post_spatial',case_config=r/'post_spatial_v1/case_configuration.json',case_bundle_binding=json.loads((r/'post_spatial_v1/manifest_binding.json').read_bytes()),reasoning_bindings=json.loads((r/'reasoning_bindings.json').read_bytes()),polarity_aligned=True)
    e.call=lambda *a:pytest.fail('Recovery must not retrieve evidence')
    return e

@pytest.mark.parametrize('kind',['valid','fabricated','role','timeout','late_retrieval'])
def test_exact_no_draft_state(tmp_path,kind):
    state=json.loads((LIVE/'draft_state.json').read_bytes());requests=[]
    def create(**kw):
        requests.append(kw)
        assert [x['name'] for x in kw['tools']]==['submit_assessment_draft']
        context=json.loads(kw['input'][-2]['content'].split('continuation: ')[1])
        assert len(context['previously_inspected_evidence'])==8
        assert all(v['data']==state['results'][rid]['data'] for rid,v in context['previously_inspected_evidence'].items())
        if kind=='timeout':raise TimeoutError('synthetic confidential text')
        v=context['previously_inspected_evidence']['R1'];roles=v['fact_registry']['scientific_roles'];code=next(iter(roles));fid=v['fact_registry']['prefix']+':'+code
        p=_abstention('Human review required; no conclusion is authorized.')
        p.update(citation_protocol='fact_registry_v1',observed_facts=[dict(fact_id=fid)],observational_claims=[dict(fact_id=fid,**roles[code])],exploratory_hypotheses=[],follow_up_experiments=[])
        if kind=='fabricated':p['observed_facts'][0]['fact_id']='R1:invented:00'
        if kind=='role':p['observational_claims'][0]['polarity']='negative' if roles[code]['polarity']!='negative' else 'positive'
        name='get_temporal_summary' if kind=='late_retrieval' else 'submit_assessment_draft'
        return SimpleNamespace(output=[Item(dict(type='function_call',name=name,arguments=compact(p),call_id='new'))],status='completed',usage=None,id='fake',model='offline',incomplete_details=None)
    model=OpenAIModel('gpt-6-astra',profile='astra-high',request_timeout_seconds=600,client=SimpleNamespace(responses=SimpleNamespace(create=create)))
    result=run_reviewable_agent(model,evidence(),'Recover from saved evidence.',tmp_path/'new',resume_from=LIVE,researcher_authorization='Offline synthetic authorization',recover_no_draft=True,max_requests=2)
    assert len(requests)==1 and model.config['timeout_seconds']==600 and model.config['max_retries']==0
    if kind=='valid':assert result['status']=='ready_for_human_review' and result['final_assessment_submissions']==1 and not result['scientific_approval']
    elif kind in ('fabricated','role'):assert result['status']=='invalid_evidence'
    elif kind=='timeout':assert result['stop_reason']=='model_adapter_error' and not result['drafts']
    else:assert result['stop_reason']=='tool_unavailable_in_phase'

def test_no_draft_cannot_masquerade_as_revision(tmp_path):
    with pytest.raises(ValueError,match='explicit timeout recovery'):
        run_reviewable_agent(None,evidence(),'Offline',tmp_path/'bad',resume_from=LIVE,researcher_authorization='offline')
