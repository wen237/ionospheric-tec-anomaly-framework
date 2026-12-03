"""Native cadence science contracts using explicitly synthetic observations."""
from dataclasses import replace
from datetime import date, datetime, timedelta
from io import BytesIO

import numpy as np
import pytest

from src.data.gim_cadence import align_native_window, native_provenance, validate_daily_epochs
from src.data.native_gim import load_native_gim_series, load_native_gim_window
from src.data.modern_gim_series import load_modern_gim_series
from src.spatial_verification.spatial_anomaly import compute_spatial_anomalies, compute_hourly_spatial_anomalies
from src.temporal_anomaly.tec_timeseries import TECTimeSeries
from src.workflow.historical_input_adapter import prepare_historical_daily_tec
from src.workflow.native_gim_input_adapter import load_temporal_tec_from_native_gim, load_spatial_tec_from_native_gim
from src.workflow.temporal_workflow import prepare_native_temporal_evidence
from src.workflow.temporal_alignment import build_cross_framework_alignment
from src.workflow.window_planning import aggregate_temporal_days, _temporal
from src.workflow.window_sensitivity import build_window_diagnostic, make_hourly_snapshot, load_hourly_snapshot, hourly_rows
from src.workflow.scientific_case import load_case, framework_resolution
from src.workflow.case_input_preflight import preflight_original_history, validate_native_case_inputs
from src.workflow.space_weather_evidence import metadata


def daily(path, day, cadence, *, modern=False, descending=True, bad_endpoint=False):
    owned = 24 // cadence
    epochs = np.array([day+timedelta(hours=i*cadence) for i in range(owned+1)],dtype="datetime64[s]")
    if bad_endpoint:
        epochs[-1] -= np.timedelta64(1,"h")
    lat = np.linspace(87.5,-87.5,71) if descending else np.linspace(-87.5,87.5,71)
    maps = np.broadcast_to((np.arange(71)+100)[None,:,None],(owned+1,71,73)).copy()
    maps[-1] = 9876  # Endpoint poison must never enter an owning-day series.
    maps[0,0,0] = 0 if not modern else 100
    if modern:
        np.savez_compressed(path,tec=maps/10,epochs=epochs,lat=lat,lon=np.linspace(-180,180,73))
    else:
        stamps = [t.astype(object) for t in epochs]
        times = np.array([[t.year,t.month,t.day,t.hour,t.minute,t.second] for t in stamps])
        np.savez_compressed(path,gim=maps.reshape(-1,73),gim_time=times,gim_lat=lat,gim_lon=np.linspace(-180,180,73))
    return path


@pytest.mark.parametrize("cadence",[1,2])
@pytest.mark.parametrize("modern",[False,True])
def test_native_ownership_grid_values_and_unmodified_sources(tmp_path,cadence,modern):
    files=[daily(tmp_path/f"{i}.npz",datetime(2011,1,1)+timedelta(days=i),cadence,modern=modern) for i in range(2)]
    original=[p.read_bytes() for p in files]
    series=load_native_gim_series(files[::-1])
    assert series.cadence_hours==cadence and len(series.epochs)==48//cadence
    assert len(set(series.epochs))==len(series.epochs)
    assert series.epochs[-1]==np.datetime64(datetime(2011,1,2,24-cadence))
    assert not np.any(series.tec==987.6)
    assert np.all(series.tec[:,0,1]==17)  # Original south row, exactly one orientation normalization.
    if not modern:
        assert np.isnan(series.tec[0,-1,0])
    if modern:
        modern_series=load_modern_gim_series(files)
        np.testing.assert_array_equal(modern_series.tec,series.tec)
    assert [p.read_bytes() for p in files]==original


@pytest.mark.parametrize("cadence",[1,2])
@pytest.mark.parametrize("modern",[False,True])
def test_discarded_endpoint_is_validated_before_exclusion(tmp_path,cadence,modern):
    path=daily(tmp_path/"bad.npz",datetime(2011,1,1),cadence,modern=modern,bad_endpoint=True)
    with pytest.raises(ValueError,match="final epoch"):
        load_native_gim_series([path])


def test_gaps_duplicate_days_and_mixed_native_cadence_fail(tmp_path):
    a=daily(tmp_path/"a.npz",datetime(2011,1,1),2)
    b=daily(tmp_path/"b.npz",datetime(2011,1,2),1)
    c=daily(tmp_path/"c.npz",datetime(2011,1,3),2)
    for paths in ([a,a],[a,c],[a,b]):
        with pytest.raises(ValueError):
            load_native_gim_series(paths)


