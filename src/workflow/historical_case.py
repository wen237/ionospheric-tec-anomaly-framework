"""Leakage-safe case selection around the unchanged Framework B+C algorithms.

Population blocks keep their own calendar reference warmup. They are never
concatenated across a holdout gap. Event footprints include every reference day
and both sides of the established event window, including Day 0.
"""

from dataclasses import asdict, replace
from datetime import date, timedelta

import numpy as np

from src.workflow.scientific_case import ScientificCase, canonical, load_case, utc, framework_threshold
from src.workflow.earthquake_catalog_adapter import EarthquakeCatalog
from src.statistical_clustering.earthquake_samples import select_earthquake_samples


STRATEGIES = ("pre_event_only", "retrospective_holdout")


def historical_identity(case):
    """Scientific dependencies of B+C, excluding unrelated EPZ review metadata.

    The original artifact retains its complete configuration. An EPZ-only review
    can reuse it without relabeling observations or recomputing B+C.
    """
    d=load_case(case).to_dict()
    return canonical(dict(case_id=d["case_id"],event=d["event"],analysis_region=d["analysis_region"],
        point=d["tec_inputs"]["point"],temporal={k:d["temporal"][k] for k in ("start_utc","end_utc")},
        rolling_reference=d["rolling_reference"],anomaly_detection=dict(k=framework_threshold(case,"B")),historical=d["historical"]))


def reference_plan(case, catalog, *, strategy, rationale, retrospective_reviewed=False):
    case = load_case(case)
    d, h = case.to_dict(), case.to_dict()["historical"]
    if strategy not in STRATEGIES or type(rationale) is not str or not rationale.strip():
        raise ValueError("An explicit historical strategy and selection rationale are required")
    if h["strategy"] is not None and h["strategy"] != strategy:
        raise ValueError("Historical strategy differs from case configuration; save the separately selected strategy explicitly")
    if type(retrospective_reviewed) is not bool or strategy == "retrospective_holdout" and not retrospective_reviewed:
        raise ValueError("Retrospective holdout requires a separate documented researcher selection")
    if not isinstance(catalog, EarthquakeCatalog):
        raise TypeError("Use a validated earthquake catalog adapter")
    start, end = (date.fromisoformat(h["reference_period"][key]) for key in ("start_date", "end_date"))
    reference, observation = d["rolling_reference"]["days"], h["observation_days"]
    target = utc(d["event"]["time_utc"]).date()
    protected_start = min(utc(d["temporal"]["start_utc"]).date() - timedelta(days=reference), target - timedelta(days=observation + reference))
    protected_end = max(utc(d["temporal"]["end_utc"]).date(), target + timedelta(days=observation))
    intervals = []
    if start <= min(end, protected_start - timedelta(days=1)):
        intervals.append((start, min(end, protected_start - timedelta(days=1))))
    if strategy == "retrospective_holdout" and max(start, protected_end + timedelta(days=1)) <= end:
        intervals.append((max(start, protected_end + timedelta(days=1)), end))
    if not intervals:
        raise ValueError("No historical interval remains outside the evaluation guard")
    samples = select_earthquake_samples(catalog.event_dates, catalog.magnitudes, start, end,
        minimum_magnitude=h["catalog_filters"]["minimum_magnitude"], observation_days=observation, reference_days=reference)
    if len(catalog.event_ids) != len(samples.event_dates) or len(set(catalog.event_ids)) != len(catalog.event_ids):
        raise ValueError("Catalog identities must be unique and aligned")
    if len(set(samples.event_dates)) != len(samples.event_dates):
        raise ValueError("Expected an externally filtered one-representative-per-UTC-day catalog")
    selected, excluded, catalog_rows = [], [], []
    for i, (event_id, when, magnitude, eligible) in enumerate(zip(catalog.event_ids, samples.event_dates, samples.magnitudes, samples.selected_mask)):
        first, last = when - timedelta(days=observation + reference), when + timedelta(days=observation)
        row = dict(event_id=event_id, date=when.isoformat(), magnitude=float(magnitude),
                   data_footprint=dict(start_date=first.isoformat(), end_date=last.isoformat()))
        reason = ("target_event" if event_id == d["event"]["event_id"] or when == target else
                  "magnitude_or_archive_coverage" if not eligible else
                  "reference_or_observation_window_intersects_holdout_or_strategy_cutoff" if not any(a <= first and last <= b for a, b in intervals) else None)
        catalog_rows.append(dict(event_id=event_id, date=when.isoformat(), magnitude=float(magnitude)))
        if reason is None:
            selected.append(dict(index=i, **row))
        else:
            excluded.append(dict(reason=reason, **row))
    return dict(record_type="historical_reference_selection", schema_version=1, case_id=case.case_id,
                case_configuration_sha256=case.sha256, strategy=strategy, rationale=rationale,
                retrospective_reviewed=retrospective_reviewed, reference_period=h["reference_period"],
                catalog_filters=h["catalog_filters"], catalog_events=catalog_rows,
                protected_window=dict(start_date=protected_start.isoformat(), end_date=protected_end.isoformat(),
                                      derivation="Union of temporal input including rolling warmup and target-event full B observation/reference footprint"),
                population_blocks=[dict(start_date=a.isoformat(), end_date=b.isoformat(), warmup_days=reference,
                                        eligible_population_days=max(0, (b-a).days + 1 - reference)) for a, b in intervals],
                eligible_sample_count=len(selected), selected_events=selected, excluded_events=excluded,
                parameters=dict(reference_days=reference, observation_days=observation,
                                threshold_multiplier=framework_threshold(case, "B"), critical_z=h["critical_z"],
                                n_clusters=h["n_clusters"], random_state=h["random_state"]),
                limitations=["Retrospective holdout controls direct data leakage, not independent prospective validation or aftershock dependence.",
                             "Catalog geographic filtering is an external, explicitly declared input; this adapter does not retrieve or refilter earthquakes."])


