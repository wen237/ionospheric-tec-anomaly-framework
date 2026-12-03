"""Model-independent observational roles; no scientific kernel or network."""
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
import json
import socket
import pytest
from src.agent.fact_registry import FactRegistry
from src.agent.scientific_semantics import scientific_role,narrative_issues,validate_claims
from src.agent.polarity_context import approved_context,present
from src.agent import scientific_review_agent as agent
from src.agent.scientific_evidence_tools import EvidenceTools,compact

@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def forbidden(*a,**k):raise AssertionError('Offline tests forbid network')
    monkeypatch.setattr(socket,'create_connection',forbidden)
    monkeypatch.setattr(socket.socket,'connect',forbidden)

def setup():
    data=dict(experiment='Z',peaks={p:dict(maximum_ratio_percent=v,maximum_grid_points=[dict(latitude=lat,longitude=lon)])
        for p,v,lat,lon in [('positive',35.,10.,20.),('negative',65.,-10.,-20.)]},ratio_denominator=40,
        native_alignment=dict(observation_count=40,elapsed_hours=79),
        source_verification=dict(quality=dict(target_missing_grid_observations=8,target_grid_positions_with_missing_inputs=3)),
        anchors=[dict(cluster_id=7,dominant_polarity=-1,n_members=9,n_positive=2,n_negative=7,rounded_day=-12),
                 dict(cluster_id=11,dominant_polarity=1,n_members=5,n_positive=5,n_negative=0,rounded_day=-4)])
    results={'R1':dict(ok=True,data=data,sources=[])}
    registry=FactRegistry(scientific_roles=True);view=registry.register_result('R1',results['R1'],tool_name='synthetic')
    return data,results,registry,view

@pytest.mark.parametrize('pointer',[
    '/data/peaks/positive/maximum_ratio_percent','/data/peaks/negative/maximum_ratio_percent',
    '/data/anchors/0/n_members','/data/anchors/0/n_positive','/data/anchors/1/n_negative',
    '/data/native_alignment/observation_count','/data/native_alignment/elapsed_hours',
    '/data/source_verification/quality/target_missing_grid_observations',
    '/data/source_verification/quality/target_grid_positions_with_missing_inputs'])
def test_correct_typed_observations_and_roles_pass(pointer):
    data,results,registry,view=setup();fid=registry.fact_id_for('R1',pointer)
    claim=dict(fact_id=fid,**scientific_role(pointer,data))
    assert validate_claims([claim],registry,results)==[]
    assert claim['quantity'] in {r['quantity'] for r in view['fact_registry']['scientific_roles'].values()}

@pytest.mark.parametrize('pointer,field,incorrect',[
    ('/data/peaks/positive/maximum_ratio_percent','polarity','negative'),
    ('/data/peaks/negative/maximum_ratio_percent','polarity','positive'),
    ('/data/peaks/positive/maximum_ratio_percent','scope','region'),
    ('/data/anchors/0/n_positive','cluster_id',11),
    ('/data/anchors/1/n_positive','quantity','n_members'),
    ('/data/native_alignment/observation_count','quantity','elapsed_hours'),
    ('/data/source_verification/quality/target_missing_grid_observations','quantity','grid_positions'),
    ('/data/peaks/positive/maximum_ratio_percent','experiment','unexecuted')])
def test_typed_semantic_mismatch_has_exact_diagnostic(pointer,field,incorrect):
    data,results,registry,_=setup();claim=dict(fact_id=registry.fact_id_for('R1',pointer),**scientific_role(pointer,data))
    claim[field]=incorrect;issues=validate_claims([claim],registry,results)
    assert len(issues)==1 and issues[0]['assessment_location']=='/observational_claims/0/'+field

@pytest.mark.parametrize('pointer,prefix,suffix,reason',[
    ('/data/peaks/negative/maximum_ratio_percent','Positive global maximum was ','%.','spatial_polarity_mismatch'),
    ('/data/peaks/positive/maximum_ratio_percent','Negative maximum was ','%.','spatial_polarity_mismatch'),
    ('/data/anchors/0/n_positive','The cluster-11 anchor is ','-member.','cross_cluster_statistic'),
    ('/data/anchors/0/n_positive','The cluster-7 anchor is ','-member.','membership_quantity_mismatch'),
    ('/data/native_alignment/observation_count','The interval lasted ',' elapsed hours.','observations_as_hours'),
    ('/data/source_verification/quality/target_missing_grid_observations','Missing inputs at ',' grid positions.','occurrences_as_grid_positions'),
    ('/data/native_alignment/observation_count','Occurrence was ','%.','count_as_percent')])
