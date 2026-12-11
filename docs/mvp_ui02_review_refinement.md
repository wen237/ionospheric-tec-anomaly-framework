# MVP-UI-02 final Human Scientific Review refinement

This refinement replaces completion checkboxes with evidence evaluation inside the existing Human Review tab. Replay, Assessment, navigation, original validators and scientific calculations retain their existing behavior. Work remains on `feature/scientific-agent-replay-gui`; existing uncommitted UI files are preserved in place. No merge or live experiment is performed.

Changed paths:

- `apps/scientific_agent_replay.py`: five independent evidence selectors (now English-only after the final presentation refinement), dimension-specific questions and guidance, Final Scientific Disposition, four independent note areas, criteria/citations, and read-only saved-review display.
- `src/agent/human_review_sidecar.py`: v2 record construction and JSON/Markdown export; v1 read-only compatibility. Source hashing and authority boundaries remain intact.
- `tests/agent/test_human_review_sidecar.py`: dimension/status persistence, missing versus insufficient/contradictory evidence, Pre-Spatial unavailability, independent disposition, criteria/citation enforcement, notes, legacy exports and unchanged sources.
- `tests/agent/test_human_review_gui.py`: new optional Streamlit form tests for defaults, independent ratings, structured export and acceptance-field enforcement.
- `docs/human_review_gui.md`: updated form, persistence, schema and compatibility guide.
- `docs/mvp_ui02_review_refinement.md`: this delivery and validation record.

## Schema and scientific authority

`scientific_agent_human_review_v2` stores the five ratings in `researcher_review.scientific_evidence_evaluation`. Missing dimensions default to `not_reviewed`; explicit invalid values fail. No automatic score, disposition or approval is calculated. `not_applicable` is a deliberate researcher selection for unavailable/inapplicable evidence, including Spatial Evidence during Pre-Spatial Review. Strong space-weather activity is not interpreted as earthquake support.

The four fields in `researcher_review.notes` are `supporting_evidence`, `contradictory_evidence_and_alternative_explanations`, `scientific_limitations`, and `recommended_next_steps`. Decision rationale, acceptance criteria and supporting citations are separate fields. The five scientific disposition identifiers remain unchanged; synthetic examples retain their `training_only` restriction.

Inspection found that the supplied local v1 implementation did **not** enforce acceptance criteria or citations for `supported_under_explicit_researcher_criteria`. V2 explicitly requires both, in addition to the existing reviewer and rationale requirements. This checks field presence; it does not authenticate the researcher or validate the scientific meaning of their citations.

V1 JSON remains readable without migration. Its original checklist booleans and combined note fields remain unchanged; Markdown labels them as historical completion statements and explicitly declines to infer scientific ratings. Imported reviews are displayed read-only and do not populate the form. Existing exports are never rewritten. A source-fingerprint mismatch is visible in the GUI.

Saved replay file digests, case metadata and recorded outcomes continue to bind the review to its source. The source files retain the original run/assessment identities, scientific provenance and evidence associations. No evidence identifiers or source hashes are invented. Human notes cannot replace the original Agent Draft, validation result, `scientific_approval`, `execution_eligible`, or experiment authorization.

## Validation

Focused command, using the repository virtual environment:

```powershell
.\.venv\Scripts\python.exe -B -m pytest tests/agent/test_replay_view.py tests/agent/test_human_review_sidecar.py tests/agent/test_human_review_gui.py -q -rs -p no:cacheprovider
```

Observed: **76 passed, 0 failed, 2 skipped** in 2.64 seconds. Both skips are Windows symlink creation privilege restrictions. Streamlit form tests executed successfully. An earlier two-module run had 73 passed, 1 failed, 2 skipped: a renamed note-field test still used the old key. The test was corrected to exercise the new note field; the command above is the successful final focused run. The earlier command was:

```powershell
.\.venv\Scripts\python.exe -B -m pytest tests/agent/test_replay_view.py tests/agent/test_human_review_sidecar.py -q -rs -p no:cacheprovider
```

Full offline suite command:

```powershell
.\.venv\Scripts\python.exe -B -m pytest tests -q -rs -p no:cacheprovider --junitxml=outputs/mvp_ui02_review_refinement_20261211/full_suite.xml *> outputs/mvp_ui02_review_refinement_20261211/full_suite.log
```

Historical result, before the final English-only label refinement and Phase 1 publication: **2,544 passed, 0 failed, 3 skipped, 1 warning**, exit 0, in 1065.11 seconds (17 minutes 45 seconds). This was the unfiltered full offline suite, including the previously slow EPZ module. All three skips concern unavailable Windows symlink creation privileges (`test_epz_evidence.py`, `test_human_review_sidecar.py`, `test_replay_view.py`). The single expected warning is the simulated additional cleanup failure in `test_summary_error_preserved_when_cleanup_fails`; no scientific regression references or parameters were adjusted.

