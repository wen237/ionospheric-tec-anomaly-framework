"""Read-only, standard-library loader for saved Scientific Agent runs.

This is a PRESENTATION adapter, not an evidence validator or model runner.
Never execute, unpickle, or import artifacts from the supplied directory.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

MAX_JSON_BYTES = 16 * 1024 * 1024
MAX_STEPS = 128


class ReplayError(ValueError):
    """An unsafe, missing, or malformed replay artifact."""


def _load_json(path: Path, *, required: bool = False, expected_type: type = dict) -> Any:
    if not path.exists():
        if required:
            raise ReplayError(f"Required file missing: {path.name}")
        return None
    if not path.is_file() or path.is_symlink():
        raise ReplayError(f"Not a regular file: {path.name}")
    if path.stat().st_size > MAX_JSON_BYTES:
        raise ReplayError(f"File exceeds {MAX_JSON_BYTES} bytes: {path.name}")
    try:
        with path.open("r", encoding="utf-8") as handle:
            value = json.load(handle)
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ReplayError(f"Cannot read JSON file: {path.name}") from exc
    if type(value) is not expected_type:
        raise ReplayError(f"Unexpected JSON root in: {path.name}")
    return value


@dataclass(frozen=True)
class ReplayRun:
    directory: Path
    trace: tuple[dict[str, Any], ...]
    record: dict[str, Any]
    assessment: dict[str, Any]
    validation: dict[str, Any] | None
    outcome: dict[str, Any] | None

    @property
    def status(self) -> str:
        return str(self.record.get("status", self.assessment.get("status", "unknown")))

    @property
    def model_label(self) -> str:
        model = self.record.get("model") or {}
        if not isinstance(model, dict):
            return "Unknown"
        return str(model.get("model") or "Unknown")

    @property
    def live_label(self) -> str:
        model = self.record.get("model") or {}
        if not isinstance(model, dict) or type(model.get("live")) is not bool:
            return "Unspecified"
        return "Live API (recorded)" if model["live"] else "Offline / scripted (recorded)"

    @property
    def retrieved_tools(self) -> int:
        return sum(
            len([c for c in step["calls"] if c["name"] != "submit_assessment_draft"])
            for step in self.trace
        )

    @property
    def draft_count(self) -> int:
        return sum(
            len([c for c in step["calls"] if c["name"] == "submit_assessment_draft"])
            for step in self.trace
        )

    @property
    def declared_uninterrupted(self) -> bool | None:
        if self.outcome is None or type(self.outcome.get("uninterrupted_workflow_verified")) is not bool:
            return None
        return self.outcome["uninterrupted_workflow_verified"]


def load_replay(directory: str | Path) -> ReplayRun:
    """Read only explicitly named files from a local researcher-selected directory."""
    root = Path(directory).expanduser()
    if not root.is_dir():
        raise ReplayError("Choose an existing local run directory")
    if root.is_symlink():
        raise ReplayError("Symlinked run directories are not accepted")
    root = root.resolve()
    trace = _load_json(root / "agent_trace.json", required=True, expected_type=list)
    if len(trace) > MAX_STEPS:
        raise ReplayError("Trace contains too many steps")
    for i, step in enumerate(trace, 1):
        if not isinstance(step, dict) or not isinstance(step.get("calls"), list):
            raise ReplayError(f"Malformed trace at step {i}")
        if any(not isinstance(c, dict) or not isinstance(c.get("name"), str) for c in step["calls"]):
            raise ReplayError(f"Malformed tool call at step {i}")
    record = _load_json(root / "run_record.json") or {}
    assessment = _load_json(root / "scientific_assessment.json") or {}
    validation = _load_json(root / "draft_00.validation.json")
    # The final live launcher stores this small outcome immediately beside its run folder.
    outcome = _load_json(root.parent / (root.name + ".process_outcome.json"))
    if outcome is None:
        outcome = _load_json(root / "process_outcome.json")
    return ReplayRun(root, tuple(trace), record, assessment, validation, outcome)


def step_details(step: dict[str, Any]) -> dict[str, Any]:
    """Return safe summary fields; never expose the raw Assessment Draft arguments."""
    calls = step["calls"]
    summaries = []
    for call in calls:
        name = call["name"]
        if name == "submit_assessment_draft":
            parameters: Any = "Draft content intentionally omitted from timeline"
        else:
            try:
                parameters = json.loads(call.get("arguments", "{}"))
            except (json.JSONDecodeError, TypeError):
                parameters = "Invalid/unavailable JSON arguments"
        summaries.append({"tool": name, "parameters": parameters})
    result = step.get("result")
    data = result.get("data", {}) if isinstance(result, dict) else {}
    return {
        "turn": step.get("turn"),
        "phase": step.get("phase", "unknown"),
        "calls": summaries,
        "tool_result_ok": result.get("ok") if isinstance(result, dict) else None,
        "result_fields": sorted(data) if isinstance(data, dict) else [],
        "sources_count": len(result.get("sources", [])) if isinstance(result, dict) and isinstance(result.get("sources", []), list) else 0,
        "usage": step.get("usage", {}),
    }


def assessment_sections(run: ReplayRun) -> dict[str, Any]:
    value = run.assessment.get("assessment") or run.record.get("assessment") or {}
    return value if isinstance(value, dict) else {}
