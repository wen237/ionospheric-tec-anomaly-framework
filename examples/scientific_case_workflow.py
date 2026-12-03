"""Researcher-local case preparation and non-destructive preflight.

No command executes Framework D or calls an LLM. Scientific preparation requires
explicit reviewed settings and original inputs. Preflight does not approve them.
"""

import argparse
from datetime import date, datetime, timedelta
from pathlib import Path

import numpy as np

from src.workflow.scientific_case import canonical, decode, load_case, utc, framework_resolution
from src.workflow.case_input_preflight import preflight_tec_inputs, preflight_original_history, validate_native_case_inputs
from src.workflow.case_evidence_export import save_case_evidence, write_json
from src.workflow.space_weather_evidence import metadata


def prepare_temporal(case, files, historical_context, evidence_root, output_dir, *, settings_reviewed=False):
    """Reuse Modern A and the established temporal/evidence/planning workflow."""
    from src.workflow.native_gim_input_adapter import load_temporal_tec_from_native_gim
    from src.workflow.temporal_workflow import run_temporal_review, prepare_native_temporal_evidence
    from src.workflow.planning_evidence import load_historical_bc_evidence
    from src.workflow.historical_case import historical_identity
    from src.workflow.scientific_case import ScientificCase
    case = load_case(case)
    d = case.to_dict()
    if settings_reviewed is not True:
        raise ValueError("Explicit researcher review of temporal, point and candidate settings is required")
    if historical_context is not None:
        historical = load_historical_bc_evidence(historical_context)
        summary = historical["historical_summary"]
        if (summary.get("case_id") != case.case_id or historical_identity(ScientificCase.from_dict(summary["case_configuration"])) != historical_identity(case)
            or summary["summary_type"] != "case_historical_bc_reproduction"):
            raise ValueError("Historical context must belong to this case and its selected leakage-safe strategy")
    pins = {str(Path(p).resolve()): metadata(Path(p).read_bytes()) for p in files}
    if not preflight_tec_inputs(case, files)["ready_for_native_adapter"]:
        raise ValueError("Original TEC inputs did not pass native cadence preflight")
    start, end = (utc(d["temporal"][key]).replace(tzinfo=None) for key in ("start_utc", "end_utc"))
    series = load_temporal_tec_from_native_gim(files, start, end, **d["tec_inputs"]["point"], reference_days=d["rolling_reference"]["days"],
        alignment_policy=framework_resolution(case,"A")["alignment_policy"])
    provenance = dict(sources=[dict(identity=Path(p).name, sha256=pin["sha256"]) for p,pin in pins.items()],
                      processing_history="Original explicit native GIM inputs; validated endpoint exclusion; no temporal interpolation")
    if historical_context is None:
        temporal = prepare_native_temporal_evidence(series, case_id=case.case_id, analysis_start=start, analysis_end=end,
            reference_days=d["rolling_reference"]["days"], threshold_multiplier=d["anomaly_detection"]["k"],
            min_reference_samples=d["rolling_reference"]["min_samples"], provenance=provenance)
        if any(metadata(Path(path).read_bytes()) != pin for path,pin in pins.items()):
            raise ValueError("Original TEC input changed during temporal preparation")
        return save_case_evidence(case,evidence_root,output_dir,temporal=temporal)
    event = dict(case_id=case.case_id, **{key:d["event"][key] for key in ("event_id", "time_utc", "source_reference")})
    temporal, history, candidates = run_temporal_review(series, case_id=case.case_id,
        analysis_start=start, analysis_end=end, input_time_convention="naive_utc", historical_summary_path=historical_context,
        case_event=event, selected_cluster_ids=d["candidate_windows"]["selected_cluster_ids"], mode="retrospective",
        reference_days=d["rolling_reference"]["days"], threshold_multiplier=d["anomaly_detection"]["k"],
        min_reference_samples=d["rolling_reference"]["min_samples"],
        provenance=provenance)
    if any(metadata(Path(path).read_bytes()) != pin for path,pin in pins.items()):
        raise ValueError("Original TEC input changed during temporal preparation")
    return save_case_evidence(case, evidence_root, output_dir, temporal=temporal, historical=history, candidates=candidates)