def test_local_narrative_mislabel_is_not_accepted_as_valid_evidence(pointer,prefix,suffix,reason):
    data,results,registry,_=setup();fid=registry.fact_id_for('R1',pointer)
    p=agent._abstention('Review required.');p.update(citation_protocol='fact_registry_v1',observed_facts=[dict(fact_id=fid)],
        scientific_inferences=[dict(text=prefix+'[['+fid+']]'+suffix,evidence=[dict(fact_id=fid)])])
    normalized,audit=registry.normalize(p,results)
    issues=narrative_issues(normalized['scientific_inferences'][0]['text'],audit['numerical_bindings']['/scientific_inferences/0/text'],results,'/scientific_inferences/0/text')
    assert reason in {i['reason'] for i in issues}

def test_epz_aggregate_cannot_be_global_total():
    data=dict(record_type='case_epz_diagnostic',experiments=dict(Q=dict(negative=dict(grid_observation_occurrence_count_sum=123))))
    p='/data/experiments/Q/negative/grid_observation_occurrence_count_sum'
    role=scientific_role(p,data);assert role['scope']=='epz' and role['quantity']=='grid_observation_occurrences'
    text='Global map total is 123 occurrences.'
    issues=narrative_issues(text,[dict(start=20,end=23,pointer=p,fact_id='synthetic',result_id='R1')],{'R1':dict(data=data)},'/text')
    assert issues[0]['reason']=='epz_as_global_total'

def test_ambiguous_cluster_metadata_cannot_be_certified_as_a_typed_role():
    data=dict(anchors=[dict(cluster_id=8,n_members=4)])
    assert scientific_role('/data/anchors/0/n_members',data) is None
    results={'R1':dict(ok=True,data=data,sources=[])};registry=FactRegistry(scientific_roles=True)
    registry.register_result('R1',results['R1'],tool_name='synthetic')
    claim=dict(fact_id=registry.fact_id_for('R1','/data/anchors/0/n_members'),framework='BC',polarity='negative',quantity='n_members',scope='historical_cluster',cluster_id=8,experiment=None)
    assert all(i['reason']=='unknown_role' for i in validate_claims([claim],registry,results))

def test_unrelated_negation_cannot_authorize_a_second_experiment():
    text='A negative spatial map therefore means a second spatial experiment, although input quality is not perfect.'
    assert narrative_issues(text,[],{},'/text')
    assert not narrative_issues('A negative spatial map does not mean a second spatial experiment.',[],{},'/text')

@pytest.mark.parametrize('polarity',[-1,1])
def test_selected_polarity_is_host_derived_and_opposite_remains_diagnostic(polarity):
    w=dict(start_utc='2020-01-01T00:00:00Z',end_utc='2020-01-02T23:00:00Z',inclusive_hours=48)
    case=dict(candidate_windows=dict(review_status='researcher_selected',selected_cluster_ids=[11]),spatial=dict(windows=[w]))
    e=SimpleNamespace(case_adapter=True,mode='post_spatial',status=dict(previews='validated_snapshot'),
        case_config=SimpleNamespace(to_dict=lambda:case),summaries=dict(Z=dict(window=w)),
        previews=dict(anchor_reports=[dict(anchor=dict(cluster_id=7,dominant_polarity=-polarity),candidate_window=None),
            dict(anchor=dict(cluster_id=11,dominant_polarity=polarity),candidate_window=w)]))
    context=approved_context(e);primary='positive' if polarity==1 else 'negative';opposite='negative' if polarity==1 else 'positive'
    data=dict(experiment='Z',peaks=dict(positive=dict(value=1),negative=dict(value=2)))
    view=present(data,'get_spatial_experiment_summary',context)
    assert set(view['peaks'])=={primary} and context['Z']['selected_cluster_id']==11
    assert opposite in present(data,'get_spatial_experiment_summary',context,diagnostic=True)['peaks']
    case['candidate_windows']['selected_cluster_ids']=[7]
    with pytest.raises(ValueError,match='unmatched'):approved_context(e)
    assert narrative_issues('A negative spatial map therefore means a second spatial experiment.',[],{},'/text')[0]['code']=='unsupported_independent_experiment'

@pytest.mark.parametrize('text',[
    'Geomagnetic forcing and interaction are plausible alternatives, not resolved causes: review is needed.',
    'The weather observations establish temporal overlap at inspected times only.',
    'A possible seismo-ionospheric association warrants further investigation.'])
def test_qualified_hypotheses_and_direct_observation_remain_permitted(text):
    assert not agent._causal_language_requires_review(text)
    assert agent._causal_language_requires_review(text+' The evidence proves unique causality.')

