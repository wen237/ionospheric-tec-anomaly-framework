"""Independent local Human Review annotations for a previously saved Agent replay.

This module never edits or approves Agent/scientific artifacts. A sidecar is an
exportable reviewer opinion, NOT a validation result or execution authorization.
Only fixed replay artifact file names are hashed; their contents are not exported.
"""

from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import uuid4

from src.agent.replay_view import MAX_JSON_BYTES, ReplayRun, validation_filenames, load_replay, ReplayError

LEGACY_SCHEMA_VERSION = "scientific_agent_human_review_v1"
SCHEMA_VERSION = "scientific_agent_human_review_v2"
EVIDENCE_STATUSES = (
    "not_reviewed", "supported", "partially_supported", "insufficient_evidence",
    "contradictory_evidence", "not_applicable",
)
EVIDENCE_DIMENSIONS = (
    "temporal_evidence", "statistical_evidence", "spatial_evidence",
    "space_weather", "cross_framework_consistency",
)
NOTE_FIELDS = (
    "supporting_evidence", "contradictory_evidence_and_alternative_explanations",
    "scientific_limitations", "recommended_next_steps",
)
ALLOWED_DISPOSITIONS = (
    "undetermined",
    "needs_additional_evidence",
    "not_supported_by_inspected_evidence",
    "potentially_supported_with_limitations",
    "supported_under_explicit_researcher_criteria",
    "training_only",
)
# Historical completion checks: retained only for read-only v1 exports.
CHECKS = (
    "source_and_case_identity_checked",
    "observational_claims_and_fact_ids_reviewed",
    "confounding_factors_considered",
    "interpretation_limits_considered",
    "new_experiment_requires_separate_authorization",
)
REVIEW_SOURCE_FILES = (
    "agent_trace.json",
    "run_record.json",
    "scientific_assessment.json",
    "draft_00.validation.json",
)
OUTCOME_SUFFIX = ".process_outcome.json"
MAX_NOTE = 4000
MAX_SHORT = 120


class ReviewError(ValueError):
    """Invalid review inputs or changed/unsafe replay artifacts."""


def _digest(path: Path) -> dict[str, Any]:
    """Hash only a known, bounded regular file; never trust external paths here."""
    try:
        if path.is_symlink() or not path.is_file():
            raise ReviewError(f"Unsafe or missing review source: {path.name}")
        size = path.stat().st_size
        if size > MAX_JSON_BYTES:
            raise ReviewError(f"Review source exceeds maximum size: {path.name}")
        value = hashlib.sha256()
        with path.open("rb") as handle:
            while chunk := handle.read(1024 * 1024):
                value.update(chunk)
        if path.stat().st_size != size:
            raise ReviewError(f"Review source changed during read: {path.name}")
    except OSError as exc:
        raise ReviewError(f"Cannot identify review source: {path.name}") from exc
    return {"sha256": value.hexdigest(), "size_bytes": size}


