"""Bounded native observation pages and strict complete-parent receipts.

Read saved A evidence only. No detector, interpolation, selection or D execution.
The assessment validator independently rebuilds each receipt from pinned inputs.
"""
from datetime import timedelta
import hashlib
import math

from src.workflow.scientific_case import canonical, utc, framework_resolution
from src.workflow.window_sensitivity import bounds
from src.workflow.window_planning import aggregate_temporal_days
from src.data.gim_cadence import align_native_window

PAGE_OBSERVATIONS = 84
MAX_PARENT_HOURS = 744
LABELS = ("positive", "negative", "valid_normal", "unclassifiable", "missing_timestamp")


def inspect_page(evidence, args):
    """Keep full parent boundaries; page only the observation rows."""
    w = bounds({k: args[k] for k in ("start_utc", "end_utc")})
    coverage = evidence.bundle["analysis_coverage"]
    if (w["inclusive_hours"] > MAX_PARENT_HOURS or w["start_utc"] < coverage["start_utc"]
            or w["end_utc"] > coverage["end_utc"]):
        raise ValueError("Parent window exceeds bounded saved coverage")
    index = args["page_index"]
    if type(index) is not int or index < 0:
        raise ValueError("Page index must be a non-negative integer")
    temporal = evidence.temporal
    key = "observations" if temporal["schema_version"] == 2 else "hourly"
    rows = [{k: r[k] for k in ("timestamp_utc", "classification", "anomaly_code")}
        for r in temporal[key] if w["start_utc"] <= r["timestamp_utc"] <= w["end_utc"]]
    resolution = framework_resolution(evidence.case_config, "A")
    alignment = align_native_window(utc(w["start_utc"]).replace(tzinfo=None),
        utc(w["end_utc"]).replace(tzinfo=None), resolution["cadence_hours"], policy=resolution["alignment_policy"])
    count = math.ceil(len(rows) / PAGE_OBSERVATIONS)
    if not count or index >= count:
        raise ValueError("Page index outside parent")
    daily = [d for d in aggregate_temporal_days(temporal)
        if w["start_utc"][:10] <= d["date_utc"] <= w["end_utc"][:10]]
    daily = [dict(d, positive_day_qualifies=d["quality_complete"] and d["positive"] > 0 and d["negative"] == 0,
                  negative_day_qualifies=d["quality_complete"] and d["negative"] > 0 and d["positive"] == 0) for d in daily]
    parent = dict(window=w, native_alignment=alignment,
        counts={label: sum(r["classification"] == label for r in rows) for label in LABELS},
        saved_observation_count=len(rows), daily_observations=daily,
        daily_scope="Full saved UTC days intersecting parent; partial parent edge days are not asserted complete",
        quality=dict(all_rows_classifiable=all(r["classification"] not in ("unclassifiable", "missing_timestamp") for r in rows),
            expected_native_observations=alignment["observation_count"],
            saved_epoch_count_complete=len(rows) == alignment["observation_count"],
            upstream_observation_quality="See pinned temporal provenance; classifications do not establish physical source quality"),
        temporal_interpolation="none", framework_scope="A_only_no_spatial_execution",
        case_id=evidence.case_config.case_id, case_configuration_sha256=evidence.case_config.sha256,
        source=dict(evidence.case_bundle["artifacts"]["temporal"]))
    return dict(record_type="native_temporal_window_page", parent=parent,
        parent_id=hashlib.sha256(canonical(parent).encode()).hexdigest(),
        page=dict(index=index, count=count, maximum_observations=PAGE_OBSERVATIONS),
        observations=rows[index * PAGE_OBSERVATIONS:(index + 1) * PAGE_OBSERVATIONS],
        parent_inspection_status="partial_page; all pages must be inspected and cited for complete parent support")


def complete_parents(results, evidence):
    """Return {normalized bounds: set(result IDs)} only for exact, gapless unions.

    Rebuild from the current independently pinned temporal artifact. This rejects
    wrong source/case, tampered metadata, duplicated pages/epochs, missing pages,
    altered counts and fabricated completion claims, rather than trusting flags.
    """
    groups = {}
    for rid, result in results.items():
        data = result.get("data", {})
        if result.get("ok") is True and data.get("record_type") == "native_temporal_window_page":
            groups.setdefault(data.get("parent_id"), []).append((rid, data))
    complete = {}
    for entries in groups.values():
        try:
            parent = entries[0][1]["parent"]
            window = bounds(parent["window"])
            pages, ids, valid = {}, set(), True
            for rid, data in entries:
                i = data["page"]["index"]
                expected = inspect_page(evidence, dict(start_utc=window["start_utc"], end_utc=window["end_utc"], page_index=i))
                if getattr(evidence, "polarity_aligned", False):
                    from .polarity_context import approved_context, present
                    # Reconstruct host authority metadata independently of the page.
                    expected = present(expected, "inspect_temporal_window_page", approved_context(evidence))
                # Tool envelope metadata is host-added, never part of a receipt.
                payload = {k: v for k, v in data.items() if k not in ("case_id", "evidence_nature")}
                if canonical(payload) != canonical(expected) or i in pages:
                    valid = False
                    break
                pages[i] = data
                ids.add(rid)
            count = entries[0][1]["page"]["count"]
            if not valid or set(pages) != set(range(count)):
                continue
            epochs = [r["timestamp_utc"] for i in range(count) for r in pages[i]["observations"]]
            align = parent["native_alignment"]
            first = utc(align["first_native_epoch_utc"])
            expected_epochs = [(first + timedelta(hours=i * align["cadence_hours"])).strftime("%Y-%m-%dT%H:%M:%SZ")
                for i in range(align["observation_count"])]
            if epochs == expected_epochs and len(epochs) == len(set(epochs)):
                complete[canonical(window)] = ids
        except (KeyError, TypeError, ValueError, AttributeError, IndexError):
            continue
    return complete
