"""Read-only, standard-library loader for saved Scientific Agent runs.

This is a PRESENTATION adapter, not an evidence validator or model runner.
Never execute, unpickle, or import artifacts from the supplied directory.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

MAX_JSON_BYTES = 16 * 1024 * 1024
MAX_STEPS = 128
MAX_DRAFTS = 6


def validation_filenames(root: Path) -> tuple[str, ...]:
    """Enumerate only fixed validation basenames, with bounded discovery."""
    names = []
    for i, path in enumerate(root.iterdir()):
        if i >= 256:
            raise ReplayError('Replay directory entry limit exceeded')
        if path.name.startswith('draft_') and path.name.endswith('.validation.json'):
            match = re.fullmatch(r'draft_([0-9]{2})\.validation\.json', path.name)
            if not match or int(match[1]) >= MAX_DRAFTS:
                raise ReplayError('Invalid draft validation filename')
            names.append(path.name)
    return tuple(sorted(names))


def _pairs(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ReplayError('Duplicate JSON key')
        result[key] = value
    return result


class ReplayError(ValueError):
    """An unsafe, missing, or malformed replay artifact."""


def _load_json(path: Path, *, required: bool = False, expected_type: type = dict) -> Any:
    if path.is_symlink():
        raise ReplayError(f'Not a regular file: {path.name}')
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
            value = json.load(handle, object_pairs_hook=_pairs)
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ReplayError(f"Cannot read JSON file: {path.name}") from exc
    if type(value) is not expected_type:
        raise ReplayError(f"Unexpected JSON root in: {path.name}")
    return value


def _check_pilot(pilot, record, assessment, trace, modern):
    """Recognize the frozen v1 pilot format, not authorization or authenticity.

    Historical files have no signed run identifier. Bind their complete outcome,
    model, frozen fixture identity, counters and evidence events to this replay.
    A coordinated rewrite of all artifacts cannot be authenticated here.
    """
    fixture = pilot.get('fixture', {})
    model = record.get('model', {})
    if type(fixture) is not dict or type(model) is not dict:
        raise ReplayError('Malformed synthetic pilot metadata')
    fixture_hash = '6c2dce92c5e7b4fa4fc72ec75063413c2938508ef25761e8613b64e13931c35e'
    expected = {k: v for k, v in record.items() if k not in ('model', 'sources')}
    calls = [c for step in trace for c in step['calls']]
    retrievals = [step for step in trace if any(
        c['name'] != 'submit_assessment_draft' for c in step['calls'])]
    drafts = sum(c['name'] == 'submit_assessment_draft' for c in calls)
    valid = (
        modern and pilot.get('synthetic_only') is True and
        pilot.get('outcome') == assessment and expected == assessment and
        pilot.get('model') == model and
        fixture.get('fixture_sha256') == fixture_hash and fixture.get('fixture_bytes') == 2033 and
        record.get('sources') == {'synthetic_fixture': {'sha256': fixture_hash, 'size_bytes': 2033}} and
        model.get('provider') == 'ollama' and model.get('inference_location') == 'local' and
        type(model.get('live')) is bool and
        type(pilot.get('requests')) is int and pilot['requests'] == len(trace) and 1 <= len(trace) <= 4 and
        all(len(step['calls']) == 1 for step in trace) and
        type(pilot.get('draft_calls')) is int and pilot['draft_calls'] == drafts and drafts <= 2 and
        type(pilot.get('retrievals')) is int and pilot['retrievals'] == len(retrievals) <= 2 and
        pilot.get('stop_reason') == assessment.get('stop_reason') and
        assessment.get('model_requests') == len(trace) and
        all(x.get(k) is False for x in (pilot, record, assessment, model)
            for k in ('scientific_approval', 'execution_eligible'))
    )
    if not valid:
        raise ReplayError('Synthetic pilot metadata does not match saved run')
    limits = pilot.get('limits')
    if type(limits) is not dict or limits != model.get('pilot_limits'):
        raise ReplayError('Inconsistent synthetic pilot limits')
    ceilings = dict(retrievals=2, revisions=1, requests=4, raw_result_bytes=768,
                    cumulative_raw_result_bytes=1536, view_bytes=1536, cumulative_view_bytes=3072,
                    draft_bytes=8192, feedback_bytes=1024, history_bytes=32768, request_bytes=30000,
                    response_bytes=24576, assistant_content_bytes=512,
                    num_ctx=40960, num_predict=8192, timeout_seconds=180)
    if set(limits) != set(ceilings) or any(
            type(limits[k]) is not int or not 0 < limits[k] <= cap for k, cap in ceilings.items()):
        raise ReplayError('Unsupported synthetic pilot limits')
    events = pilot.get('events')
    if type(events) is not list or len(events) != len(retrievals):
        raise ReplayError('Missing synthetic pilot evidence events')
    raw_total = view_total = 0
    allowed = {'get_evidence_inventory', 'get_temporal_summary', 'inspect_anomaly_interval',
               'get_historical_context', 'list_candidate_windows'}
    for i, (event, step) in enumerate(zip(events, retrievals), 1):
        result = step.get('result')
        data = result.get('data') if type(result) is dict else None
        if (type(event) is not dict or type(data) is not dict or
                event.get('result_id') != f'R{i}' or event.get('tool') != step['calls'][0]['name'] or
                event.get('tool') not in allowed or result.get('sources') != [] or
                result.get('ok') is not True or data.get('evidence_nature') != 'fabricated_synthetic_only' or
                any(data.get(k) is not False for k in ('scientific_approval', 'execution_eligible'))):
            raise ReplayError('Synthetic pilot evidence linkage mismatch')
        raw_bytes = len(json.dumps(result, ensure_ascii=False, sort_keys=True,
                                   separators=(',', ':')).encode('utf-8'))
        if (type(event.get('raw_bytes')) is not int or event['raw_bytes'] != raw_bytes or
                raw_bytes > limits['raw_result_bytes'] or type(event.get('view_bytes')) is not int or
                not 0 < event['view_bytes'] <= limits['view_bytes']):
            raise ReplayError('Synthetic pilot evidence sizes mismatch')
        raw_total += raw_bytes
        view_total += event['view_bytes']
    if (pilot.get('raw_result_bytes') != raw_total or pilot.get('view_bytes') != view_total or
            raw_total > limits['cumulative_raw_result_bytes'] or view_total > limits['cumulative_view_bytes']):
        raise ReplayError('Synthetic pilot cumulative sizes mismatch')
    audit = pilot.get('audit')
    if type(audit) is not list or len(audit) != len(trace):
        raise ReplayError('Missing synthetic pilot admission records')
    for i, row in enumerate(audit, 1):
        if type(row) is not dict or row.get('request') != i or any(
                type(row.get(k)) is not int or not 0 <= row[k] <= limits[k]
                for k in ('history_bytes', 'request_bytes', 'feedback_bytes')) or (
                type(row.get('admission_units')) is not int or not 0 < row['admission_units'] <= limits['num_ctx']):
            raise ReplayError('Malformed synthetic pilot admission record')


@dataclass(frozen=True)
class ReplayRun:
    directory: Path
    trace: tuple[dict[str, Any], ...]
    record: dict[str, Any]
    assessment: dict[str, Any]
    validation: dict[str, Any] | None
    outcome: dict[str, Any] | None
    validations: tuple[dict[str, Any], ...] = ()
    final_draft_id: int | None = None
    validation_state: str = 'unknown'
    pilot: dict[str, Any] | None = None

    @property
    def synthetic_kind(self) -> str:
        if self.pilot is not None:
            if self.record['model'].get('live') is True:
                return 'live_synthetic_pilot' if self.recorded_completion else 'unconfirmed_synthetic_pilot'
            return 'offline_synthetic_pilot'
        return ('scripted_synthetic_demo' if self.record.get('evidence_nature') == 'synthetic_demo'
                else 'ordinary_record')

    @property
    def synthetic_only(self) -> bool:
        return self.synthetic_kind != 'ordinary_record'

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
    def recorded_completion(self) -> bool:
        # Recorded calls plus positive output usage corroborate completion;
        # provider declarations are still not independent identity verification.
        output_counts = ('eval_count', 'output_tokens', 'completion_tokens')
        return any(step.get('calls') and type(step.get('usage')) is dict and
                   any(type(step['usage'].get(k)) is int and step['usage'][k] > 0
                       for k in output_counts) for step in self.trace)

    @property
    def live_label(self) -> str:
        model = self.record.get("model") or {}
        if not isinstance(model, dict):
            return 'Unknown provider (recorded)'
        provider, live, location = model.get('provider'), model.get('live'), model.get('inference_location')
        completed = self.recorded_completion
        if provider == 'ollama' and location == 'local':
            if live is True:
                return ('Local Ollama inference (recorded)' if completed
                        else 'Local Ollama configured (completion unverified)')
            if live is False:
                return 'Offline Ollama transport/test (recorded)'
        if provider == 'openai' and location in (None, 'cloud'):
            if live is True:
                return ('OpenAI inference (recorded)' if completed
                        else 'OpenAI configured (completion unverified)')
            if live is False:
                return 'Offline OpenAI client/test (recorded)'
        if provider == 'fake' and live is False:
            return 'Scripted FakeModel / offline run (recorded)'
        if live is False:
            return 'Offline / scripted (provider unknown; recorded)'
        return 'Unknown provider (completion unverified; recorded)'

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
    names = validation_filenames(root)
    validations = []
    for name in names:
        value = _load_json(root / name, required=True)
        index = int(name[6:8])
        if type(value.get('validated')) is not bool or type(value.get('validation_issues')) is not list:
            raise ReplayError('Malformed draft validation')
        if 'draft' in value and (type(value['draft']) is not int or value['draft']!=index):
            raise ReplayError('Draft validation identity mismatch')
        if value['validated'] and (value['validation_issues'] or value.get('decision', 'validated') != 'validated'):
            raise ReplayError('Conflicting draft verdict')
        validations.append(dict(filename=name, draft=index, record=value))
    validation, final_id, state = None, None, 'unknown'
    modern = any('drafts' in x or 'best_valid_draft' in x for x in (record, assessment))
    if modern:
        keys = ('drafts', 'best_valid_draft', 'status', 'stop_reason', 'final_assessment_submissions', 'assessment')
        if any(k not in record or k not in assessment or record[k] != assessment[k] for k in keys):
            raise ReplayError('Conflicting or incomplete Controller outcome')
        if type(record['final_assessment_submissions']) is not int:
            raise ReplayError('Malformed final submission count')
        rows = record['drafts']
        if type(rows) is not list or len(rows) != len(validations) or len(rows) > MAX_DRAFTS:
            raise ReplayError('Missing or excessive draft validation records')
        for i, (row, loaded) in enumerate(zip(rows, validations)):
            if (type(row) is not dict or type(row.get('draft')) is not int or row['draft'] != i or
                    loaded['draft'] != i or row != loaded['record']):
                raise ReplayError('Controller draft linkage mismatch')
        final = record['best_valid_draft']
        if final is not None:
            if (type(final) is not int or not 0 <= final < len(rows) or not rows[final]['validated'] or
                    any(row['validated'] for row in rows[:final]) or
                    final != len(rows)-1 or record['status'] != 'ready_for_human_review' or
                    record['stop_reason'] != 'validated' or record['final_assessment_submissions'] != 1 or
                    type(assessment.get('assessment')) is not dict or not assessment['assessment'] or
                    sum(c['name'] == 'submit_assessment_draft' for s in trace for c in s['calls']) != len(rows)):
                raise ReplayError('Inconsistent final draft identity/outcome')
            final_id, validation, state = final, rows[final], 'controller_selected_final'
        else:
            if record['status'] == 'ready_for_human_review' or record['final_assessment_submissions'] != 0:
                raise ReplayError('Missing final draft identity')
            state = 'no_validated_final'
    elif len(validations) == 1:
        validation, state = validations[0]['record'], 'legacy_single_unlinked'
    elif validations:
        state = 'unknown_unlinked_multiple'
    pilot = _load_json(root / 'pilot_record.json')
    if pilot is not None:
        _check_pilot(pilot, record, assessment, trace, modern)
    # The final live launcher stores this small outcome immediately beside its run folder.
    outcome = _load_json(root.parent / (root.name + ".process_outcome.json"))
    if outcome is None:
        outcome = _load_json(root / "process_outcome.json")
    return ReplayRun(root, tuple(trace), record, assessment, validation, outcome,
                     tuple(validations), final_id, state, pilot)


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
