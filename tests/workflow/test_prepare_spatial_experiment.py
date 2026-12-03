"""Synthetic preparation/guard tests: no real Framework D execution."""
from copy import deepcopy
from datetime import datetime, timedelta, timezone
import json

import numpy as np
import pytest

from examples import prepare_spatial_experiment as prep
from src.workflow.scientific_case import load_case, framework_threshold
from src.workflow.case_evidence_export import write_json


WINDOW = dict(start_utc="2011-03-01T00:00:00Z",end_utc="2011-03-10T23:00:00Z",inclusive_hours=240)


def selection():
    return dict(case_id="tohoku_2011",evidence_role="researcher_approved_selection",approved_by="human_researcher",
        target_polarity="positive",candidate_policy="anchor_based_daily_expansion_v1",real_execution_actor="researcher_only",
        exploratory_windows_approved=False,cluster_id=1,anchor_day=-3,window=WINDOW,expected_native_observations=120)


def preview():
    return dict(anchor_reports=[dict(anchor=dict(cluster_id=0,dominant_polarity=-1,rounded_day=-17),candidate_window=None),
        dict(anchor=dict(cluster_id=1,dominant_polarity=1,rounded_day=-3),candidate_window=WINDOW)])


@pytest.fixture
def original(tmp_path):
    files=[]
    for n in range(25):
        start=datetime(2011,2,14)+timedelta(days=n)
        times=[start+timedelta(hours=i*2) for i in range(13)]
        path=tmp_path/(start.strftime('gim%Y%j')+'.npz')
        np.savez_compressed(path,gim=np.full((13*71,73),10),
            gim_time=np.array([[t.year,t.month,t.day,t.hour,0,0] for t in times]),
            gim_lat=np.linspace(87.5,-87.5,71),gim_lon=np.linspace(-180,180,73))
        files.append(dict(path=str(path),**prep.pin(path)))
    return dict(files=files)


def test_native_preflight_exact_rolling_coverage(original):
    case=load_case('tohoku_2011')
    report,paths,data=prep.input_preflight(case,WINDOW,original)
    assert len(paths)==25 and data.tec.shape==(300,5183)
    assert report['actual_native_observations']==120
    assert report['reference_native_observations']==180
    assert report['first_epoch_utc']=='2011-02-14T00:00:00Z'
    assert report['last_epoch_utc']=='2011-03-10T22:00:00Z'
    assert report['framework_d_executed'] is False
    assert all(r['endpoint_excluded'] and r['owned_observations']==12 for r in report['inspected_files'])


def test_missing_reference_and_changed_sources_fail(original):
    with pytest.raises(ValueError):prep.input_preflight(load_case('tohoku_2011'),WINDOW,dict(files=original['files'][1:]))
    original['files'][0]['sha256']='0'*64
    with pytest.raises(ValueError):prep.input_preflight(load_case('tohoku_2011'),WINDOW,original)


@pytest.mark.parametrize('field,value',[('cluster_id',0),('target_polarity','negative'),('anchor_day',-17),
    ('exploratory_windows_approved',True),('evidence_role','agent_exploratory_proposal')])
def test_unselected_negative_or_exploratory_selection_rejected(field,value):
    s=selection();s[field]=value
    with pytest.raises(ValueError):prep.validate_selection(load_case('tohoku_2011'),s,preview())


def test_scientific_parameters_and_selection():
    assert framework_threshold('tohoku_2011','D')==1.5
    assert framework_threshold('afghanistan_2022','D')==3.0
    assert prep.validate_selection(load_case('tohoku_2011'),selection(),preview())==WINDOW
    epz=prep.epz_reference(9.1)
    assert epz['radius_km']==10**(0.43*9.1)
    assert 8100 < epz['radius_km'] < 8300
    assert not epz['physical_boundary_validated'] and not epz['association_verified_by_membership']
    assert 'poorly discriminative' in ' '.join(epz['limitations'])


def test_no_execution_without_explicit_researcher_action(tmp_path):
    with pytest.raises(ValueError,match='flag'):prep.execute(tmp_path/'absent.json','0'*64)


