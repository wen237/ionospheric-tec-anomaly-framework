"""Case choices and non-destructive preflight; synthetic input contracts only."""

from copy import deepcopy
from datetime import datetime,timedelta
import json

import numpy as np
import pytest

from src.workflow.scientific_case import ScientificCase,decode,load_case
from src.workflow.case_input_preflight import preflight_tec_inputs,preflight_original_history


def test_afghanistan_defaults_preserve_accepted_parameters_and_point():
    case=load_case("afghanistan_2022")
    d=case.to_dict()
    assert d["event"]["time_utc"]=="2022-06-21T20:54:34Z"
    assert d["tec_inputs"]["point"]==dict(latitude=33.02,longitude=69.46)
    assert d["rolling_reference"]==dict(days=15,min_samples=15)
    assert d["anomaly_detection"]["k"]==3.0
    assert d["candidate_windows"]["published_reference"]["inclusive_hours"]==120
    assert d["epz"]["radius_km"]==380.1893963205613
    assert d["historical"]["reference_period"]==dict(start_date="1999-01-01",end_date="2021-12-31")


def test_tohoku_confirmed_A_and_historical_inputs_keep_spatial_choices_unapproved():
    case=load_case("tohoku_2011")
    d=case.to_dict()
    assert d["event"]["event_id"]=="usc0001xgp"
    assert d["event"]["magnitude"]==9.1 and d["event"]["magnitude_type"]=="Mw"
    assert d["event"]["time_utc"]=="2011-03-11T05:46:24Z"
    assert d["tec_inputs"]["point"]==dict(latitude=38.297,longitude=142.373)
    assert case.required_tec_window==dict(start_utc="2011-01-25T00:00:00Z",end_utc="2011-03-10T23:00:00Z")
    assert d["historical"]["strategy"] == "pre_event_only"
    assert d["anomaly_detection"]["k"] == 1.5
    assert d["historical"]["threshold_multiplier"] == 1.5
    assert d["historical"]["catalog_reference"]["identity"] == "Japan19990101_20101231/eqlist.npy"
    assert d["analysis_region"]["bounds"] is None
    assert d["epz"]["radius_km"] is None and d["epz"]["methodology"] is None
    assert d["epz"]["review_status"]=="unreviewed"
    assert d["candidate_windows"]["selected_cluster_ids"]==[]
    assert d["candidate_windows"]["published_reference"]["inclusive_hours"] == 240
    assert d["historical"]["n_init"] == 10
    assert d["spatial"]["threshold_multiplier"] == 1.5
    before=case.sha256
    d["event"]["latitude"]=0
    assert case.event["latitude"]==38.297 and case.sha256==before


@pytest.mark.parametrize("section,key,value",[
    ("event","time_utc","2011-03-11T05:46:24"),
    ("event","latitude",91),("event","longitude",float("nan")),
    ("temporal","start_utc","2011-02-09T00:00:00+09:00"),
    ("temporal","end_utc","2011-03-10T23:00:01Z"),
    ("rolling_reference","days",True),("anomaly_detection","k",-1),
    ("historical","strategy","automatic"),
    ("candidate_windows","selected_cluster_ids",[0,0]),
    ("spatial","grid_orientation","legacy"),("spatial","execution","automatic"),
    ("epz","review_status","validated"),("epz","methodology","legacy_grid_center_reference"),
    ("epz","review_status","researcher_reviewed"),
])
def test_invalid_case_choices_fail_without_scientific_fallback(section,key,value):
    d=load_case("tohoku_2011").to_dict()
    d[section][key]=value
    with pytest.raises((ValueError,TypeError)):
        ScientificCase.from_dict(d)


def test_case_file_loading_and_duplicate_fields(tmp_path):
    path=tmp_path/"case.json"
    case=load_case("tohoku_2011")
    path.write_text(case.serialized,encoding="utf-8")
    assert load_case(path)==case
    with pytest.raises(ValueError,match="Duplicate"):
        decode('{"case_id":"a","case_id":"b"}')