def prepare_history(case, tec_path, catalog_path, output, *, strategy, rationale,
                    settings_reviewed=False, declared_utc_timeline=False, retrospective_reviewed=False):
    from src.workflow.historical_input_adapter import prepare_historical_daily_tec
    from src.workflow.earthquake_catalog_adapter import load_usgs_earthquake_csv, load_legacy_earthquake_npy
    from src.workflow.historical_case import run_case_historical_bc
    case = load_case(case)
    if settings_reviewed is not True or declared_utc_timeline is not True:
        raise ValueError("Review historical settings and explicitly attest the original NPY UTC timeline; filenames do not establish time")
    if Path(output).exists():
        raise FileExistsError("Historical summary requires a fresh output")
    paths = dict(tec=Path(tec_path), usgs_catalog=Path(catalog_path))
    provenance = {key:dict(path=path.name, **metadata(path.read_bytes())) for key,path in paths.items()}
    d = case.to_dict()
    start, end = (date.fromisoformat(d["historical"]["reference_period"][key]) for key in ("start_date", "end_date"))
    confirmed = d["historical"]["tec_reference"]
    if confirmed is not None and confirmed.get("status") == "researcher_confirmed_published_framework_b_source":
        preflight_original_history(tec_path,start_date=start.isoformat(),end_date=end.isoformat(),
            declared_point=confirmed["point"],confirmed_reference=confirmed)
        provenance["tec"]["path"] = confirmed["identity"]
    raw = np.load(tec_path, allow_pickle=False)
    expected = ((end-start).days+1)*24
    if raw.shape not in ((expected,), (expected,1), ((end-start).days+1,24)) or raw.dtype.kind not in "fiu":
        raise ValueError("Original historical NPY does not match the explicitly declared hourly timeline")
    epochs = np.array([datetime.combine(start, datetime.min.time())+timedelta(hours=i) for i in range(expected)],dtype=object)
    historical = prepare_historical_daily_tec(epochs, raw.reshape(-1), start_date=start, end_date=end, allow_interpolation=False)
    catalog_reference = d["historical"]["catalog_reference"]
    inspection = None
    if catalog_reference is not None and catalog_reference.get("format") == "legacy_eqlist_npy":
        catalog, inspection = load_legacy_earthquake_npy(catalog_path,columns=catalog_reference["columns"],
            time_convention=catalog_reference["time_convention"],expected_reference=catalog_reference)
        provenance["usgs_catalog"].update(path=catalog_reference["identity"],format="legacy_eqlist_npy")
    else:
        catalog = load_usgs_earthquake_csv(catalog_path)
    summary = run_case_historical_bc(historical, catalog, case,
        strategy=strategy, rationale=rationale, provenance=provenance, retrospective_reviewed=retrospective_reviewed)
    if inspection is not None:
        summary["catalog_inspection"] = inspection
    if any(metadata(path.read_bytes()) != {key:provenance[name][key] for key in ("sha256","size_bytes")} for name,path in paths.items()):
        raise ValueError("Original historical input changed during preparation")
    summary["input_integrity_verified_after_run"] = True
    target = Path(output)
    target.parent.mkdir(parents=True, exist_ok=True)
    write_json(target, summary)
    return target


