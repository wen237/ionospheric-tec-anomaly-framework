"""Single saved experiment and reviewed legacy geometry; synthetic evidence only."""
from copy import deepcopy

import pytest

from examples.demonstrate_case_generalization import make_fixture_bundle
from src.agent.scientific_evidence_tools import EvidenceTools
from src.agent.fact_registry import FactRegistry,PROTOCOL
from src.agent.scientific_review_agent import _abstention,_check_assessment,AssessmentValidationError
from src.workflow.scientific_case import ScientificCase,decode
from src.workflow.case_evidence_export import save_case_evidence,write_json


@pytest.fixture(scope='module',params=['afghanistan_2022','tohoku_2011'])
def single(request,tmp_path_factory):
    root=tmp_path_factory.mktemp('one-spatial-experiment')
    original=make_fixture_bundle(request.param,root/'source')
    old=EvidenceTools(original['root'],'post_spatial',case_config=original['case'],case_bundle_binding=original['binding'])
    d=original['case'].to_dict()
    d['epz'].update(methodology='legacy_magnitude_grid_center_reference_v1',review_status='researcher_reviewed',
        radius_km=10**(0.43*d['event']['magnitude']),method_reference='10.1007/BF00876083',
        limitations=['Synthetic approval fixture; membership cannot establish earthquake association or a physical boundary.'])
    case=ScientificCase.from_dict(d)
    spatial=dict(input_files=[],experiments=dict(A=dict(window=old.summaries['A']['window'],arrays=old.arrays['A'],
        selection_rationale='Explicit synthetic selection of only one saved interval',selection_review_status='synthetic_fixture')))
    history=decode(old.raw[old.case_bundle['artifacts']['historical']['artifact']])
    destination=root/'single';destination.mkdir()
    binding=save_case_evidence(case,destination,destination/'bundle',temporal=old.temporal,historical=history,
        spatial=spatial,evidence_nature='synthetic',include_reviewed_epz=True)
    tools=EvidenceTools(destination,'post_spatial',case_config=case,case_bundle_binding=binding)
    return tools,old,spatial,history,root


def test_one_experiment_has_no_fabricated_comparison(single):
    e,old,*_=single
    assert e.status['spatial']==e.status['epz_diagnostic']=='validated_snapshot'
    assert set(e.arrays)=={'A'} and e.differences=={}
    assert old.call('compare_spatial_experiments','{}')['data']['direction']=='B minus A'
    defs={d['name']:d for d in e.tool_definitions()}
    assert 'compare_spatial_experiments' not in defs
    assert defs['get_spatial_experiment_summary']['parameters']['properties']['experiment']['enum']==['A']
    assert e.call('compare_spatial_experiments','{}')['data']['status']=='not_applicable'
    assert not e.call('get_spatial_experiment_summary','{"experiment":"B"}')['ok']
    cell=e.call('inspect_spatial_grid_cell','{"latitude":38.297,"longitude":142.373}')['data']
    assert list(cell['experiments'])==['A'] and cell['differences_b_minus_a'] is None


def test_approved_relation_remains_descriptive_and_exact(single):
    e,*_=single
    r=e.call('get_epz_diagnostic_summary','{}')['data']
    assert r['magnitude_extrapolation_performed'] and not r['association_verified_by_membership']
    assert r['physical_influence_boundary_validated'] is False
    assert r['methodology']['radius_km']==10**(0.43*e.case_config.event['magnitude'])
    assert list(r['experiments'])==['A']
    summary=r['experiments']['A']['positive']
    if e.case_config.case_id=='tohoku_2011':
        assert 'grid_hour_occurrence_count_sum' not in summary
        assert summary['count_unit']=='grid-native-observation occurrences' and summary['cadence_hours']==2
        assert 'grid_observation_occurrence_count_sum' in summary
        region=e.call('get_spatial_region_summary','{"latitude_min":35,"latitude_max":45,"longitude_min":135,"longitude_max":150}')['data']
        assert region['experiments']['A']['positive']['count_unit']==summary['count_unit']
    else:
        assert 'grid_hour_occurrence_count_sum' in summary
        assert 'grid_observation_occurrence_count_sum' not in summary