ROOT=Path(__file__).resolve().parents[2]
LIVE=ROOT/'outputs/e2e04_post_spatial_run04_20261124/preparation_v1/live_post_spatial_04'
EVIDENCE=ROOT/'outputs/e2e04_phase5_verification_20261123/agent_evidence_v2'

@pytest.mark.skipif(not LIVE.exists(),reason='Local-only preserved live evidence')
def test_preserved_run04_wrong_roles_are_rejected_without_rewriting_history():
    from examples.review_saved_agent_submission import inspect_submission
    before={p.name:p.read_bytes() for p in LIVE.iterdir() if p.is_file()}
    result=inspect_submission(LIVE,evidence_root=EVIDENCE)
    reasons={i.get('reason') for i in result['issues']}
    assert {'cross_cluster_statistic','membership_quantity_mismatch','spatial_polarity_mismatch'}<=reasons
    assert sum(i['code']=='unchecked_numerical_narrative' for i in result['issues'])==2
    assert all(i['code']!='causal_or_predictive_narrative_requires_review' for i in result['issues'])
    assert not result['accepted_by_current_validator']
    assert all((LIVE/n).read_bytes()==v for n,v in before.items())

@pytest.mark.skipif(not EVIDENCE.exists(),reason='Local-only verified saved evidence')
def test_astra_fake_sdk_full_cycle_with_primary_evidence_and_typed_observation(tmp_path):
    e=EvidenceTools(EVIDENCE,'post_spatial',case_config=EVIDENCE/'post_spatial_v1/case_configuration.json',
        case_bundle_binding=json.loads((EVIDENCE/'post_spatial_v1/manifest_binding.json').read_bytes()),
        reasoning_bindings=json.loads((EVIDENCE/'reasoning_bindings.json').read_bytes()),polarity_aligned=True)
    assert e.assessment_context['A']['primary_polarity']=='positive'
    diagnostic=e.call('inspect_opposite_spatial_diagnostics',compact(dict(experiment='A',reason='Evaluate contradictory high-latitude behavior')))
    assert 'negative' in diagnostic['data']['peaks'] and diagnostic['data']['experiment']=='A'
    requests=[]
    class Item:
        def __init__(self,value):self.value=value
        def model_dump(self,**kw):return self.value
    def create(**kw):
        requests.append(kw)
        assert kw['reasoning']==dict(effort='high') and kw['max_output_tokens']==32768
        assert kw['store'] is False and kw['parallel_tool_calls'] is False and kw['tool_choice']=='required'
        if len(requests)==1:
            call=dict(name='get_spatial_experiment_summary',arguments=compact(dict(experiment='A')),call_id='retrieve')
        else:
            view=json.loads(kw['input'][-1]['output']);assert set(view['data']['peaks'])=={'positive'}
            roles=view['fact_registry']['scientific_roles'];code=next(c for c,r in roles.items() if r['quantity']=='occurrence_percent' and r['scope']=='global_peak')
            fid=view['fact_registry']['prefix']+':'+code
            p=agent._abstention('Further scientific review remains necessary.')
            p.update(citation_protocol='fact_registry_v1',observed_facts=[dict(fact_id=fid)],follow_up_experiments=[],
                observational_claims=[dict(fact_id=fid,**roles[code])],scientific_inferences=[dict(text='Positive global maximum was [['+fid+']]%.',evidence=[dict(fact_id=fid)])])
            p['recommendation'].update(action='request_external_evidence',evidence=[dict(fact_id=fid)])
            call=dict(name='submit_assessment',arguments=compact(p),call_id='submit')
        return SimpleNamespace(output=[Item(dict(type='function_call',**call))],id='offline',model='gpt-6-astra',usage=None,status='completed',incomplete_details=None)
    model=agent.OpenAIModel('gpt-6-astra',profile='astra-high',client=SimpleNamespace(responses=SimpleNamespace(create=create)))
    run=agent.run_agent(model,e,'Offline interface proof, not a live scientific conclusion.',reasoning_enabled=True,citation_protocol='fact_registry_v1',max_assessment_submissions=1)
    assert run['status']=='submitted_for_researcher_review' and not run['flags'] and len(requests)==2
    assert run['budgets']['history_bytes']==512*1024
    assert len(run['assessment']['scientific_inferences'][0]['evidence'])==1
    agent.save_run(tmp_path/'offline_astra',run,e)
    assert len(list((tmp_path/'offline_astra').iterdir()))==5

def test_astra_profile_is_explicit_not_a_silent_change_to_luna():
    client=SimpleNamespace()
    luna=agent.OpenAIModel('gpt-6-luna',client=client)
    assert luna.config['max_output_tokens']==6144 and luna.config['timeout_seconds']==60
    with pytest.raises(ValueError):agent.OpenAIModel('gpt-6-luna',profile='astra-high',client=client)
