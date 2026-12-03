"""Synthetic source validation, independent framework criteria and UTC joins."""
from copy import deepcopy
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from src.workflow.earthquake_catalog_adapter import LEGACY_EQLIST_COLUMNS,load_legacy_earthquake_npy
from src.workflow.scientific_case import ScientificCase,load_case,framework_threshold
from src.workflow.space_weather_evidence import build_space_weather_report,describe_export_cadence,metadata
from src.workflow.pre_spatial_evidence import build_temporal_case_summary,build_temporal_weather_alignment,assess_pre_spatial_readiness
from src.workflow.temporal_workflow import prepare_native_temporal_evidence
from src.data.gim_cadence import native_provenance,align_native_window
from src.temporal_anomaly.tec_timeseries import TECTimeSeries


def saved_catalog(tmp_path,values=None):
    path=tmp_path/"eqlist.npy"
    if values is None:
        values=np.array([[2000,2,29,23,59,12.3456,142.37,38.3,20.0,6.5],
                         [1999,3,1,2,0,0.05,135.1,42.0,33.0,5.0]])
    np.save(path,values)
    reference=dict(identity=tmp_path.name+"/"+path.name,**metadata(path.read_bytes()),
                   columns=list(LEGACY_EQLIST_COLUMNS),time_convention="UTC")
    return path,reference


def read_catalog(path,reference):
    return load_legacy_earthquake_npy(path,columns=LEGACY_EQLIST_COLUMNS,time_convention="UTC",expected_reference=reference)


def test_original_eqlist_order_fractional_utc_coordinates_and_provenance(tmp_path):
    path,ref=saved_catalog(tmp_path)
    before=path.read_bytes()
    catalog,report=read_catalog(path,ref)
    assert report["shape"]==[2,10] and report["dtype"]=="float64"
    assert report["events"][0]["time_utc"]=="2000-02-29T23:59:12.345600Z"
    assert report["events"][0]["latitude"]==38.3 and report["events"][0]["longitude"]==142.37
    assert report["events"][1]["time_utc"].endswith("00.050000Z")
    assert catalog.magnitudes.tolist()==[6.5,5.0]  # No implicit magnitude/daily filtering.
    assert catalog.event_dates[0].isoformat()=="2000-02-29"
    assert catalog.event_ids[0].endswith(":row:0")
    assert report["filters_applied_by_adapter"]==[]
    assert "not recovered" in report["original_query_bounds"]
    assert path.read_bytes()==before
    with pytest.raises(ValueError,match="confirmed"):
        read_catalog(path,dict(ref,sha256="0"*64))


@pytest.mark.parametrize("fault",["shape","nonfinite","calendar","fractional_year","seconds","longitude","latitude","object"])
def test_invalid_catalog_never_repairs_or_refilters(tmp_path,fault):
    values=np.array([[2000,1,1,0,0,0,142,38,20,6]],dtype=float)
    if fault=="shape": values=values[:,:9]
    if fault=="nonfinite": values[0,9]=np.nan
    if fault=="calendar": values[0,1]=13
    if fault=="fractional_year": values[0,0]=2000.5
    if fault=="seconds": values[0,5]=60
    if fault=="longitude": values[0,6]=181
    if fault=="latitude": values[0,7]=91
    if fault=="object": values=values.astype(object)
    path,ref=saved_catalog(tmp_path,values)
    with pytest.raises(ValueError):
        read_catalog(path,ref)


def test_duplicate_utc_dates_remain_visible_in_catalog_inspection(tmp_path):
    values=np.array([[2000,1,1,0,0,0,142,38,20,6],[2000,1,1,3,0,0,143,39,30,7]],dtype=float)
    path,ref=saved_catalog(tmp_path,values)
    catalog,report=read_catalog(path,ref)
    assert len(catalog.event_dates)==2 and report["unique_utc_dates"]==1
    assert "require researcher review" in report["daily_representative_consistency"]
    with pytest.raises(ValueError,match="documented"):
        load_legacy_earthquake_npy(path,columns=LEGACY_EQLIST_COLUMNS,time_convention="local_time")


def test_confirmed_A_B_thresholds_are_explicit_without_changing_other_frameworks():
    case=load_case("tohoku_2011")
    assert framework_threshold(case,"A")==1.5 and framework_threshold(case,"B")==1.5
    assert framework_threshold(case,"C")==1.5
    assert case.to_dict()["historical"]["critical_z"]==1.96
    before=framework_threshold(case,"D")
    d=case.to_dict()
    d["anomaly_detection"]["k"]=2.0
    changed=ScientificCase.from_dict(d)
    assert framework_threshold(changed,"A")==2
    assert framework_threshold(changed,"B")==1.5 and framework_threshold(changed,"D")==before
    assert all(framework_threshold("afghanistan_2022",f)==3.0 for f in "ABCD")
    from src.workflow.historical_case import historical_identity
    assert historical_identity(case)==historical_identity(changed)