def validate_reference_plan(plan, case):
    case = load_case(case)
    rows = plan["catalog_events"]
    catalog = EarthquakeCatalog(np.array([date.fromisoformat(r["date"]) for r in rows], dtype=object),
                                np.array([r["magnitude"] for r in rows]), tuple(r["event_id"] for r in rows))
    rebuilt = reference_plan(case, catalog, strategy=plan["strategy"], rationale=plan["rationale"],
                             retrospective_reviewed=plan["retrospective_reviewed"])
    if canonical(plan) != canonical(rebuilt):
        raise ValueError("Historical selection or holdout record is inconsistent")
    return rebuilt


def run_case_historical_bc(historical, catalog, case, *, strategy, rationale, provenance,
                           retrospective_reviewed=False):
    """Explicit researcher-run B+C; never called by Agent evidence tools.

    No input reconstruction, downloads, resampling or interpolation occurs.
    Raw TEC's period and regional source choices must be explicit and match.
    """
    from src.statistical_clustering.population_anomaly import PopulationAnomalyResult, compute_population_anomaly_probability
    from src.statistical_clustering.earthquake_subset import compute_earthquake_subset_anomalies
    from src.statistical_clustering.reproducibility import get_clustering_environment
    from src.workflow.statistical_analysis_adapter import StatisticalAnalysisResult
    from src.workflow.statistical_significance_adapter import run_statistical_significance
    from src.workflow.clustering_adapter import run_clustering_workflow
    from src.workflow.planning_evidence import build_historical_bc_evidence
    from examples.reproduce_afghanistan_historical_bc import _window_summary

    case = load_case(case)
    d, h = case.to_dict(), case.to_dict()["historical"]
    if h["catalog_filters"]["region"] is None or h["review_status"] == "unreviewed":
        raise ValueError("Historical region/catalog choices require explicit researcher review")
    if (historical.start_date.isoformat() != h["reference_period"]["start_date"] or
            historical.end_date.isoformat() != h["reference_period"]["end_date"]):
        raise ValueError("Historical input period differs from the case reference declaration")
    tec = np.asarray(historical.daily_tec)
    expected = ((historical.end_date-historical.start_date).days + 1, 24)
    interpolation_count = int(historical.hourly_result.interpolated_mask.sum())
    preparation = historical.temporal_provenance or {}
    if tec.shape != expected or not np.isfinite(tec).all() or (interpolation_count and
            not (preparation.get("framework_scope") == "B+C" and preparation.get("interpolation_authorized") is True)):
        raise ValueError("Complete hourly historical TEC and explicit B+C interpolation provenance are required")
    confirmed = h["tec_reference"]
    if confirmed is not None and confirmed.get("status") == "researcher_confirmed_published_framework_b_source":
        if (provenance["tec"]["sha256"] != confirmed["sha256"] or provenance["tec"]["size_bytes"] != confirmed["size_bytes"]
                or interpolation_count):
            raise ValueError("Historical TEC differs from the researcher-confirmed published Framework B source")
    confirmed_catalog = h["catalog_reference"]
    if confirmed_catalog is not None and confirmed_catalog.get("status") == "researcher_confirmed_published_framework_b_source":
        source = provenance["usgs_catalog"]
        if any(source[key] != confirmed_catalog[key] for key in ("sha256","size_bytes")) or source["path"] != confirmed_catalog["identity"]:
            raise ValueError("Earthquake input differs from the researcher-confirmed original catalog")
    plan = reference_plan(case, catalog, strategy=strategy, rationale=rationale, retrospective_reviewed=retrospective_reviewed)
    if not plan["eligible_sample_count"]:
        raise ValueError("No eligible historical earthquake samples remain after holdout")
    ref, threshold = d["rolling_reference"]["days"], framework_threshold(case, "B")
    probabilities = []
    for block in plan["population_blocks"]:
        if block["eligible_population_days"]:
            a = (date.fromisoformat(block["start_date"])-historical.start_date).days
            b = (date.fromisoformat(block["end_date"])-historical.start_date).days + 1
            probabilities.append(compute_population_anomaly_probability(tec[a:b], ref, threshold))
    valid = sum(p.valid_sample_count for p in probabilities)
    if not valid:
        raise ValueError("No leakage-safe population samples remain after reference warmup")
    pos, neg = (sum(getattr(p, key) for p in probabilities) for key in ("positive_count", "negative_count"))
    population = PopulationAnomalyResult(pos, neg, valid, pos/valid, neg/valid, ref, threshold)
    selected_mask = np.zeros(len(catalog.event_dates), dtype=bool)
    selected_mask[[row["index"] for row in plan["selected_events"]]] = True
    samples = select_earthquake_samples(catalog.event_dates, catalog.magnitudes, historical.start_date, historical.end_date,
        minimum_magnitude=h["catalog_filters"]["minimum_magnitude"], observation_days=h["observation_days"], reference_days=ref)
    samples = replace(samples, selected_mask=selected_mask, selected_dates=samples.event_dates[selected_mask],
                      selected_magnitudes=samples.magnitudes[selected_mask])
    subset = compute_earthquake_subset_anomalies(tec, historical.start_date, samples.selected_dates, h["observation_days"], ref, threshold)
    analysis = StatisticalAnalysisResult(population, samples, subset, len(samples.selected_dates))
    significance = run_statistical_significance(analysis, critical_z=h["critical_z"])
    workflow = run_clustering_workflow(significance, n_clusters=h["n_clusters"], random_state=h["random_state"], observation_days=h["observation_days"], n_init=h.get("n_init"))
    c, n_days = workflow.clustering, tec.shape[0]
    summary = dict(summary_type="case_historical_bc_reproduction", schema_version=1, case_id=case.case_id,
        case_configuration=d, reference_selection=plan, inputs=provenance,
        configuration=dict(start_date=historical.start_date.isoformat(), end_date=historical.end_date.isoformat(),
            minimum_magnitude=h["catalog_filters"]["minimum_magnitude"], observation_days=h["observation_days"],
            reference_days=ref, threshold_multiplier=threshold, critical_z=h["critical_z"],
            clustering_days=[-h["observation_days"], 0], n_clusters=h["n_clusters"], random_state=h["random_state"]),
        environment=asdict(get_clustering_environment(h["n_clusters"], h["random_state"], n_init=h.get("n_init"))),
        historical_data=dict(input_shape=list(tec.shape), input_dtype=str(tec.dtype), daily_shape=list(tec.shape),
            n_days=n_days, n_hours=n_days*24, assigned_start_utc=historical.start_date.isoformat()+"T00:00:00Z",
            assigned_end_utc=historical.end_date.isoformat()+"T23:00:00Z", timeline_provenance="Explicit original-input UTC timeline; reference selection applied without concatenating gaps",
            finite_count=int(tec.size), nan_count=0, infinite_count=0, minimum=float(tec.min()), maximum=float(tec.max()),
            observed_input_count=int(historical.hourly_result.observed_mask.sum()), interpolated_count=interpolation_count, values_unchanged=interpolation_count == 0),
        population_baseline=asdict(population),
        earthquake_selection=dict(n_catalog_events=len(catalog.event_dates), n_selected_events=analysis.n_events,
            events=[{key: row[key] for key in ("date", "magnitude", "event_id")} for row in plan["selected_events"]]),
        earthquake_subset=dict(counts_shape=list(subset.positive_counts.shape), delta_tec_shape=list(subset.delta_tec.shape),
            positive_count=int(subset.positive_counts.sum()), negative_count=int(subset.negative_counts.sum()),
            positive_count_range=[int(subset.positive_counts.min()), int(subset.positive_counts.max())],
            negative_count_range=[int(subset.negative_counts.min()), int(subset.negative_counts.max())]),
        statistical_significance=dict(full_window=_window_summary(significance, np.ones(len(significance.relative_days), dtype=bool)),
                                     pre_event=_window_summary(significance, significance.relative_days <= 0)),
        clustering=dict(window_selection="pre_event", relative_days=workflow.clustering_relative_days.tolist(),
            n_significant_cells=workflow.n_significant_cells, raw_features=c.clustering_features.raw_features.tolist(),
            feature_shape=list(c.clustering_features.features.shape), standardized_feature_shape=list(c.scaled_features.standardized_features.shape),
            standardized_centers=c.kmeans.centers.tolist(), decoded_centers=c.decoded_centroids.decoded_centers.tolist(),
            rounded_centers=c.centroid_presentation.rounded_centers.tolist(), temporal_anchors=[asdict(a) for a in c.temporal_anchors],
            silhouette=c.kmeans.silhouette, inertia=c.kmeans.inertia),
        reference_comparison=dict(all_match=False, checks={}, scope="Not evaluated: no Afghanistan regression reference is applied to this case"),
        legacy_comparison=None, input_integrity_verified_after_run=False)
    if "n_init" in h:
        summary["configuration"]["n_init"] = h["n_init"]
        summary["clustering"]["labels"] = c.kmeans.labels.tolist()
    if d["schema_version"] == 2:
        summary["historical_data"]["temporal_resolution"] = preparation
        summary["historical_data"]["confirmed_source"] = confirmed
    build_historical_bc_evidence(summary)
    return summary