def test_prepare_never_calls_detector_and_pins_evidence(tmp_path,original,monkeypatch):
    from src.spatial_verification import spatial_anomaly
    def forbidden(*a,**k):raise AssertionError('D executed during preparation')
    monkeypatch.setattr(spatial_anomaly,'compute_spatial_anomalies',forbidden)
    root=tmp_path/'evidence';v=root/'pre_spatial_v2';v.mkdir(parents=True)
    p=v/'candidate_previews.json';pin=write_json(p,preview())
    case=load_case('tohoku_2011')
    manifest=dict(case_id=case.case_id,case_configuration_sha256=case.sha256,
        artifacts=dict(previews=dict(artifact='pre_spatial_v2/candidate_previews.json',**pin)))
    m=v/'case_manifest.json';mp=write_json(m,manifest)
    write_json(v/'manifest_binding.json',dict(artifact='pre_spatial_v2/case_manifest.json',**mp))
    s=tmp_path/'selection.json';write_json(s,selection())
    src=tmp_path/'original.json';write_json(src,original)
    dest=tmp_path/'prepared'
    plan=prep.prepare(case,s,src,root,dest)
    assert plan['parameters']['k']==1.5 and not plan['framework_d_executed']
    assert not (dest/'spatial_run_01').exists()
    with pytest.raises(FileExistsError):prep.prepare(case,s,src,root,dest)
    with pytest.raises(ValueError,match='SHA-256'):prep.execute(dest/'execution_plan.json','0'*64,researcher_execute=True)
    p.write_text('{}')
    with pytest.raises(ValueError,match='evidence changed'):
        prep.execute(dest/'execution_plan.json',prep.pin(dest/'execution_plan.json')['sha256'],researcher_execute=True)


def test_plot_accepts_native_two_hour_window():
    from src.spatial_verification.spatial_anomaly import SpatialAnomalyResult
    from src.spatial_verification.spatial_plot import create_spatial_anomaly_figure
    z=np.zeros((71,73))
    result=SpatialAnomalyResult(z,z,z,z,np.linspace(-87.5,87.5,71),np.linspace(-180,180,73),120)
    kwargs=dict(polarity='positive',start_time=datetime(2011,3,1,tzinfo=timezone.utc),
        end_time=datetime(2011,3,10,23,tzinfo=timezone.utc),epicenter_latitude=38.297,
        epicenter_longitude=142.373,magnitude=9.1,grid_orientation='canonical')
    fig=create_spatial_anomaly_figure(result,cadence_hours=2,**kwargs)
    fig.clear()
    with pytest.raises(ValueError):create_spatial_anomaly_figure(result,**kwargs)


@pytest.mark.parametrize('fail',[False,True])
def test_execution_attempt_is_single_use_with_outputs_or_failure_preserved(tmp_path,monkeypatch,fail):
    from types import SimpleNamespace
    from src.spatial_verification import spatial_anomaly,spatial_plot
    calls=[]
    def detector(*args):
        calls.append(args)
        if fail:raise RuntimeError('synthetic detector failure')
        z=np.zeros((71,73))
        return spatial_anomaly.SpatialAnomalyResult(z,z,z,z,args[-2],args[-1],120)
    monkeypatch.setattr(spatial_anomaly,'compute_spatial_anomalies',detector)
    monkeypatch.setattr(spatial_plot,'save_spatial_anomaly_plot',lambda *a,**k:k['output_path'].write_bytes(b'synthetic plot'))
    monkeypatch.setattr(prep,'load_spatial_tec_from_native_gim',lambda *a,**k:SimpleNamespace(
        tec=np.ones((300,5183)),window_steps=120,samples_per_day=12,reference_days=15,
        timestamps=[datetime(2011,3,1)+timedelta(hours=i*2) for i in range(120)],temporal_provenance={}))
    case=load_case('tohoku_2011');dest=tmp_path/'run'
    plan=dict(case_configuration=case.to_dict(),case_configuration_sha256=case.sha256,code={},
        saved_evidence_sources={},original_inputs=[],output_directory=str(dest),window=WINDOW,
        parameters=dict(k=1.5,reference_days=15,target_native_observations=120),epz=prep.epz_reference(9.1))
    path=tmp_path/'plan.json';write_json(path,plan);sha=prep.pin(path)['sha256']
    if fail:
        with pytest.raises(RuntimeError,match='synthetic'):prep.execute(path,sha,researcher_execute=True)
        assert (dest/'failure.json').exists() and not (dest/'outcome.json').exists()
    else:
        prep.execute(path,sha,researcher_execute=True)
        assert prep.read(dest/'outcome.json')['status']=='completed_pending_offline_verification'
        assert (dest/'spatial_arrays.npz').exists() and (dest/'negative_spatial.png').exists()
    with pytest.raises(FileExistsError):prep.execute(path,sha,researcher_execute=True)
    assert len(calls)==1