@pytest.mark.parametrize("case_id",["afghanistan_2022","tohoku_2011"])
def test_equivalent_explicit_utc_encodings_have_one_scientific_identity(case_id):
    case=load_case(case_id)
    d=case.to_dict()
    d["event"]["time_utc"]=d["event"]["time_utc"].replace("Z","+00:00")
    for key in ("start_utc","end_utc"):
        d["temporal"][key]=d["temporal"][key].replace("Z","+00:00")
        if d["candidate_windows"]["published_reference"] is not None:
            d["candidate_windows"]["published_reference"][key]=d["candidate_windows"]["published_reference"][key].replace("Z","+00:00")
    assert ScientificCase.from_dict(d)==case


def test_native_two_hour_original_contract_is_reported_not_interpolated(tmp_path):
    path=tmp_path/"gim2011025.npz"
    times=np.array([(2011,1,25,0,0,0)])
    times=np.array([[t.year,t.month,t.day,t.hour,0,0] for t in [datetime(2011,1,25)+timedelta(hours=2*i) for i in range(13)]])
    gim=np.full((13*71,73),100,dtype=np.int32)
    gim[0,0]=9999
    np.savez(path,gim=gim,gim_time=times,gim_lat=np.linspace(87.5,-87.5,71),gim_lon=np.linspace(-180,180,73))
    before=path.read_bytes()
    report=preflight_tec_inputs("tohoku_2011",[path])
    row=report["inspected_files"][0]
    assert row["native_spacing_hours"]==2
    assert row["original_latitude_order"]=="descending"
    assert row["canonical_grid"] is True
    assert row["raw_missing_sentinels"]==1
    assert not report["ready_for_existing_hourly_adapter"]
    assert report["required_daily_files"]==45
    assert not report["interpolation_performed"] and not report["detector_executed"]
    assert path.read_bytes()==before
    with pytest.raises(ValueError,match="Duplicate"):
        preflight_tec_inputs("tohoku_2011",[path,path])


def test_modern_hourly_orientation_and_finite_diagnostics(tmp_path):
    d=load_case("tohoku_2011").to_dict()
    d["temporal"].update(start_utc="2011-02-09T00:00:00Z",end_utc="2011-02-09T23:00:00Z")
    files=[]
    for day in range(16):
        start=datetime(2011,1,25)+timedelta(days=day)
        path=tmp_path/("day"+str(day)+".npz")
        epochs=np.arange(np.datetime64(start,"s"),np.datetime64(start+timedelta(hours=25),"s"),np.timedelta64(1,"h"))
        tec=np.full((25,71,73),10.0)
        tec[0,0,0]=np.nan
        np.savez(path,tec=tec,epochs=epochs,lat=np.linspace(87.5,-87.5,71),lon=np.linspace(-180,180,73))
        files.append(path)
    report=preflight_tec_inputs(ScientificCase.from_dict(d),files)
    assert report["ready_for_existing_hourly_adapter"] is True
    assert all(r["missing_input_values"]==1 and r["original_latitude_order"]=="descending" for r in report["inspected_files"])
    wrong={p.name:dict(sha256="0"*64,size_bytes=1) for p in files}
    with pytest.raises(ValueError,match="pin"):
        preflight_tec_inputs(ScientificCase.from_dict(d),files,expected_pins=wrong)


def test_original_npy_length_does_not_authenticate_timeline_or_point(tmp_path):
    path=tmp_path/"synthetic.npy"
    np.save(path,np.full((48,1),10.0))
    report=preflight_original_history(path,start_date="2011-01-01",end_date="2011-01-02",declared_point=dict(latitude=38,longitude=142))
    assert report["size_matches_declared_hourly_period"] is True
    assert report["embedded_timestamps"] is False
    assert report["original_interpolation_history"]=="unknown"
