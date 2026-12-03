"""Direct leakage tests: changing protected TEC cannot change reference B+C."""

from copy import deepcopy
from dataclasses import replace
from datetime import date,timedelta

import numpy as np
import pytest

from examples.demonstrate_case_generalization import synthetic_case,synthetic_history
from src.workflow.historical_case import reference_plan,run_case_historical_bc,validate_reference_plan
from src.workflow.scientific_case import ScientificCase
from src.workflow.space_weather_evidence import metadata
from src.workflow.planning_evidence import build_historical_bc_evidence


@pytest.fixture(scope="module")
def inputs():
    case=synthetic_case("tohoku_2011")
    history,catalog=synthetic_history(case)
    sources={key:dict(path="synthetic:"+key,**metadata(key.encode())) for key in ("tec","usgs_catalog")}
    return case,history,catalog,sources


def test_pre_event_sample_count_and_full_footprint_exclusions(inputs):
    case,history,catalog,_=inputs
    plan=reference_plan(case,catalog,strategy="pre_event_only",rationale="Synthetic test")
    assert plan["eligible_sample_count"]==4
    assert plan["eligible_sample_count"]!=74
    assert plan["protected_window"]["start_date"]=="2011-01-25"
    assert plan["protected_window"]["end_date"]=="2011-04-10"
    assert len(plan["population_blocks"])==1
    assert plan["population_blocks"][0]["end_date"]=="2011-01-24"
    assert any(r["event_id"]=="usc0001xgp" and r["reason"]=="target_event" for r in plan["excluded_events"])
    assert all(r["data_footprint"]["end_date"]<"2011-01-25" for r in plan["selected_events"])
    assert validate_reference_plan(plan,case)==plan


def test_retrospective_requires_documented_selection_and_warmup_per_block(inputs):
    case,_,catalog,_=inputs
    d=case.to_dict()
    d["historical"]["strategy"]="retrospective_holdout"
    case=ScientificCase.from_dict(d)
    with pytest.raises(ValueError,match="separate"):
        reference_plan(case,catalog,strategy="retrospective_holdout",rationale="Synthetic test")
    with pytest.raises(ValueError):
        reference_plan(case,catalog,strategy="retrospective_holdout",rationale=" ")
    plan=reference_plan(case,catalog,strategy="retrospective_holdout",rationale="Synthetic explicit review",retrospective_reviewed=True)
    assert plan["eligible_sample_count"]==5
    assert len(plan["population_blocks"])==2
    assert plan["population_blocks"][1]["start_date"]=="2011-04-11"
    assert plan["population_blocks"][1]["warmup_days"]==15
    assert all(not (r["data_footprint"]["start_date"]<="2011-04-10" and r["data_footprint"]["end_date"]>="2011-01-25") for r in plan["selected_events"])


@pytest.mark.parametrize("strategy",["pre_event_only","retrospective_holdout"])
def test_actual_algorithms_are_invariant_to_held_out_observations(inputs,strategy):
    case,history,catalog,sources=inputs
    d=case.to_dict()
    d["historical"]["strategy"]=strategy
    case=ScientificCase.from_dict(d)
    reviewed=strategy=="retrospective_holdout"
    args=dict(strategy=strategy,rationale="Synthetic leakage perturbation",provenance=sources,retrospective_reviewed=reviewed)
    original=run_case_historical_bc(history,catalog,case,**args)
    plan=original["reference_selection"]
    lo=(date.fromisoformat(plan["protected_window"]["start_date"])-history.start_date).days
    hi=(date.fromisoformat(plan["protected_window"]["end_date"])-history.start_date).days+1
    changed=history.daily_tec.copy()
    changed[lo:hi]=1000000
    altered=run_case_historical_bc(replace(history,daily_tec=changed),catalog,case,**args)
    for key in ("population_baseline","earthquake_selection","earthquake_subset","statistical_significance","clustering"):
        assert original[key]==altered[key],key
    assert original["population_baseline"]["valid_sample_count"]==sum(b["eligible_population_days"]*24 for b in plan["population_blocks"])
    build_historical_bc_evidence(original)
    broken=deepcopy(original)
    broken["population_baseline"]["valid_sample_count"]+=24
    with pytest.raises(ValueError,match="denominator"):
        build_historical_bc_evidence(broken)


def test_neighbor_event_reference_overlap_and_duplicate_target_alias_are_excluded(inputs):
    case,_,catalog,_=inputs
    d=case.to_dict()
    d["historical"]["strategy"]="retrospective_holdout"
    case=ScientificCase.from_dict(d)
    from src.workflow.earthquake_catalog_adapter import EarthquakeCatalog
    dates=np.append(catalog.event_dates,[date(2011,2,1),date(2011,4,20)])
    c=EarthquakeCatalog(dates,np.append(catalog.magnitudes,[6.5,6.5]),catalog.event_ids+("neighbor-before","neighbor-after"))
    plan=reference_plan(case,c,strategy="retrospective_holdout",rationale="Synthetic overlap test",retrospective_reviewed=True)
    excluded={r["event_id"]:r for r in plan["excluded_events"]}
    assert {"neighbor-before","neighbor-after","usc0001xgp"}<=excluded.keys()
    assert excluded["neighbor-after"]["data_footprint"]["start_date"]<"2011-04-10"
    # Same UTC date is excluded even if a catalog uses a target-event alias ID.
    ids=tuple("different-target-alias" if x=="usc0001xgp" else x for x in c.event_ids)
    plan=reference_plan(case,replace(c,event_ids=ids),strategy="retrospective_holdout",rationale="Synthetic alias test",retrospective_reviewed=True)
    assert any(r["event_id"]=="different-target-alias" and r["reason"]=="target_event" for r in plan["excluded_events"])


def test_no_region_guessing_or_interpolation(inputs):
    case,history,catalog,sources=inputs
    d=case.to_dict()
    d["historical"]["catalog_filters"]["region"]=None
    with pytest.raises(ValueError,match="review"):
        run_case_historical_bc(history,catalog,ScientificCase.from_dict(d),strategy="pre_event_only",rationale="Synthetic",provenance=sources)
    mask=history.hourly_result.interpolated_mask.copy()
    mask[0]=True
    altered=replace(history,hourly_result=replace(history.hourly_result,interpolated_mask=mask))
    with pytest.raises(ValueError,match="interpolation"):
        run_case_historical_bc(altered,catalog,case,strategy="pre_event_only",rationale="Synthetic",provenance=sources)


def test_explicit_initialization_and_saved_memberships_are_validated(inputs):
    case, history, catalog, sources = inputs
    summary = run_case_historical_bc(history, catalog, case, strategy="pre_event_only", rationale="Synthetic explicit initialization", provenance=sources)
    assert summary["configuration"]["n_init"] == 10
    assert summary["environment"]["kmeans_n_init"] == "10"
    assert len(summary["clustering"]["labels"]) == summary["clustering"]["n_significant_cells"]
    for damage in ("n_init", "label", "count", "centroid"):
        broken = deepcopy(summary)
        if damage == "n_init":
            broken["configuration"]["n_init"] = 1
        elif damage == "label":
            broken["clustering"]["labels"][0] = 99
        elif damage == "count":
            broken["clustering"]["temporal_anchors"][0]["n_members"] += 1
        else:
            broken["clustering"]["temporal_anchors"][0]["centroid_polarity"] += 1e-8
        with pytest.raises(ValueError):
            build_historical_bc_evidence(broken)