def validate_case_historical_summary(summary):
    case = ScientificCase.from_dict(summary["case_configuration"])
    if summary["case_id"] != case.case_id:
        raise ValueError("Historical case identity mismatch")
    plan = validate_reference_plan(summary["reference_selection"], case)
    selected = [{key: row[key] for key in ("date", "magnitude", "event_id")} for row in plan["selected_events"]]
    if summary["earthquake_selection"] != dict(n_catalog_events=len(plan["catalog_events"]), n_selected_events=len(selected), events=selected):
        raise ValueError("Historical sample count/events differ from the leakage-safe selection")
    config = summary["configuration"]
    requested = case.to_dict()["historical"].get("n_init")
    if config.get("n_init") != requested or (requested is not None and summary["environment"]["kmeans_n_init"] != str(requested)):
        raise ValueError("K-Means initialization differs from the reviewed case configuration")
    if requested is not None:
        clustering = summary["clustering"]
        labels = clustering.get("labels")
        features = np.asarray(clustering["raw_features"])
        k = case.to_dict()["historical"]["n_clusters"]
        if (type(labels) is not list or len(labels) != len(features)
                or any(type(label) is not int or not 0 <= label < k for label in labels)):
            raise ValueError("Explicit K-Means evidence requires every point's cluster membership")
        labels = np.asarray(labels)
        for anchor in clustering["temporal_anchors"]:
            members = features[labels == anchor["cluster_id"]]
            if (len(members) != anchor["n_members"]
                    or int((members[:, 2] == 1).sum()) != anchor["n_positive"]
                    or int((members[:, 2] == -1).sum()) != anchor["n_negative"]
                    or not np.isclose(members[:, 1].mean(), anchor["centroid_day"], rtol=0, atol=1e-12)
                    or not np.isclose(members[:, 2].mean(), anchor["centroid_polarity"], rtol=0, atol=1e-12)):
                raise ValueError("Saved cluster memberships differ from derived anchor composition")
    if config["minimum_magnitude"] != case.to_dict()["historical"]["catalog_filters"]["minimum_magnitude"]:
        raise ValueError("Catalog magnitude threshold differs from case configuration")
    for key, value in plan["parameters"].items():
        if config[key] != value:
            raise ValueError("Statistical parameters differ from the selected historical strategy")
    if {key: config[key] for key in ("start_date", "end_date")} != plan["reference_period"]:
        raise ValueError("Historical summary period differs from selection")
    expected = sum(block["eligible_population_days"] * 24 for block in plan["population_blocks"])
    if summary["population_baseline"]["valid_sample_count"] != expected:
        raise ValueError("Population denominator includes held-out or reference-warmup days")
    return case