The local ignored `outputs/mvp_ui02_review_refinement_20261211/` directory contains:

- `full_suite.log`: complete full-suite output and skip/warning details.
- `full_suite.xml`: machine-readable test results.
- `prior_output_hashes.json`: SHA-256 manifest of 1,601 pre-existing output files, captured before the full suite.
- `preservation_receipt.json`: **1,601 unchanged, 0 changed, 0 missing**, verified after the full suite by recomputing each recorded digest. This verifies byte preservation, not scientific validity.

An additional diagnostic collection command, `.\.venv\Scripts\python.exe -B -m pytest tests/agent/test_epz_evidence.py --collect-only -q -p no:cacheprovider`, collected 75 tests without executing them. A standalone Streamlit AppTest probe also loaded the synthetic form without exceptions; the two formal GUI tests are included in the focused and full counts above. No tests were excluded from the full run. Only the three privilege-dependent symlink checks could not execute their rejection assertions.

## Limits

Streamlit's offline test harness checks widget interaction and exports; visual layout and a real browser download still require researcher inspection. Citations and acceptance criteria remain researcher-authored text. Imported historical reviews are untrusted annotations. No real scientific dataset was required or replaced, no paid model was called, and no real Framework A/B/C/D experiment was launched. Scientific acceptance remains with the researcher.

The original UI files were untracked at refinement start and were initially left uncommitted. Subsequent researcher-authorized Phase 1 publication reviews the complete feature, including its earlier components. Git uses only a researcher-approved, repository-specific per-command `safe.directory` option because the execution account differs from the repository owner; no global or system Git configuration is changed.

## Phase 1 commit preparation

Researcher authorization covers a focused commit and ordinary push of `feature/scientific-agent-replay-gui`, targeting `main` for later PR review. Initial HEAD and local/remote main matched at `9442249c0cf2d0d6f754a9d33d2f711f6f9d7d1f`; there were no tracked modifications or earlier feature commits. The 12 untracked status entries expanded to these 15 reviewed files, including the earlier replay foundation:

- `README_UI02_INSTALL.txt`
- `apps/scientific_agent_replay.py`
- `docs/human_review_gui.md`
- `docs/mvp_ui02_review_refinement.md`
- `docs/replay_gui.md`
- `examples/gui_replay_synthetic/agent_trace.json`
- `examples/gui_replay_synthetic/draft_00.validation.json`
- `examples/gui_replay_synthetic/run_record.json`
- `examples/gui_replay_synthetic/scientific_assessment.json`
- `requirements-gui.txt`
- `src/agent/human_review_sidecar.py`
- `src/agent/replay_view.py`
- `tests/agent/test_human_review_gui.py`
- `tests/agent/test_human_review_sidecar.py`
- `tests/agent/test_replay_view.py`

The four JSON files are explicitly fabricated training/test fixtures, not saved research runs or model responses. All other research JSON, datasets, outputs, exported reviews, logs, screenshots, credentials, caches and virtual environments are excluded. No ignore rules or scientific implementation files are changed.

The final GUI is English-only: 26 translation suffixes were removed in the preceding presentation-only refinement, without changing enums, defaults, validation, schema, V1 compatibility, export behavior or other panels. Phase 1 updates only installation/report documentation to match that final implementation and provide a fresh-checkout setup without the old external ZIP patch.

Phase 1 executed the focused command shown above against the final English-only implementation: **76 passed, 0 failed, 2 skipped**, in 2.63 seconds. Both skips require Windows symlink privileges. The tests exercise five independent evidence dimensions, deliberate final disposition, separate notes, V1 reading, V2 JSON/Markdown, replay/Assessment preservation and authority boundaries. The full-suite result above is historical and was not rerun in Phase 1; changes since it are display-string removal and documentation updates. Static inspection found no Chinese GUI text, detected credential tokens or private absolute paths in the candidate files; Python and fixture JSON parsed successfully.

The same focused command also ran from a temporary export of the complete Git index (tracked base plus the 15 staged files), using the existing virtual-environment interpreter: **76 passed, 0 failed, 2 skipped**, in 7.64 seconds. This checks that no omitted untracked source or fixture is needed. The staged diff passed whitespace checking and a second credential/private-path/excluded-file audit. The working tree had no unstaged tracked changes. Installation and verification documentation is included; local test logs and research outputs are excluded.

Commit SHA and remote verification are reported in the Phase 1 delivery. No PR, merge, tag, release, real scientific experiment or live model call is authorized by this publication step.
