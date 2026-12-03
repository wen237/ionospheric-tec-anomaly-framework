"""Controlled SYNTHETIC case integration, never real earthquake validation.

Creates labeled, local-only fixtures and runs the same evidence/Agent interfaces
for either case. Existing A/B/C algorithms receive synthetic hourly observations.
Spatial flags are hand-authored fixtures; Framework D is never executed.
Weather observations are deliberately absent, not invented.
"""

import argparse
from dataclasses import replace
from datetime import date, datetime, timedelta
from pathlib import Path

import numpy as np

from src.workflow.scientific_case import ScientificCase, canonical, decode, load_case, utc
from src.workflow.scientific_case import framework_resolution
from src.data.gim_cadence import native_provenance, align_native_window
from src.workflow.case_evidence_export import save_case_evidence, save_case_window_investigation, write_json
from src.workflow.space_weather_evidence import build_space_weather_report, metadata


def synthetic_case(case_id):
    d = load_case(case_id).to_dict()
    d["historical"]["reference_period"] = dict(start_date="2009-01-01",end_date="2012-12-31")
    d["historical"].update(strategy="pre_event_only", review_status="synthetic_fixture_only")
    d["historical"]["tec_reference"] = None  # Explicit toy input, never the confirmed published series.
    d["historical"]["catalog_reference"] = None
    d["historical"]["catalog_filters"]["region"] = "synthetic declared region; not a real geographic selection"
    d["candidate_windows"]["selected_cluster_ids"] = [0,1]
    return ScientificCase.from_dict(d)


def synthetic_history(case):
    from src.workflow.historical_input_adapter import prepare_historical_daily_tec
    from src.workflow.earthquake_catalog_adapter import EarthquakeCatalog
    d = case.to_dict()
    start,end = (date.fromisoformat(d["historical"]["reference_period"][k]) for k in ("start_date","end_date"))
    indices = np.arange((end-start).days+1)
    daily = np.repeat((10+(indices % 7)*0.1)[:,None],24,axis=1)
    daily[indices[indices % 37==0],9] += 4
    daily[indices[indices % 41==0],19] -= 4
    events = [100,220,400,580,1100]
    for index in events:
        daily[index-8,4] += 10
        daily[index-22,16] -= 8
    dates = [start+timedelta(days=i) for i in events]+[utc(case.event["time_utc"]).date()]
    catalog = EarthquakeCatalog(np.array(dates,dtype=object),np.array([6.5]*len(events)+[case.event["magnitude"]]),
                                tuple(["synthetic-event-"+str(i) for i in events]+[case.event["event_id"]]))
    epochs = np.array([datetime.combine(start,datetime.min.time())+timedelta(hours=i) for i in range(daily.size)],dtype=object)
    historical = prepare_historical_daily_tec(epochs,daily.reshape(-1),start_date=start,end_date=end,allow_interpolation=False)
    return historical,catalog