def source_identity(run: ReplayRun) -> dict[str, Any]:
    """Identify the exact saved replay files; this is NOT scientific revalidation.

    Do not follow symlinks and do not capture the parent absolute path in exports.
    A returned digest merely describes the saved source bytes.
    """
    root = run.directory
    if root.is_symlink() or not root.is_dir():
        raise ReviewError("Review run folder is not a regular directory")
    entries: dict[str, Any] = {}
    try:
        validations = validation_filenames(root)
    except (ReplayError, OSError) as exc:
        raise ReviewError('Cannot enumerate bounded draft validation sources') from exc
    for filename in dict.fromkeys((*REVIEW_SOURCE_FILES, *validations, 'pilot_record.json')):
        p = root / filename
        if p.is_symlink():
            raise ReviewError(f"Symlinked review source is not allowed: {filename}")
        if p.exists():
            entries[filename] = _digest(p)
    # Process outcome is associated with this specific launcher-style run folder.
    outside = root.parent / (root.name + OUTCOME_SUFFIX)
    inside = root / "process_outcome.json"
    if outside.is_symlink() or inside.is_symlink():
        raise ReviewError("Symlinked process outcome is not allowed")
    if outside.exists():
        entries["process_outcome.json (adjacent)"] = _digest(outside)
    elif inside.exists():
        entries["process_outcome.json"] = _digest(inside)
    if "agent_trace.json" not in entries:
        raise ReviewError("Required original trace is missing")
    canonical = json.dumps(entries, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return {
        "artifact_digests": entries,
        "replay_fingerprint_sha256": hashlib.sha256(canonical).hexdigest(),
        "notice": "Saved replay-file identity only; original scientific evidence hashes and validation are NOT recomputed.",
    }


def _line(value: Any, name: str, limit: int, *, required: bool = False) -> str:
    if type(value) is not str:
        raise ReviewError(f"{name} must be text")
    value = value.strip()
    if len(value) > limit or "\x00" in value:
        raise ReviewError(f"{name} is too long or contains a forbidden character")
    if required and not value:
        raise ReviewError(f"{name} is required")
    return value


def prepare_review(
    run: ReplayRun,
    values: dict[str, Any],
    *,
    loaded_identity: dict[str, Any] | None,
    created_at: str | None = None,
    review_id: str | None = None,
) -> dict[str, Any]:
    """Build export-only review from an unchanged saved run and explicit human input.

    No changes are made to any source file, controller status, science or models.
    """
    if not isinstance(values, dict):
        raise ReviewError("Review form must be a mapping")
    if not isinstance(loaded_identity, dict):
        raise ReviewError("No loaded run identity is available")
    actual_identity = source_identity(run)
    if actual_identity != loaded_identity:
        raise ReviewError("Saved run files changed since loading; reload the run before reviewing")
    try:
        if load_replay(run.directory) != run:
            raise ReviewError('Replay state changed; reload before reviewing')
    except ReplayError as exc:
        raise ReviewError('Replay records inconsistent; reload before reviewing') from exc

    reviewer = _line(values.get("reviewer", ""), "Reviewer", MAX_SHORT, required=True)
    disposition = values.get("disposition")
    if disposition not in ALLOWED_DISPOSITIONS:
        raise ReviewError("Unknown human reviewer disposition")
    synthetic = run.synthetic_only
    if synthetic and disposition != "training_only":
        raise ReviewError("Synthetic training walkthrough can only produce training_only reviews")
    if not synthetic and disposition == "training_only":
        raise ReviewError("training_only is reserved for clearly synthetic walkthroughs")

    notes = {key: _line(values.get(key, ""), key, MAX_NOTE) for key in NOTE_FIELDS}
    rationale = _line(values.get("decision_rationale", ""), "Decision rationale", MAX_NOTE, required=True)
    criteria = _line(values.get("acceptance_criteria", ""), "Explicit acceptance criteria", MAX_NOTE)
    citations = _line(values.get("supporting_citations", ""), "Supporting citations", 1500)
    if disposition == "supported_under_explicit_researcher_criteria" and (not criteria or not citations):
        raise ReviewError("Explicit acceptance criteria and supporting citations are required for this disposition")
    evaluations = values.get("scientific_evidence_evaluation", {})
    if not isinstance(evaluations, dict) or set(evaluations) - set(EVIDENCE_DIMENSIONS):
        raise ReviewError("Unknown scientific evidence evaluation dimensions")
    evaluations = {key: evaluations.get(key, "not_reviewed") for key in EVIDENCE_DIMENSIONS}
    if any(type(value) is not str or value not in EVIDENCE_STATUSES for value in evaluations.values()):
        raise ReviewError("Unknown scientific evidence evaluation status")

    utc = created_at or datetime.now(timezone.utc).isoformat(timespec="seconds")
    if type(utc) is not str or len(utc) > 40 or not utc.endswith(("Z", "+00:00")):
        raise ReviewError("Creation timestamp must be UTC")
    rid = review_id or uuid4().hex
    if not re.fullmatch(r"[0-9a-f]{32}", rid):
        raise ReviewError("Invalid review identifier")

    recorded = {
        "status": run.status,
        "draft_validated": run.validation.get("validated") if run.validation and run.final_draft_id is not None else None,
        "final_draft_id": run.final_draft_id,
        "validation_state": run.validation_state,
        "synthetic_kind": run.synthetic_kind,
        "scientific_approval": run.record.get("scientific_approval", run.assessment.get("scientific_approval")),
        "execution_eligible": run.record.get("execution_eligible", run.assessment.get("execution_eligible")),
        "uninterrupted_workflow_reported": run.declared_uninterrupted,
        "model": run.model_label,
        "model_turns": len(run.trace),
    }
    return {
        "schema_version": SCHEMA_VERSION,
        "review_id": rid,
        "created_at_utc": utc,
        "record_kind": "independent_human_review_sidecar",
        "source": {
            "case_label_from_saved_record": _line(str(run.record.get("case_id", "not_specified")), "Case label", MAX_SHORT),
            "recorded_agent_outcome": recorded,
            **actual_identity,
        },
        "researcher_review": {
            "reviewer": reviewer,
            "disposition": disposition,
            "scientific_evidence_evaluation": evaluations,
            "notes": notes,
            "decision_rationale": rationale,
            "acceptance_criteria": criteria,
            "supporting_citations": citations,
            "scope": "Independent researcher annotation; no modification to Agent result, validation, science, or experiment authority.",
        },
        "authority": {
            "updates_scientific_approval": False,
            "authorizes_framework_execution": False,
            "reruns_scientific_validation": False,
            "can_override_agent_output": False,
        },
        "synthetic_training_only": synthetic,
    }


def serialize_review_json(record: dict[str, Any]) -> bytes:
    if record.get("schema_version") not in (SCHEMA_VERSION, LEGACY_SCHEMA_VERSION):
        raise ReviewError("Unknown review record schema")
    return (json.dumps(record, indent=2, ensure_ascii=False, sort_keys=True) + "\n").encode("utf-8")


def read_review_json(data: bytes) -> dict[str, Any]:
    """Read a downloaded v1/v2 sidecar without migration or editing source evidence.

    Imported records are untrusted historical annotations, not authenticated reviews.
    Legacy completion booleans remain exactly that; no ratings are manufactured.
    """
    if len(data) > MAX_JSON_BYTES:
        raise ReviewError("Review exceeds maximum size")
    try:
        record = json.loads(data)
        if not isinstance(record, dict):
            raise ReviewError("Review must be an object")
        serialize_review_json(record)
        serialize_review_markdown(record)
    except (ValueError, TypeError, KeyError, AttributeError, RecursionError) as exc:
        raise ReviewError("Invalid or unsupported saved review") from exc
    return record


def serialize_review_markdown(record: dict[str, Any]) -> bytes:
    """Human-readable sidecar containing only explicit reviewer text and metadata."""
    if record.get("schema_version") not in (SCHEMA_VERSION, LEGACY_SCHEMA_VERSION):
        raise ReviewError("Unknown review record schema")
    source = record["source"]
    human = record["researcher_review"]
    lines = [
        "# Independent Scientific AI Agent Human Review",
        "",
        "> This is a human annotation of saved results, NOT automatic scientific approval,",
        "> new experiment authorization, or independent rerun of the original validators.",
        "",
        f"- Review ID: `{record['review_id']}`",
        f"- Created (UTC): `{record['created_at_utc']}`",
        f"- Replay fingerprint (SHA-256): `{source['replay_fingerprint_sha256']}`",
        f"- Saved Agent status: `{source['recorded_agent_outcome']['status']}`",
        f"- Synthetic training only: `{record['synthetic_training_only']}`",
        f"- Reviewer: {human['reviewer']}",
        f"- Reviewer disposition (independent annotation): `{human['disposition']}`",
        "",
        "## Final Scientific Disposition",
        "",
        f"`{human['disposition']}` (deliberate researcher judgment)",
    ]
    if record["schema_version"] == LEGACY_SCHEMA_VERSION:
        lines.extend(["", "## Legacy v1 checklist (completion statements only)", "",
                      "No scientific evidence ratings were recorded or inferred."])
        for key, checked in human["checklist"].items():
            lines.append(f"- [{'x' if checked else ' '}] {key}")
        fields = [
            ("Evidence and Fact ID notes", "fact_and_evidence_notes"),
            ("Alternative explanations and limitations", "alternatives_and_limitations"),
            ("Decision rationale", "decision_rationale"),
            ("Recommended next steps", "recommended_follow_up"),
            ("Supporting Fact IDs", "supporting_fact_ids"),
        ]
        content_fields = human["notes"]
    else:
        lines.extend(["", "## Scientific Evidence Evaluation", ""])
        for key in EVIDENCE_DIMENSIONS:
            lines.append(f"- {key}: `{human['scientific_evidence_evaluation'][key]}`")
        fields = [
            ("Supporting Evidence", "supporting_evidence"),
            ("Contradictory Evidence / Alternative Explanations", "contradictory_evidence_and_alternative_explanations"),
            ("Scientific Limitations", "scientific_limitations"),
            ("Recommended Next Steps", "recommended_next_steps"),
            ("Decision rationale", "decision_rationale"),
            ("Explicit acceptance criteria", "acceptance_criteria"),
            ("Supporting citations (researcher supplied; not automatically verified)", "supporting_citations"),
        ]
        content_fields = {**human["notes"], **{key: human[key] for key in (
            "decision_rationale", "acceptance_criteria", "supporting_citations")}}
    for label, key in fields:
        lines.extend(["", f"## {label}", ""])
        content = content_fields[key]
        lines.extend(("> " + line) for line in content.splitlines()) if content else lines.append("_No note entered._")
    lines.extend(["", "---", "Saved scientific_approval / execution_eligible are unchanged by this record.", ""])
    return "\n".join(lines).encode("utf-8")
