from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
import json
import socket
import pytest
from src.agent.scientific_review_agent import OpenAIModel,_abstention
from src.agent.scientific_evidence_tools import compact,object_schema
from src.agent.reviewable_assessment import run_reviewable_agent,Progress,classify

@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def forbidden(*a,**k):raise AssertionError('Network forbidden')
    monkeypatch.setattr(socket,'create_connection',forbidden)
    monkeypatch.setattr(socket.socket,'connect',forbidden)

class Evidence:
    mode='post_spatial';case_adapter=False;case_config=None;bundle=None;case_binding=None
    epz_binding=None;reasoning_bindings={};status={};sources={};polarity_aligned=False
    def __init__(self,root):self.root=root;self.calls=0
    def recheck(self):pass
    def tool_definitions(self):return [dict(type='function',name='get_temporal_summary',parameters=object_schema({}),strict=True)]
    def call(self,name,args):
        assert name=='get_temporal_summary';self.calls+=1
        return dict(ok=True,data=dict(analysis={},counts=dict(positive=7)),sources=[])

class Item:
    def __init__(self,v):self.v=v
    def model_dump(self,**k):return self.v

def setup(tmp_path,edits,*,max_revisions=5,resume=None,authorization=None):
    e=Evidence(tmp_path);requests=[];last=None
    def create(**kw):
        nonlocal last
        requests.append(kw)
        if len(requests)==1 and resume is None:
            name,args='get_temporal_summary','{}'
        else:
            if last is None:
                if resume:
                    state=json.loads((resume/'draft_state.json').read_bytes());last=state['last_draft']
                else:
                    v=json.loads(kw['input'][-1]['output']);fid=v['fact_registry']['prefix']+':'+v['fact_registry']['tree']['counts'][1]['positive']
                    last=_abstention('Researcher review remains necessary.')
                    last.update(citation_protocol='fact_registry_v1',observed_facts=[dict(fact_id=fid)],follow_up_experiments=[],exploratory_hypotheses=[],
                        scientific_inferences=[dict(text='Saved positive count [['+fid+']].',evidence=[dict(fact_id=fid)])])
            index=len(requests)-1 if resume else len(requests)-2
            p=deepcopy(last);edits[min(index,len(edits)-1)](p);name,args='submit_assessment_draft',compact(p)
        return SimpleNamespace(output=[Item(dict(type='function_call',name=name,arguments=args,call_id='call'+str(len(requests))))],id='fake',model='offline',usage=None,status='completed',incomplete_details=None)
    model=OpenAIModel('offline',client=SimpleNamespace(responses=SimpleNamespace(create=create)))
    out=tmp_path/'result';r=run_reviewable_agent(model,e,'Offline draft review.',out,max_revisions=max_revisions,resume_from=resume,researcher_authorization=authorization)
    return r,out,e,requests

def unchanged(p):pass
def missing(p):p.pop('limitations')

def test_valid_draft_finalizes_once_for_human_review(tmp_path):
    r,out,e,requests=setup(tmp_path,[unchanged]);assert r['status']=='ready_for_human_review'
    assert r['final_assessment_submissions']==1 and not r['scientific_approval'] and e.calls==1
    assert (out/'draft_00.arguments.txt').exists()

def test_schema_repair_preserves_raw_original_and_disables_retrieval(tmp_path):
    r,out,e,requests=setup(tmp_path,[missing,unchanged]);assert r['status']=='ready_for_human_review'
    assert len(r['drafts'])==2 and 'limitations' not in json.loads((out/'draft_00.arguments.txt').read_bytes())
    assert [t['name'] for t in requests[-1]['tools']]==['submit_assessment_draft'] and e.calls==1

def test_stalled_progress_stops_after_two_unchanged_revisions(tmp_path):
    r,out,e,_=setup(tmp_path,[missing]);assert r['stop_reason']=='stalled' and len(r['drafts'])==3
    assert r['assessment'] is None and r['final_assessment_submissions']==0

