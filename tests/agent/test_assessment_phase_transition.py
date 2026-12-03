"""Historical Dec 2 calls, fake SDK only; no scientific framework invocation."""
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
import json
import pytest
from tests.agent.test_reviewable_assessment import offline,Item,Evidence
from src.agent.scientific_review_agent import OpenAIModel,_abstention
from src.agent.scientific_evidence_tools import EvidenceTools,compact
from src.agent import reviewable_assessment as workflow

ROOT=Path(__file__).resolve().parents[2]
LIVE=ROOT/'outputs/mvp04_live_tohoku_20261202/preparation_v1/live_mvp04_tohoku_01'
@pytest.mark.skipif(not LIVE.exists(),reason='Preserved local-only live trace')
@pytest.mark.parametrize('scenario',['historical_ninth','grounded','repair','insufficient','execute'])
def test_historical_eight_retrievals_then_explicit_draft_phase(tmp_path,scenario):
    record=json.loads((LIVE/'run_record.json').read_bytes());trace=json.loads((LIVE/'agent_trace.json').read_bytes())
    root=ROOT/'outputs/e2e04_phase5_verification_20261123/agent_evidence_v2'
    delegate=EvidenceTools(root,'post_spatial',case_config=root/'post_spatial_v1/case_configuration.json',
        case_bundle_binding=json.loads((root/'post_spatial_v1/manifest_binding.json').read_bytes()),
        reasoning_bindings=json.loads((root/'reasoning_bindings.json').read_bytes()),polarity_aligned=True)
    assert delegate.sources==record['sources']
    class SavedEvidence:
        def __init__(self):self.calls=[]
        def __getattr__(self,name):return getattr(delegate,name)
        def call(self,name,args):
            i=len(self.calls);assert i<8
            assert name==trace[i]['calls'][0]['name'] and json.loads(args)==json.loads(trace[i]['calls'][0]['arguments'])
            self.calls.append(name);return deepcopy(trace[i]['result'])
    evidence=SavedEvidence();requests=[]
    def create(**kw):
        requests.append(kw);n=len(requests)
        if n<=8:c=trace[n-1]['calls'][0];name,args=c['name'],c['arguments']
        else:
            assert [t['name'] for t in kw['tools']]==['submit_assessment_draft']
            assert any('Evidence collection is closed' in x.get('content','') for x in kw['input'])
            if scenario=='historical_ninth':c=trace[8]['calls'][0];name,args=c['name'],c['arguments']
            elif scenario=='execute':name,args='run_framework_d','{}'
            else:
                views=[json.loads(x['output']) for x in kw['input'] if x.get('type')=='function_call_output' and json.loads(x['output']).get('fact_registry')]
                view=views[2];roles=view['fact_registry']['scientific_roles']
                code=next(c for c,r in roles.items() if r['scope']=='global_peak' and r['quantity']=='occurrence_percent' and r['polarity']=='positive')
                fid=view['fact_registry']['prefix']+':'+code
                p=_abstention('Inspected evidence remains insufficient for a scientific decision; human review is required.')
                p.update(citation_protocol='fact_registry_v1',observational_claims=[dict(fact_id=fid,**roles[code])],observed_facts=[dict(fact_id=fid)],follow_up_experiments=[],exploratory_hypotheses=[])
                if scenario!='insufficient':
                    p['scientific_inferences']=[dict(text='Positive global maximum [['+fid+']]%.',evidence=[dict(fact_id=fid)])]
                    p['exploratory_hypotheses']=[dict(text='A possible seismic association remains unverified.',status='unverified',evidence=[dict(fact_id=fid)])]
                if scenario=='repair' and n==9:p.pop('limitations')
                name,args='submit_assessment_draft',compact(p)
        return SimpleNamespace(output=[Item(dict(type='function_call',name=name,arguments=args,call_id='offline'+str(n)))],id='offline',model='gpt-6-astra',usage=None,status='completed',incomplete_details=None)
    model=OpenAIModel('gpt-6-astra',profile='astra-high',client=SimpleNamespace(responses=SimpleNamespace(create=create)))
    result=workflow.run_reviewable_agent(model,evidence,'Offline preserved-trace regression.',tmp_path/'output')
    assert len(evidence.calls)==8 and result['retrieval_budget_exhausted']
    assert result['budgets']['draft_capacity_after_full_retrieval']==2
    if scenario=='historical_ninth':
        assert result['status']=='abstained_no_assessment' and result['stop_reason']=='tool_unavailable_in_phase'
        assert result['unresolved_issues'][0]['category']=='workflow_control' and result['drafts']==[]
    elif scenario=='execute':assert result['status']=='invalid_evidence' and result['unresolved_issues'][0]['category']=='authorization'
    else:
        assert result['status']=='ready_for_human_review' and result['phase']=='human_review'
        assert result['final_assessment_submissions']==1 and result['scientific_approval'] is False
        assert len(result['drafts'])==(2 if scenario=='repair' else 1)
        assert (tmp_path/'output/draft_00.arguments.txt').exists()
        if scenario=='repair':assert 'targeted_revision' in [x['phase'] for x in result['phase_transitions']]
    assert record['status']=='invalid_evidence' and record['drafts']==[]

def test_global_budget_reserves_initial_draft_even_when_retrieval_cap_is_larger(tmp_path,monkeypatch):
    monkeypatch.setattr(workflow,'MAX_TURNS',2);evidence=Evidence(tmp_path);seen=[]
    def create(**kw):
        seen.append([t['name'] for t in kw['tools']])
        if len(seen)==1:name,args='get_temporal_summary','{}'
        else:
            p=_abstention('Evidence insufficient; no scientific conclusion.')
            p.update(citation_protocol='fact_registry_v1',follow_up_experiments=[],exploratory_hypotheses=[])
            name,args='submit_assessment_draft',compact(p)
        return SimpleNamespace(output=[Item(dict(type='function_call',name=name,arguments=args,call_id='c'+str(len(seen))))],id='offline',model='offline',usage=None,status='completed',incomplete_details=None)
    model=OpenAIModel('offline',client=SimpleNamespace(responses=SimpleNamespace(create=create)))
    result=workflow.run_reviewable_agent(model,evidence,'Offline reservation check.',tmp_path/'output')
    assert evidence.calls==1 and seen[-1]==['submit_assessment_draft']
    assert result['status']=='ready_for_human_review' and result['budgets']['evidence_retrieval_attempts']==1