@pytest.mark.parametrize("cadence",[1,2])
def test_full_reference_native_a_d_inputs_and_partial_boundary_mapping(tmp_path,cadence):
    files=[daily(tmp_path/f"{i}.npz",datetime(2011,1,1)+timedelta(days=i),cadence) for i in range(45)]
    start,end=datetime(2011,1,16),datetime(2011,2,14,23)
    w=load_native_gim_window(files,start,end,alignment_policy="within_requested_interval")
    assert w.window_steps==720//cadence
    assert len(w.timestamps)==1080//cadence
    assert w.temporal_provenance["reference_observations"]==360//cadence
    assert w.temporal_provenance["window_alignment"]["elapsed_hours"]==719
    assert w.timestamps[-1].hour==24-cadence
    a=load_temporal_tec_from_native_gim(files,start,end,latitude=38.297,longitude=142.373,alignment_policy="within_requested_interval")
    d=load_spatial_tec_from_native_gim(files,start,end,alignment_policy="within_requested_interval")
    assert len(a.tec)==len(w.timestamps) and d.samples_per_day==24//cadence
    assert d.window_steps==720//cadence and d.tec.shape==(1080//cadence,5183)
    assert a.temporal_provenance["temporal_interpolation"]=="none"
    assert a.grid_latitude==37.5 and a.grid_longitude==140