@pytest.mark.parametrize('kind',['unreviewed','capped','wrong_reference'])
def test_relation_cannot_be_activated_or_changed_without_exact_review(single,tmp_path,kind):
    e,old,spatial,history,_=single
    d=e.case_config.to_dict()
    if kind=='unreviewed':d['epz']['review_status']='unreviewed'
    if kind=='capped':d['epz']['radius_km']/=2
    if kind=='wrong_reference':d['epz']['method_reference']='invented'
    case=ScientificCase.from_dict(d)
    with pytest.raises(ValueError):save_case_evidence(case,tmp_path,tmp_path/'invalid',spatial=spatial,
        temporal=old.temporal,historical=history,evidence_nature='synthetic',include_reviewed_epz=True)


def test_fact_ids_are_verified_but_epz_interpretation_is_unverified(single):
    e,*_=single
    result=e.call('get_epz_diagnostic_summary','{}')
    registry=FactRegistry();registry.register_result('R1',result,tool_name='get_epz_diagnostic_summary')
    fid=registry.fact_id_for('R1','/data/methodology/radius_km')
    p=_abstention('Scientific review remains pending.')
    p.update(citation_protocol=PROTOCOL,observed_facts=[dict(fact_id=fid)])
    checked,flags=_check_assessment(p,{'R1':result},e,fact_registry=registry)
    assert flags==[]
    p['scientific_inferences']=[dict(text='A PEIA has been identified according to the published framework.',evidence=[dict(fact_id=fid)])]
    checked,flags=_check_assessment(p,{'R1':result},e,fact_registry=registry)
    assert not flags and checked['scientific_review_issues'][0]['code']=='framework_identification_without_inspected_support'
    assert checked['evidence_validation']['scientific_interpretation_verified'] is False
    p['scientific_inferences'][0]['text']='EPZ membership proves a unique physical cause.'
    checked,flags=_check_assessment(p,{'R1':result},e,fact_registry=registry)
    assert not flags and checked['scientific_inferences'][0]['text']==p['scientific_inferences'][0]['text']
    assert checked['scientific_review_issues'][0]['advisory']


@pytest.mark.parametrize('kind',['valid','wrong_case','wrong_peaks','wrong_nearest','wrong_quality','failed'])
def test_saved_verification_receipt_is_bound_to_the_actual_single_result(single,tmp_path,kind):
    from src.workflow.spatial_summary_export import _maximum_anomaly
    e,old,spatial,history,_=single
    a=e.arrays['A']
    receipt=dict(record_type='offline_saved_spatial_verification',passed=True,case_id=e.case_config.case_id,
        parameters=e.summaries['A']['parameters'],native_alignment=e.summaries['A'].get('native_alignment'),
        peaks={p:_maximum_anomaly(a[p+'_ratio'],a['latitudes'],a['longitudes'],grid_orientation='canonical') for p in ('positive','negative')},
        original_run_artifacts={},plan_sha256='0'*64,quality={},nearest_epicentral_grid={},
        detector_verification_scope='Synthetic receipt fixture; not real scientific validation')
    if kind=='wrong_case':receipt['case_id']='wrong_case'
    if kind=='wrong_peaks':receipt['peaks']['positive']['maximum_ratio_percent']+=1
    if kind=='wrong_nearest':receipt['nearest_epicentral_grid']['positive_counts']=999.0
    if kind=='wrong_quality':receipt['quality']['target_missing_grid_observations']=999
    if kind=='failed':receipt['passed']=False
    p=tmp_path/'verification.json';declaration=dict(artifact=p.name,**write_json(p,receipt))
    kwargs=dict(temporal=old.temporal,historical=history,spatial=dict(**spatial,verification=declaration),
        evidence_nature='synthetic',include_reviewed_epz=True)
    if kind!='valid':
        with pytest.raises(ValueError,match='validation'):save_case_evidence(e.case_config,tmp_path,tmp_path/'bundle',**kwargs)
    else:
        binding=save_case_evidence(e.case_config,tmp_path,tmp_path/'bundle',**kwargs)
        reader=EvidenceTools(tmp_path,'post_spatial',case_config=e.case_config,case_bundle_binding=binding)
        assert reader.status['spatial']=='validated_snapshot'
        assert reader.call('get_spatial_experiment_summary','{"experiment":"A"}')['data']['source_verification']['plan_sha256']=='0'*64
