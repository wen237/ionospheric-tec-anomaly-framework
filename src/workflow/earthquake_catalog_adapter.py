"""Load a filtered USGS CSV for the existing Framework B+C selector."""

from __future__ import annotations

import argparse
import csv
from dataclasses import dataclass
from datetime import date, datetime, timezone
from datetime import timedelta
from io import BytesIO
from pathlib import Path

import numpy as np

from src.workflow.space_weather_evidence import metadata


LEGACY_EQLIST_COLUMNS = ("year", "month", "day", "hour", "minute", "second",
                        "longitude", "latitude", "depth_km", "magnitude")

from src.statistical_clustering.earthquake_samples import (
    select_earthquake_samples,
)


@dataclass(frozen=True)
class EarthquakeCatalog:
    event_dates: np.ndarray
    magnitudes: np.ndarray
    event_ids: tuple[str, ...]


def load_legacy_earthquake_npy(path, *, columns, time_convention, expected_reference=None):
    """Read the original saved USGS numeric catalog, without refiltering.

    Returns (existing EarthquakeCatalog contract, detailed inspection report).
    The caller must declare the column order and UTC convention established by
    the original exporter. Row references identify file records, not USGS IDs.
    """
    if tuple(columns) != LEGACY_EQLIST_COLUMNS or time_convention != "UTC":
        raise ValueError("Declare the documented ten-column legacy eqlist schema and UTC")
    path = Path(path)
    raw = path.read_bytes()
    pin = dict(identity=path.parent.name+"/"+path.name, **metadata(raw))
    if expected_reference is not None:
        if any(pin[k] != expected_reference[k] for k in ("identity", "sha256", "size_bytes")):
            raise ValueError("Catalog differs from the researcher-confirmed original source")
        if list(columns) != expected_reference["columns"] or time_convention != expected_reference["time_convention"]:
            raise ValueError("Catalog schema differs from its confirmed source declaration")
    values = np.load(BytesIO(raw), allow_pickle=False)
    if (not isinstance(values, np.ndarray) or values.ndim != 2 or values.shape[1] != 10
            or not len(values) or values.dtype.kind not in "fiu" or not np.isfinite(values).all()):
        raise ValueError("Original earthquake catalog must be a finite numeric (events,10) NPY")
    if not np.equal(values[:, :5], np.floor(values[:, :5])).all():
        raise ValueError("Catalog calendar fields through minute must be integers")
    if np.any((values[:, 5] < 0) | (values[:, 5] >= 60)):
        raise ValueError("Invalid catalog seconds")
    if np.any(abs(values[:, 6]) > 180) or np.any(abs(values[:, 7]) > 90):
        raise ValueError("Invalid documented longitude/latitude coordinates")
    events, dates, ids = [], [], []
    for index, row in enumerate(values):
        try:
            stamp = datetime(*map(int,row[:5]),tzinfo=timezone.utc) + timedelta(seconds=float(row[5]))
        except (ValueError, OverflowError) as exc:
            raise ValueError(f"Invalid earthquake timestamp at source row {index}") from exc
        identity = f"eqlist:{pin['sha256']}:row:{index}"
        dates.append(stamp.date())
        ids.append(identity)
        events.append(dict(source_row=index, event_id=identity, time_utc=stamp.isoformat().replace("+00:00","Z"),
            longitude=float(row[6]), latitude=float(row[7]), depth_km=float(row[8]), magnitude=float(row[9]),
            stored_second=float(row[5])))
    if metadata(path.read_bytes()) != {k:pin[k] for k in ("sha256","size_bytes")}:
        raise ValueError("Original earthquake catalog changed during inspection")
    report = dict(record_type="saved_earthquake_catalog_inspection",schema_version=1,
        source=pin, shape=list(values.shape),dtype=str(values.dtype),columns=list(columns),time_convention="UTC",
        events=events,event_count=len(events),unique_utc_dates=len(set(dates)),
        first_date_utc=min(dates).isoformat(),last_date_utc=max(dates).isoformat(),
        observed_coordinate_extent=dict(longitude_min=float(values[:,6].min()),longitude_max=float(values[:,6].max()),
            latitude_min=float(values[:,7].min()),latitude_max=float(values[:,7].max())),
        magnitude_range=[float(values[:,9].min()),float(values[:,9].max())],
        depth_km_range=[float(values[:,8].min()),float(values[:,8].max())],
        daily_representative_consistency="one record per UTC date" if len(set(dates))==len(dates) else "duplicate dates require researcher review",
        original_event_ids="not stored; file SHA and source row provide trace references",
        original_query_bounds="not recovered; observed coordinate extrema are not query filters",
        original_fractional_second_precision="stored numeric seconds preserved; upstream exporter precision is not independently verified",
        filters_applied_by_adapter=[],source_integrity_verified_after_read=True)
    return EarthquakeCatalog(np.array(dates,dtype=object),values[:,-1].astype(float,copy=True),tuple(ids)), report


def load_usgs_earthquake_csv(path: str | Path) -> EarthquakeCatalog:
    """Preserve each USGS event's UTC date and magnitude without re-filtering."""
    path = Path(path)
    dates, magnitudes, ids = [], [], []

    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        required = {"event_id", "time_utc", "magnitude"}
        if not reader.fieldnames or not required.issubset(reader.fieldnames):
            raise ValueError(f"CSV missing columns: {sorted(required)}")

        for line, row in enumerate(reader, 2):
            try:
                event_id = row["event_id"].strip()
                if not event_id:
                    raise ValueError("empty event_id")
                stamp = row["time_utc"].strip().replace("Z", "+00:00")
                when = datetime.fromisoformat(stamp)
                if when.tzinfo is None:
                    raise ValueError("UTC timestamp lacks timezone")
                mag = float(row["magnitude"])
                if not np.isfinite(mag):
                    raise ValueError("non-finite magnitude")
            except (AttributeError, TypeError, ValueError) as exc:
                raise ValueError(f"Invalid CSV row {line}: {exc}") from exc

            ids.append(event_id)
            dates.append(when.astimezone(timezone.utc).date())
            magnitudes.append(mag)

    if not dates:
        raise ValueError("Earthquake catalog contains no events")
    if len(set(ids)) != len(ids):
        raise ValueError("Duplicate USGS event IDs")

    return EarthquakeCatalog(
        event_dates=np.asarray(dates, dtype=object),
        magnitudes=np.asarray(magnitudes, dtype=np.float64),
        event_ids=tuple(ids),
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate Afghanistan USGS catalog for Framework B+C")
    parser.add_argument("--catalog", type=Path, required=True)
    args = parser.parse_args()

    catalog = load_usgs_earthquake_csv(args.catalog)
    selected = select_earthquake_samples(
        event_dates=catalog.event_dates,
        magnitudes=catalog.magnitudes,
        analysis_start=date(1999, 1, 1),
        analysis_end=date(2021, 12, 31),
        minimum_magnitude=6.0,
        observation_days=30,
        reference_days=15,
    )
    print(f"Filtered USGS CSV events : {len(catalog.event_dates)}")
    print(f"Framework B+C M>=6      : {len(selected.selected_dates)}")
    print(f"First selected event     : {min(selected.selected_dates)}")
    print(f"Last selected event      : {max(selected.selected_dates)}")
    if len(catalog.event_dates) != 741 or len(selected.selected_dates) != 74:
        raise SystemExit("FAIL: event counts differ from the Afghanistan baseline")
    print("PASS: Modern USGS catalog is ready for Framework B+C")


if __name__ == "__main__":
    main()