def point_series(cadence=2):
    start=datetime(2011,1,1)
    epochs=np.array([start+timedelta(hours=i) for i in range(0,16*24,cadence)],dtype=object)
    # Each UTC time of day has its own reference baseline, plus calendar trend.
    values=np.array([100*t.hour+(t-start).days+1 for t in epochs],dtype=float)
    values[-24//cadence:]+=100
    target=start+timedelta(days=15)
    provenance=native_provenance(cadence,window_alignment=align_native_window(target,target+timedelta(hours=23),cadence,policy="within_requested_interval"))
    return TECTimeSeries(epochs,values,0,0,0,0,35,36,provenance),target


@pytest.mark.parametrize("cadence",[1,2])
def test_a_same_time_of_day_references_and_missingness_are_preserved(cadence):
    series,start=point_series(cadence)
    result=prepare_native_temporal_evidence(series,case_id="synthetic",analysis_start=start,analysis_end=start+timedelta(hours=23))
    assert result["analysis"]["expected_observations"]==24//cadence
    assert result["counts"]["missing_timestamp"]==0
    rows=result["observations"]
    for row in rows:
        hour=datetime.fromisoformat(row["timestamp_utc"].removesuffix("Z")).hour
        assert row["q1"]==100*hour+4.5
        assert row["q3"]==100*hour+11.5
        assert row["median"]==100*hour+8
        assert row["anomaly_code"]==1
    assert _temporal(result)==result
    daily_summary=aggregate_temporal_days(result)[0]
    assert daily_summary["expected_observations"]==24//cadence and daily_summary["quality_complete"]
    missing=series.tec.copy()
    missing[0]=np.nan
    missing[-1]=np.nan
    evidence=prepare_native_temporal_evidence(replace(series,tec=missing),case_id="synthetic",analysis_start=start,analysis_end=start+timedelta(hours=23))
    assert evidence["counts"]["unclassifiable"]==2 and evidence["counts"]["missing_timestamp"]==0


def test_utc_boundary_mapping_and_odd_hour_bc_anchor_are_explicit():
    series,start=point_series()
    with pytest.raises(ValueError,match="alignment policy"):
        align_native_window(start,start+timedelta(hours=23),2)
    aligned=align_native_window(start+timedelta(hours=1),start+timedelta(hours=5),2,policy="within_requested_interval")
    assert aligned["first_native_epoch_utc"].endswith("02:00:00Z") and aligned["observation_count"]==2
    evidence=prepare_native_temporal_evidence(series,case_id="synthetic",analysis_start=start,analysis_end=start+timedelta(hours=23))
    report=build_cross_framework_alignment(evidence,"2011-01-17T05:46:24Z",anchors=[dict(cluster_id=0,rounded_day=-1,hour=3)])
    anchor=report["mapped_anchors"][0]
    assert anchor["anchor_utc"]=="2011-01-16T03:00:00Z"
    assert not anchor["on_native_epoch"] and not anchor["temporal_result_present"] and anchor["candidate_window"] is None


def test_bc_interpolation_is_recorded_and_rejected_by_native_a():
    # Interior missing hour, bounded by genuine input rows; no extrapolation.
    first=datetime(2011,1,1)
    epochs=np.array([first+timedelta(hours=i) for i in range(24) if i!=3],dtype=object)
    history=prepare_historical_daily_tec(epochs,np.arange(len(epochs))+10,start_date=date(2011,1,1),end_date=date(2011,1,1),allow_interpolation=True)
    assert history.hourly_result.interpolated_mask.sum()==1
    assert history.temporal_provenance["framework_scope"]=="B+C"
    assert history.temporal_provenance["temporal_interpolation"]=="linear_internal_gaps"
    series,start=point_series()
    with pytest.raises(ValueError,match="original native"):
        prepare_native_temporal_evidence(replace(series,temporal_provenance=history.temporal_provenance),case_id="synthetic",analysis_start=start,analysis_end=start+timedelta(hours=23))


def test_synthetic_d_denominator_and_native_window_diagnostic():
    # Execute only the established mathematical function on tiny synthetic grids.
    values=np.full((184,1),10.0)
    values[180:,0]=[30,10,30,np.nan]
    result=compute_spatial_anomalies(values,12,15,4,3.0,[0],[0])
    assert result.window_steps==4 and result.positive_counts[0,0]==2 and result.positive_ratio[0,0]==50
    flags=compute_hourly_spatial_anomalies(values,12,15,4,3.0,[0],[0])
    times=[datetime(2011,1,16)+timedelta(hours=2*i) for i in range(4)]
    a=make_hourly_snapshot(flags,times,[0],[0],cadence_hours=2)
    base=dict(start_utc="2011-01-16T00:00:00Z",end_utc="2011-01-16T03:00:00Z")
    ext=dict(start_utc=base["start_utc"],end_utc="2011-01-16T07:00:00Z")
    d=build_window_diagnostic(a,base,ext,case_id="synthetic")
    assert d["schema_version"]==2 and d["baseline"]["inclusive_hours"]==4
    assert d["segments"]["extended"]["ratio_denominator_observations"]==4
    assert d["segments"]["extended"]["positive"]["mean_occurrence_ratio_percent"]==50
    assert d["additional_native_epochs_utc"]==["2011-01-16T04:00:00Z","2011-01-16T06:00:00Z"]
    assert len(hourly_rows(a,base,ext,"2011-01-16T04:00:00Z","2011-01-16T07:00:00Z"))==2
    stream=BytesIO()
    np.savez_compressed(stream,**a)
    assert build_window_diagnostic(load_hourly_snapshot(stream.getvalue()),base,ext,case_id="synthetic")==d


def test_extending_only_an_off_grid_boundary_adds_no_observations():
    values=np.full((182,1),10.0)
    flags=compute_hourly_spatial_anomalies(values,12,15,2,3.0,[0],[0])
    a=make_hourly_snapshot(flags,[datetime(2011,1,16),datetime(2011,1,16,2)],[0],[0],cadence_hours=2)
    base=dict(start_utc="2011-01-16T00:00:00Z",end_utc="2011-01-16T02:00:00Z")
    ext=dict(start_utc=base["start_utc"],end_utc="2011-01-16T03:00:00Z")
    d=build_window_diagnostic(a,base,ext,case_id="synthetic")
    assert d["additional_native_epochs_utc"]==[]
    assert d["segments"]["additional"]["positive"]["mean_occurrence_ratio_percent"] is None
    assert d["contribution"]["positive"]["additional_anomaly_rate_per_grid_observation"] is None


def test_confirmed_framework_resolutions_and_b_source_are_distinct():
    case=load_case("tohoku_2011")
    assert framework_resolution(case,"A")["samples_per_day"]==12
    assert framework_resolution(case,"D")["cadence_hours"]==2
    assert framework_resolution(case,"B")["cadence_hours"]==1
    assert case.to_dict()["historical"]["tec_reference"]["identity"]=="Japan19990101_20101231/tec38.3_142.37.npy"
    assert case.to_dict()["historical"]["tec_reference"]["point"]!=case.to_dict()["tec_inputs"]["point"]


def test_confirmed_history_rejects_nearby_identity_hash_and_timeline_changes(tmp_path):
    source=tmp_path/"synthetic_confirmed_period"
    source.mkdir()
    path=source/"synthetic_point.npy"
    np.save(path,np.full((48,1),10.0))
    pin=metadata(path.read_bytes())
    point=dict(latitude=38.3,longitude=142.37)
    ref=dict(identity=source.name+"/"+path.name,point=point,start_utc="2011-01-01T00:00:00Z",end_utc="2011-01-02T23:00:00Z",**pin)
    args=dict(start_date="2011-01-01",end_date="2011-01-02",declared_point=point,confirmed_reference=ref)
    report=preflight_original_history(path,**args)
    assert report["source_integrity"]=="matched_confirmed_sha256_and_size"
    assert report["original_interpolation_history"]=="unknown" and not report["embedded_timestamps"]
    other=source/"nearby_point.npy"
    other.write_bytes(path.read_bytes())
    for candidate,changes in ((other,{}),(path,dict(start_date="2012-01-01",end_date="2012-01-02")),
                              (path,dict(declared_point=dict(latitude=38,longitude=142))),
                              (path,dict(confirmed_reference=dict(ref,sha256="0"*64)))):
        with pytest.raises(ValueError,match="confirmed"):
            preflight_original_history(candidate,**(args|changes))


def test_case_native_preparation_runs_no_detector_and_requires_no_historical_choices(tmp_path,monkeypatch):
    def prohibited(*args,**kwargs):
        raise AssertionError("Compatibility validation must not run A/D detectors")
    monkeypatch.setattr("src.spatial_verification.spatial_anomaly.compute_spatial_anomalies",prohibited)
    monkeypatch.setattr("src.spatial_verification.spatial_anomaly.compute_hourly_spatial_anomalies",prohibited)
    monkeypatch.setattr("src.temporal_anomaly.temporal_anomaly.detect_temporal_anomalies",prohibited)
    files=[daily(tmp_path/f"gim{i}.npz",datetime(2011,1,25)+timedelta(days=i),2) for i in range(45)]
    report=validate_native_case_inputs("tohoku_2011",files)
    assert report["ready_for_native_adapter"] and report["excluded_daily_endpoints"]==45
    assert report["reference_observations"]==180 and report["target_observations"]==360
    assert report["native_preparation"]["total_observations"]==540
    assert report["input_hashes_rechecked_after_native_preparation"]
    assert not report["detector_executed"] and report["framework_d_execution"]=="not_performed"
    assert report["blockers"]==[] and len(report["hourly_adapter_blockers"])==45


def test_v2_resolution_rejects_interpolation_and_leaking_archive_choices():
    from src.workflow.scientific_case import ScientificCase
    d=load_case("tohoku_2011").to_dict()
    d["framework_resolution"]["A"]["interpolation"]="linear"
    with pytest.raises(ValueError,match="A/D require native"):
        ScientificCase.from_dict(d)
    d=load_case("tohoku_2011").to_dict()
    d["historical"].update(tec_reference=None,strategy="legacy_archive")
    d["historical"]["reference_period"]["end_date"]="2021-12-31"
    with pytest.raises(ValueError,match="include the target event"):
        ScientificCase.from_dict(d)


def test_combined_review_uses_first_native_epoch_for_off_grid_reference_start(monkeypatch):
    from src.workflow.temporal_workflow import run_temporal_review
    series,start=point_series()
    requested=start+timedelta(hours=1)
    provenance=native_provenance(2,window_alignment=align_native_window(requested,start+timedelta(hours=23),2,policy="within_requested_interval"))
    series=replace(series,epochs=series.epochs[1:],tec=series.tec[1:],temporal_provenance=provenance)
    # Isolate the real A date/reference check from independent B+C/planner work.
    monkeypatch.setattr("src.workflow.temporal_workflow.load_historical_bc_evidence",lambda path:{})
    monkeypatch.setattr("src.workflow.temporal_workflow.plan_anchor_based_daily_windows",lambda *a,**kw:dict(review_only=True))
    evidence,_,_=run_temporal_review(series,case_id="synthetic",analysis_start=requested,analysis_end=start+timedelta(hours=23),
        input_time_convention="naive_utc",historical_summary_path="controlled_history_stub.json",case_event={},selected_cluster_ids=[],mode="retrospective")
    assert evidence["analysis"]["expected_observations"]==11
    assert evidence["observations"][0]["timestamp_utc"]=="2011-01-16T02:00:00Z"
    assert evidence["observations"][0]["q1"]==204.5


def test_native_provenance_cannot_mislabel_target_counts():
    series,start=point_series()
    bad=replace(series,temporal_provenance=dict(series.temporal_provenance,target_observations=24))
    with pytest.raises(ValueError,match="observation counts"):
        prepare_native_temporal_evidence(bad,case_id="synthetic",analysis_start=start,analysis_end=start+timedelta(hours=23))