def test_exhaustion_and_explicit_continuation_preserve_parent(tmp_path):
    parent=tmp_path/'parent';parent.mkdir();r,out,_,_=setup(parent,[missing],max_revisions=0)
    assert r['stop_reason']=='revision_budget_exhausted'
    before={p.name:p.read_bytes() for p in out.iterdir()}
    child=tmp_path/'child';child.mkdir()
    result,_,e,_=setup(child,[lambda p:p.update(limitations=[])],resume=out,authorization='Researcher authorizes one continuation.')
    assert result['status']=='ready_for_human_review' and e.calls==0
    assert all((out/n).read_bytes()==v for n,v in before.items())

def test_integrity_failure_never_replaces_invented_id(tmp_path):
    def invented(p):p['observed_facts'][0]['fact_id']='R1:invented:00'
    r,out,e,_=setup(tmp_path,[invented]);assert r['status']=='invalid_evidence' and len(r['drafts'])==1
    assert 'invented' in (out/'draft_00.arguments.txt').read_text()

def test_scientific_meaning_change_is_not_an_engineering_repair(tmp_path):
    def change(p):p['scientific_inferences'][0]['text']='A different scientific conclusion.'
    r,_,_,_=setup(tmp_path,[missing,change]);assert r['status']=='invalid_evidence'
    assert r['unresolved_issues'][0]['code']=='scientific_meaning_changed'

@pytest.mark.parametrize('text,valid',[
    ('The disturbance might cause an ionospheric response; this remains unverified.',True),
    ('This proves a unique earthquake mechanism.',True),
    ('A possible interaction predicts earthquakes.',True)])
def test_hypotheses_and_strong_interpretations_are_preserved_for_review(tmp_path,text,valid):
    def hypothesis(p):p['exploratory_hypotheses']=[dict(text=text,status='unverified',evidence=p['scientific_inferences'][0]['evidence'])]
    r,_,_,_=setup(tmp_path,[hypothesis]);assert (r['status']=='ready_for_human_review')==valid
    if valid:assert r['assessment']['exploratory_hypotheses'][0]['text']==text and r['review_issues']

def test_progress_identity_severity_and_oscillation():
    p=Progress();a=classify([dict(code='invalid_assessment_structure',assessment_location='/limitations')]);b=classify([dict(code='unchecked_numerical_narrative',assessment_location='/text')])
    assert p.update(a)=='needs_revision' and p.update(b)=='needs_revision'
    assert p.update(a)=='oscillation'
    assert Progress().update(classify([dict(code='scientific_semantic_mismatch',assessment_location='/role')]))=='integrity_failure'

def test_finalized_state_cannot_be_finalized_again(tmp_path):
    _,parent,_,_=setup(tmp_path,[unchanged]);child=tmp_path/'child';child.mkdir()
    with pytest.raises(ValueError,match='duplicate'):setup(child,[unchanged],resume=parent,authorization='Researcher')

def test_actual_oscillation_and_progress_exhaustion(tmp_path):
    def two(p):p.pop('limitations');p.pop('uncertainties')
    def one(p):p.pop('uncertainties')
    r,_,_,_=setup(tmp_path,[two,one,two]);assert r['stop_reason']=='oscillation' and len(r['drafts'])==3
    child=tmp_path/'exhaust';child.mkdir()
    r,_,_,_=setup(child,[two,one],max_revisions=1)
    assert r['stop_reason']=='revision_budget_exhausted' and r['best_valid_draft'] is None

def test_schema_error_cannot_mask_changed_scientific_meaning(tmp_path):
    def altered(p):missing(p);p['scientific_inferences'][0]['text']='Different conclusions.'
    r,_,_,_=setup(tmp_path,[missing,altered]);assert r['status']=='invalid_evidence'

def test_raw_number_can_be_bound_to_same_inspected_source_without_changing_meaning(tmp_path):
    def raw(p):p['scientific_inferences'][0]['text']='Saved positive count 7.'
    r,_,_,_=setup(tmp_path,[raw,unchanged]);assert r['status']=='ready_for_human_review' and len(r['drafts'])==2
