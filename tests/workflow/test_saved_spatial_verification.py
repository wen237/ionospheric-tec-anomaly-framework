"""Synthetic saved-run verification. No detector or real research data is used."""
from datetime import datetime,timedelta
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from src.workflow import saved_spatial_verification as verify
from src.workflow.case_evidence_export import write_json
from src.workflow.scientific_case import load_case
from examples.prepare_spatial_experiment import input_preflight,epz_reference


@pytest.fixture(autouse=True)
def no_detector(monkeypatch):
    from src.spatial_verification import spatial_anomaly
    def forbidden(*a,**k):raise AssertionError('Detector execution is forbidden')
    monkeypatch.setattr(spatial_anomaly,'compute_spatial_anomalies',forbidden)
    monkeypatch.setattr(spatial_anomaly,'compute_hourly_spatial_anomalies',forbidden)


@pytest.fixture
def saved(tmp_path):
    files=[]
    for n in range(25):
        start=datetime(2011,2,14)+timedelta(days=n)
        epochs=[start+timedelta(hours=i*2) for i in range(13)]
        path=tmp_path/(start.strftime('gim%Y%j')+'.npz')
        np.savez_compressed(path,gim=np.full((13*71,73),10),
            gim_time=np.array([[t.year,t.month,t.day,t.hour,0,0] for t in epochs]),
            gim_lat=np.linspace(87.5,-87.5,71),gim_lon=np.linspace(-180,180,73))
        files.append(dict(path=str(path),**verify.pin(path)))
    case=load_case('tohoku_2011');run=tmp_path/'run';run.mkdir()
    window=dict(start_utc='2011-03-01T00:00:00Z',end_utc='2011-03-10T23:00:00Z',inclusive_hours=240)
    _,_,source=input_preflight(case,window,dict(files=files))
    lat,lon=np.linspace(-87.5,87.5,71),np.linspace(-180,180,73)
    glat,glon=np.meshgrid(lat,lon,indexing='ij');event=case.event
    distance=verify.great_circle_distances_km(event['latitude'],event['longitude'],glat,glon)
    epz=epz_reference(event['magnitude'])
    p=dict(k=1.5,reference_days=15,samples_per_day=12,target_native_observations=120,
        ratio_denominator=120,grid_orientation='canonical',temporal_interpolation='none')
    plan=dict(case_configuration=case.to_dict(),case_configuration_sha256=case.sha256,
        output_directory=str(run),original_inputs=files,saved_evidence_sources={},code={},parameters=p,
        window=window,native_provenance=source.temporal_provenance,epz=epz)
    plan_path=tmp_path/'plan.json';write_json(plan_path,plan);sha=verify.pin(plan_path)['sha256']
    a=dict(latitudes=lat,longitudes=lon,ratio_denominator=np.array(120),
        target_utc=np.array([t.isoformat()+'Z' for t in source.timestamps[-120:]]),
        target_input_finite_counts=np.full((71,73),120,dtype=int),initial_reference_input_finite_counts=np.full((71,73),180,dtype=int),
        distance_from_epicenter_km=distance,legacy_epz_membership=distance<=epz['radius_km'])
    for pol in ('positive','negative'):a[pol+'_counts']=np.zeros((71,73))
    a['positive_counts'][0,0]=3;a['negative_counts'][-1,-1]=4
    a['positive_counts'][50,64]=2;a['negative_counts'][50,64]=1
    for pol in ('positive','negative'):a[pol+'_ratio']=a[pol+'_counts']/120*100.0
    np.savez_compressed(run/'spatial_arrays.npz',**a)
    nearest=dict(latitude=37.5,longitude=140.0,distance_km=float(distance[50,64]),
        **{key:float(a[key][50,64]) for key in ('positive_counts','negative_counts','positive_ratio','negative_ratio')})
    peaks={pol:verify._maximum_anomaly(a[pol+'_ratio'],lat,lon,grid_orientation='canonical') for pol in ('positive','negative')}
    summary=dict(case_id=case.case_id,window=window,parameters=p,native_provenance=source.temporal_provenance,
        epicenter=event,peaks=peaks,nearest_epicentral_grid=nearest,legacy_epz=dict(**epz,
            included_grid_centers=int(a['legacy_epz_membership'].sum()),physical_areal_coverage_computed=False),
        spatial_association_verified_by_epz=False,researcher_review='pending')
    write_json(run/'spatial_summary.json',summary)
    write_json(run/'attempt.json',dict(status='started',plan_sha256=sha))
    for pol in ('positive','negative'):Image.new('RGB',(2,2)).save(run/(pol+'_spatial.png'))
    outcome=dict(plan_sha256=sha,framework_d_executed=True,status='completed_pending_offline_verification',sources=files,
        artifacts={p.name:verify.pin(p) for p in run.iterdir()})
    write_json(run/'outcome.json',outcome)
    return run,plan_path,sha