def make_fixture_bundle(case_id, root):
    from src.workflow.historical_case import run_case_historical_bc
    from src.workflow.temporal_workflow import run_temporal_review
    from src.temporal_anomaly.tec_timeseries import TECTimeSeries
    from src.spatial_verification.spatial_grid import GIM_LATITUDES,GIM_LONGITUDES
    from src.workflow.window_sensitivity import bounds

    root = Path(root)
    root.mkdir(parents=True,exist_ok=False)
    case = synthetic_case(case_id)
    d = case.to_dict()
    historical,catalog = synthetic_history(case)
    raw = historical.daily_tec.astype("<f8").tobytes()
    catalog_bytes = canonical([dict(event_id=i,date=t.isoformat(),magnitude=float(m))
                               for i,t,m in zip(catalog.event_ids,catalog.event_dates,catalog.magnitudes)]).encode()
    provenance = dict(tec=dict(path="synthetic_original_input_fixture",**metadata(raw)),
                      usgs_catalog=dict(path="synthetic_catalog_fixture_not_USGS_observations",**metadata(catalog_bytes)))
    summary = run_case_historical_bc(historical,catalog,case,strategy="pre_event_only",
        rationale="Synthetic implementation fixture; not a researcher selection for real scientific execution",provenance=provenance)
    path = root/"synthetic_history_summary.json"
    write_json(path,summary)
    start,end = (utc(d["temporal"][k]).replace(tzinfo=None) for k in ("start_utc","end_utc"))
    first = start-timedelta(days=15)
    resolution = framework_resolution(case, "A")
    cadence = resolution["cadence_hours"]
    epochs = np.array([first+timedelta(hours=i) for i in range(0,int((end-first).total_seconds()/3600)+1,cadence)],dtype=object)
    values = np.full(len(epochs),10.0)
    origin = utc(case.event["time_utc"]).replace(tzinfo=None,hour=0,minute=0,second=0,microsecond=0)
    for days,hour,value in ((8,4,40.0),(22,16,1.0)):
        when = origin-timedelta(days=days)+timedelta(hours=hour)
        values[np.array([t==when for t in epochs])] = value
    i = int(np.argmin(abs(GIM_LATITUDES-d["tec_inputs"]["point"]["latitude"])))
    j = int(np.argmin(abs((GIM_LONGITUDES-d["tec_inputs"]["point"]["longitude"]+180)%360-180)))
    series = TECTimeSeries(epochs,values,d["tec_inputs"]["point"]["latitude"],d["tec_inputs"]["point"]["longitude"],
                           float(GIM_LATITUDES[i]),float(GIM_LONGITUDES[j]),i,j)
    if d["schema_version"] == 2:
        series = replace(series, temporal_provenance=native_provenance(cadence,
            window_alignment=align_native_window(start,end,cadence,policy=resolution["alignment_policy"])))
    event = dict(case_id=case.case_id,**{k:case.event[k] for k in ("event_id","time_utc","source_reference")})
    temporal,context,candidates = run_temporal_review(series,case_id=case.case_id,analysis_start=start,analysis_end=end,
        input_time_convention="naive_utc",historical_summary_path=path,case_event=event,selected_cluster_ids=[0,1],mode="retrospective",
        reference_days=15,threshold_multiplier=d["anomaly_detection"]["k"],min_reference_samples=15,
        provenance=dict(sources=[dict(identity="synthetic_hourly_point_series",sha256=metadata(values.tobytes())["sha256"])],
                        processing_history="Synthetic implementation fixture, not original earthquake observations"))
    window_start = origin-timedelta(days=24)
    base = bounds(dict(start_utc=window_start.isoformat()+"Z",end_utc=(window_start+timedelta(hours=47)).isoformat()+"Z"))
    extended = bounds(dict(start_utc=base["start_utc"],end_utc=(window_start+timedelta(hours=71)).isoformat()+"Z"))
    snapshot = dict(epochs=np.arange(int(utc(base["start_utc"]).timestamp()),int(utc(extended["end_utc"]).timestamp())+1,3600*cadence,dtype=np.int64),
                    latitudes=GIM_LATITUDES.copy(),longitudes=GIM_LONGITUDES.copy())
    if cadence != 1:
        snapshot["cadence_hours"] = np.array([cadence],dtype=np.int64)
    total = 72 // cadence
    for p in ("positive","negative"):
        snapshot[p] = np.zeros((total,5183),dtype=np.int8)
    snapshot["positive"][:4,0] = 1
    snapshot["positive"][48 // cadence,0] = 1
    snapshot["negative"][:30,1] = 1
    hourly = {r["timestamp_utc"]:r for r in temporal.get("observations",temporal.get("hourly",[]))}
    for h in range(total):
        row = hourly[(window_start+timedelta(hours=h*cadence)).isoformat()+"Z"]
        snapshot["positive"][h,i*73+j] = row["anomaly_code"]==1
        snapshot["negative"][h,i*73+j] = row["anomaly_code"]==-1
    for key in ("target_finite","positive_finite","negative_finite","reference_finite_counts"):
        snapshot[key] = np.full((total,5183),15 if key=="reference_finite_counts" else 1,dtype=np.uint8)
    experiments = {}
    for label,hours,window in (("A",48,base),("B",72,extended)):
        hours //= cadence
        a = dict(latitudes=GIM_LATITUDES.copy(),longitudes=GIM_LONGITUDES.copy(),window_steps=np.array(hours),ratio_denominator=np.array(hours),
                 target_input_finite_counts=np.full((71,73),hours,dtype=np.int64), initial_reference_input_finite_counts=np.full((71,73),15*(24//cadence),dtype=np.int64))
        for p in ("positive","negative"):
            a[p+"_counts"] = (snapshot[p][:hours]==1).sum(axis=0).reshape(71,73)
            a[p+"_ratio"] = a[p+"_counts"]/hours*100.0
        experiments[label] = dict(window=window,arrays=a,selection_rationale="Hand-authored nested synthetic fixture; not a real scientific window selection",selection_review_status="synthetic_fixture")
    evidence_root = root/"evidence"
    evidence_root.mkdir()
    binding = save_case_evidence(case,evidence_root,evidence_root/"bundle",temporal=temporal,historical=context,candidates=candidates,
                                 spatial=dict(experiments=experiments,input_files=[]),evidence_nature="synthetic")
    return dict(case=case,root=evidence_root,binding=binding,snapshot=snapshot,historical=summary)


def demonstrate(case_id, output_dir):
    from src.agent.scientific_evidence_tools import EvidenceTools
    from src.agent.scientific_review_agent import FakeModel, _abstention, run_agent, save_run
    from src.agent.follow_up_experiments import window_comparison_proposal
    data = make_fixture_bundle(case_id,output_dir)
    case,root,binding = data["case"],data["root"],data["binding"]
    evidence = EvidenceTools(root,"post_spatial",case_config=case,case_bundle_binding=binding)
    window_pin = save_case_window_investigation(evidence,data["snapshot"],root/"window")
    weather_dir = root/"weather"
    weather_dir.mkdir()
    weather = build_space_weather_report([],evidence.summaries["B"]["window"],case_id=case.case_id,provenance=dict(
        provider="NASA OMNIWeb",product="OMNI2 hourly",retrieval_performed=False,
        input=dict(identity="NO_OBSERVATIONS_SUPPLIED",**metadata(b"")),
        scope="Empty interface fixture; no geomagnetic or solar observations are invented"))
    weather_pin = dict(artifact="weather/evidence.json",**write_json(weather_dir/"evidence.json",weather))
    declarations = dict(window_sensitivity=window_pin,space_weather=weather_pin)
    write_json(root/"reasoning_bindings.json",declarations)
    evidence = EvidenceTools(root,"post_spatial",case_config=case,case_bundle_binding=binding,reasoning_bindings=declarations)
    point = case.to_dict()["tec_inputs"]["point"]
    sequence = [("get_evidence_inventory",{}),("get_temporal_summary",{}),("get_historical_context",{}),
                ("get_window_contribution_summary",{}),("get_space_weather_summary",{}),
                ("inspect_spatial_distance",point),("get_epz_diagnostic_summary",{})]
    def model(history,tools):
        outputs = [decode(r["output"]) for r in history if r.get("type")=="function_call_output"]
        if len(outputs)<len(sequence):
            name,args = sequence[len(outputs)]
            return [dict(name=name,arguments=canonical(args),call_id="fixture_"+str(len(outputs)))]
        if any(not r["ok"] for r in outputs):
            raise ValueError("Synthetic case integration encountered unavailable evidence")
        window = outputs[3]
        final = _abstention("Controlled synthetic evidence supports an implementation exercise only; real scientific conclusions require original inputs and researcher review.")
        final["observed_facts"] = [dict(result_id=window["result_id"],pointer="/data/baseline/inclusive_hours",value_json=canonical(window["data"]["baseline"]["inclusive_hours"]))]
        final["follow_up_experiments"] = [window_comparison_proposal(window["data"],window["result_id"])]
        final["recommendation"].update(action="propose_follow_up",evidence=[dict(result_id=window["result_id"],pointer="/data/baseline/inclusive_hours")])
        final["missing_evidence"] = ["Original case-specific TEC and independently filtered historical inputs remain required for real validation.","Kp, Dst and F10.7 observations are absent from this controlled fixture."]
        final["limitations"] = ["Synthetic integration success is implementation evidence and does not establish real earthquake framework consistency.","EPZ scientific interpretation requires a separately reviewed case methodology and saved evidence."]
        return [dict(name="submit_assessment",arguments=canonical(final),call_id="fixture_submit")]
    run = run_agent(FakeModel(model),evidence,"Demonstrate the shared case workflow using explicitly synthetic evidence, preserving human review.",reasoning_enabled=True)
    if run["status"] != "submitted_for_researcher_review":
        raise ValueError("Synthetic Agent integration failed: "+canonical(run["flags"]))
    return save_run(Path(output_dir)/"agent",run,evidence)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case",choices=("afghanistan_2022","tohoku_2011"),required=True)
    parser.add_argument("--output-dir",type=Path,required=True)
    args = parser.parse_args(argv)
    print(demonstrate(args.case,args.output_dir))


if __name__ == "__main__":
    main()