@pytest.fixture
def temporal_case():
    d=load_case("tohoku_2011").to_dict()
    d["case_id"]="synthetic_pre_spatial"
    d["temporal"].update(start_utc="2011-01-16T00:00:00Z",end_utc="2011-01-16T23:00:00Z")
    d["tec_inputs"]["point"]=dict(latitude=38.3,longitude=142.37)
    case=ScientificCase.from_dict(d)
    first,start=datetime(2011,1,1),datetime(2011,1,16)
    epochs=np.array([first+timedelta(hours=2*i) for i in range(192)],dtype=object)
    values=np.full(192,10.0)
    values[180:]=[20,20,10,0,10,10,10,10,10,10,10,10]
    provenance=native_provenance(2,window_alignment=align_native_window(start,start+timedelta(hours=23),2,policy="within_requested_interval"))
    series=TECTimeSeries(epochs,values,38.3,142.37,37.5,140.,50,64,provenance)
    evidence=prepare_native_temporal_evidence(series,case_id=case.case_id,analysis_start=start,analysis_end=start+timedelta(hours=23),threshold_multiplier=1.5)
    records=[]
    for i in range(24):
        t=start.replace(tzinfo=timezone.utc)+timedelta(hours=i)
        records.append(SimpleNamespace(timestamp=t,year=t.year,doy=t.timetuple().tm_yday,hour=t.hour,
                       values=dict(kp=2.,kp_x10=20.,dst=-10.,f107=100.)))
    weather=build_space_weather_report(records,d["temporal"],case_id=case.case_id,provenance={})
    return case,evidence,weather


def test_summary_separates_locations_native_counts_and_run_elapsed_time(temporal_case):
    case,evidence,_=temporal_case
    r=build_temporal_case_summary(case,evidence)
    assert r["counts"]["positive"]==2 and r["counts"]["negative"]==1
    assert r["daily_observations"][0]["expected_observations"]==12
    assert r["locations"]["event_epicenter"]!=r["locations"]["configured_analysis_point"]
    assert r["locations"]["nearest_GIM_grid_center"]==dict(latitude=37.5,longitude=140.)
    run=r["consecutive_anomaly_observation_runs"][0]
    assert run["observation_count"]==2 and run["elapsed_hours"]==2
    assert r["quality"]["missing_native_timestamps"]==0
    wrong=case.to_dict()
    wrong["anomaly_detection"]["k"]=3
    with pytest.raises(ValueError,match="threshold"):
        build_temporal_case_summary(ScientificCase.from_dict(wrong),evidence)


def test_weather_UTC_join_keeps_native_A_and_repeated_export_bins(temporal_case):
    case,evidence,weather=temporal_case
    r=build_temporal_weather_alignment(case,evidence,weather)
    assert r["temporal_native_observation_count"]==12 and r["weather_exported_hourly_rows"]==24
    assert [x["timestamp_utc"][11:13] for x in r["rows"]]==[f"{h:02d}" for h in range(0,24,2)]
    assert r["rows"][0]["indices"]["kp"]["export_native_interval_key"]==r["rows"][1]["indices"]["kp"]["export_native_interval_key"]
    assert r["rows"][2]["indices"]["kp"]["export_native_interval_key"]!=r["rows"][1]["indices"]["kp"]["export_native_interval_key"]
    diagnostics=r["weather_export_cadence"]
    assert diagnostics["kp"]["covered_export_native_intervals"]==8
    assert diagnostics["kp"]["repeated_rows_within_single_value_intervals"]==16
    assert diagnostics["f107"]["covered_export_native_intervals"]==1
    assert diagnostics["f107"]["repeated_rows_within_single_value_intervals"]==23
    assert diagnostics["dst"]["covered_export_native_intervals"]==24
    assert all(s["independent_measurement_count"] is None for s in diagnostics.values())
    assert r["interpolation_performed"] is False


def test_cadence_conflicts_are_reported_and_never_deduplicated(temporal_case):
    _,_,weather=temporal_case
    changed=deepcopy(weather)
    changed["rows"][1]["values"].update(kp=3.,kp_x10=30.)
    d=describe_export_cadence(changed)
    assert d["kp"]["intervals_with_multiple_values"]==1
    assert d["kp"]["repeated_rows_within_single_value_intervals"]==14
    assert changed["rows"][1]["values"]["kp"]==3.


def test_alignment_rejects_inconsistent_saved_weather_and_preserves_missingness(temporal_case):
    case,evidence,weather=temporal_case
    changed=deepcopy(weather)
    changed["rows"][2]["values"]["dst"]=None
    with pytest.raises(ValueError,match="validated"):
        build_temporal_weather_alignment(case,evidence,changed)
    from src.workflow.space_weather_evidence import validate_space_weather_report
    changed=validate_space_weather_report(changed)
    r=build_temporal_weather_alignment(case,evidence,changed)
    assert r["rows"][1]["indices"]["dst"]["value"] is None


def test_readiness_does_not_call_models_or_any_spatial_tool():
    calls=[]
    def call(name,args):
        calls.append(name)
        assert "spatial" not in name
        return dict(ok=name not in ("get_historical_context","list_candidate_windows"),error="evidence_unavailable")
    tools=SimpleNamespace(mode="pre_spatial",case_config=load_case("tohoku_2011"),status={},call=call)
    r=assess_pre_spatial_readiness(tools)
    assert r["status"]=="ready_for_A_and_weather_review_only"
    assert r["paid_llm_calls"]=="not_performed" and not r["live_llm_execution_authorized"]
    assert len(calls)==4