def assemble_pre_spatial(case, temporal_path, weather_path, evidence_root, output_dir, *, historical_context=None, include_plot=False):
    """Integrate independently produced scientific evidence; no detector/model."""
    from src.workflow.planning_evidence import load_historical_bc_evidence
    from src.workflow.window_planning import _temporal, plan_anchor_based_daily_windows, preview_anchor_based_daily_windows
    from src.workflow.pre_spatial_evidence import (
        build_temporal_case_summary, build_temporal_weather_alignment, assess_pre_spatial_readiness,
    )
    from src.agent.scientific_evidence_tools import EvidenceTools
    case = load_case(case)
    paths = [Path(temporal_path),Path(weather_path)] + ([] if historical_context is None else [Path(historical_context)])
    inputs = {str(path.resolve()):metadata(path.read_bytes()) for path in paths}
    temporal = _temporal(decode(Path(temporal_path).read_bytes()))
    weather = decode(Path(weather_path).read_bytes())
    summary = build_temporal_case_summary(case,temporal)
    alignment = build_temporal_weather_alignment(case,temporal,weather)
    history = None if historical_context is None else load_historical_bc_evidence(historical_context)
    candidates = previews = None
    if history is not None:
        d = case.to_dict()
        event = dict(case_id=case.case_id,**{key:case.event[key] for key in ("event_id","time_utc","source_reference")})
        candidates = plan_anchor_based_daily_windows(temporal,history,case_event=event,
            selected_cluster_ids=d["candidate_windows"]["selected_cluster_ids"],mode="retrospective")
        previews = preview_anchor_based_daily_windows(temporal,history,case_event=event)
    if any(metadata(Path(name).read_bytes())!=pin for name,pin in inputs.items()):
        raise ValueError("Scientific evidence changed during integration")
    binding = save_case_evidence(case,evidence_root,output_dir,temporal=temporal,historical=history,candidates=candidates,previews=previews)
    root,target = Path(evidence_root).resolve(),Path(output_dir).resolve()
    weather_target = target/"space_weather.json"
    weather_pin = dict(artifact=weather_target.relative_to(root).as_posix(),**write_json(weather_target,weather))
    declarations = dict(space_weather=weather_pin)
    write_json(target/"reasoning_bindings.json",declarations)
    manifest = decode((root/binding["artifact"]).read_bytes())
    sources = dict(temporal=manifest["artifacts"]["temporal"],space_weather=weather_pin)
    summary["source_evidence"] = sources
    alignment["source_evidence"] = sources
    write_json(target/"temporal_scientific_summary.json",summary)
    write_json(target/"temporal_weather_alignment.json",alignment)
    tools = EvidenceTools(root,"pre_spatial",case_config=case,case_bundle_binding=binding,reasoning_bindings=declarations)
    readiness = assess_pre_spatial_readiness(tools)
    readiness.update(case_manifest_binding=binding,reasoning_bindings=declarations,
        original_input_evidence=[dict(identity=Path(name).name,**pin) for name,pin in inputs.items()])
    write_json(target/"readiness.json",readiness)
    if include_plot:
        from src.workflow.pre_spatial_plot import save_pre_spatial_overview
        save_pre_spatial_overview(case,temporal,weather,target/"scientific_overview.png")
    return readiness


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="command", required=True)
    info = subs.add_parser("case-info")
    info.add_argument("--case", required=True)
    preflight = subs.add_parser("preflight")
    preflight.add_argument("--case", required=True)
    preflight.add_argument("--legacy-daily-dir", type=Path, help="Explicit legacy directory with gimYYYYDDD.npz files; no provider auto-discovery")
    preflight.add_argument("--daily-files", type=Path, nargs="*", default=[])
    preflight.add_argument("--output", type=Path, required=True)
    preflight.add_argument("--prepare-native-inputs", action="store_true", help="Validate A/D input preparation without running either detector")
    preflight.add_argument("--history-file", type=Path)
    preflight.add_argument("--history-start")
    preflight.add_argument("--history-end")
    preflight.add_argument("--history-latitude", type=float)
    preflight.add_argument("--history-longitude", type=float)
    temporal = subs.add_parser("prepare-temporal")
    temporal.add_argument("--case", required=True)
    temporal.add_argument("--daily-files", type=Path, nargs="+", required=True)
    temporal.add_argument("--historical-context", type=Path, help="Optional: omit to prepare A independently of unresolved B+C selections")
    temporal.add_argument("--evidence-root", type=Path, required=True)
    temporal.add_argument("--output-dir", type=Path, required=True)
    temporal.add_argument("--researcher-reviewed-settings", action="store_true")
    history = subs.add_parser("historical-bc")
    history.add_argument("--case", required=True)
    history.add_argument("--tec", type=Path, required=True)
    history.add_argument("--catalog", type=Path, required=True)
    history.add_argument("--output", type=Path, required=True)
    history.add_argument("--strategy", choices=("pre_event_only", "retrospective_holdout"), required=True)
    history.add_argument("--rationale", required=True)
    history.add_argument("--researcher-reviewed-settings", action="store_true")
    history.add_argument("--accept-declared-utc-timeline", action="store_true")
    history.add_argument("--retrospective-reviewed", action="store_true")
    integration = subs.add_parser("assemble-pre-spatial",help="Join saved A, optional B+C and weather evidence; no science execution")
    integration.add_argument("--case",required=True)
    integration.add_argument("--temporal-evidence",type=Path,required=True)
    integration.add_argument("--space-weather-evidence",type=Path,required=True)
    integration.add_argument("--historical-context",type=Path)
    integration.add_argument("--evidence-root",type=Path,required=True)
    integration.add_argument("--output-dir",type=Path,required=True)
    integration.add_argument("--plot",action="store_true",help="Save an overview from original epochs and weather export bins")
    args = parser.parse_args(argv)
    case = load_case(args.case)
    if args.command == "case-info":
        print(canonical(dict(configuration=case.to_dict(), configuration_sha256=case.sha256, required_tec_window=case.required_tec_window)))
    elif args.command == "preflight":
        if args.output.exists():
            raise FileExistsError("Preflight output must be fresh")
        files = list(args.daily_files)
        missing = []
        if args.legacy_daily_dir is not None:
            if files:
                parser.error("Choose explicit daily files or a legacy directory")
            start, end = (utc(case.required_tec_window[key]).date() for key in ("start_utc", "end_utc"))
            for index in range((end-start).days+1):
                day = start+timedelta(days=index)
                path = args.legacy_daily_dir / f"gim{day.year}{day.timetuple().tm_yday:03d}.npz"
                if path.is_file():
                    files.append(path)
                else:
                    missing.append(path.name)
        report = validate_native_case_inputs(case, files) if args.prepare_native_inputs else preflight_tec_inputs(case, files)
        report["missing_named_inputs"] = missing
        if args.history_file is not None:
            if any(value is None for value in (args.history_start,args.history_end,args.history_latitude,args.history_longitude)):
                parser.error("Historical NPY preflight requires explicit period and point declarations")
            report["historical_source"] = preflight_original_history(args.history_file,start_date=args.history_start,end_date=args.history_end,
                declared_point=dict(latitude=args.history_latitude,longitude=args.history_longitude),
                confirmed_reference=case.to_dict()["historical"]["tec_reference"])
        args.output.parent.mkdir(parents=True,exist_ok=True)
        write_json(args.output,report)
        print(args.output)
    elif args.command == "prepare-temporal":
        print(canonical(prepare_temporal(case,args.daily_files,args.historical_context,args.evidence_root,args.output_dir,
                                         settings_reviewed=args.researcher_reviewed_settings)))
    elif args.command == "assemble-pre-spatial":
        print(canonical(assemble_pre_spatial(case,args.temporal_evidence,args.space_weather_evidence,args.evidence_root,args.output_dir,
                                            historical_context=args.historical_context,include_plot=args.plot)))
    else:
        print(prepare_history(case,args.tec,args.catalog,args.output,strategy=args.strategy,rationale=args.rationale,
                              settings_reviewed=args.researcher_reviewed_settings, declared_utc_timeline=args.accept_declared_utc_timeline,
                              retrospective_reviewed=args.retrospective_reviewed))


if __name__ == "__main__":
    main()