def test_native_source_and_saved_values_verify_without_detector(saved):
    run,plan,sha=saved
    before={p.name:p.read_bytes() for p in run.iterdir()}
    report,a=verify.verify_saved_spatial_run(run,plan,sha)
    assert report['passed'] and report['native_alignment']['observation_count']==120
    assert report['quality']['target_missing_grid_observations']==0
    assert report['reference_native_observations']==180
    assert report['framework_recomputed'] is False
    assert before=={p.name:p.read_bytes() for p in run.iterdir()}


@pytest.mark.parametrize('kind',['ratio','timestamp','orientation','availability','distance','membership','denominator'])
def test_semantic_corruption_fails_even_with_updated_output_hash(saved,kind):
    run,plan,sha=saved
    with np.load(run/'spatial_arrays.npz',allow_pickle=False) as z:a={k:z[k] for k in z.files}
    if kind=='ratio':a['positive_ratio'][0,0]+=0.01
    if kind=='timestamp':a['target_utc'][0]='2011-03-01T01:00:00Z'
    if kind=='orientation':a['latitudes']=a['latitudes'][::-1]
    if kind=='availability':a['target_input_finite_counts'][0,0]-=1
    if kind=='distance':a['distance_from_epicenter_km'][0,0]+=1
    if kind=='membership':a['legacy_epz_membership'][0,0]=~a['legacy_epz_membership'][0,0]
    if kind=='denominator':a['ratio_denominator']=np.array(240)
    np.savez_compressed(run/'spatial_arrays.npz',**a)
    outcome=verify.read(run/'outcome.json');outcome['artifacts']['spatial_arrays.npz']=verify.pin(run/'spatial_arrays.npz')
    (run/'outcome.json').write_text(__import__('json').dumps(outcome))
    with pytest.raises(ValueError):verify.verify_saved_spatial_run(run,plan,sha)


@pytest.mark.parametrize('kind',['source','output','plan','peak_tie','nearest','approval'])
def test_integrity_and_scientific_summary_failures_are_rejected(saved,kind):
    run,plan,sha=saved
    if kind=='source':Path(verify.read(plan)['original_inputs'][0]['path']).write_bytes(b'changed')
    elif kind=='output':(run/'positive_spatial.png').write_bytes(b'changed')
    elif kind=='plan':sha='0'*64
    else:
        s=verify.read(run/'spatial_summary.json')
        if kind=='peak_tie':s['peaks']['positive']['maximum_grid_points'].append(dict(latitude=0,longitude=0))
        if kind=='nearest':s['nearest_epicentral_grid']['positive_counts']=999
        if kind=='approval':s['spatial_association_verified_by_epz']=True
        (run/'spatial_summary.json').write_text(__import__('json').dumps(s))
        o=verify.read(run/'outcome.json');o['artifacts']['spatial_summary.json']=verify.pin(run/'spatial_summary.json')
        (run/'outcome.json').write_text(__import__('json').dumps(o))
    with pytest.raises(ValueError):verify.verify_saved_spatial_run(run,plan,sha)
