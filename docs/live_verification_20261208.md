# 2026-12-08 — Final Uninterrupted Live Verification (Public Summary)

**Case:** Tohoku 2011 (Mw 9.1), Post-Spatial, researcher-selected **Cluster 1 positive**, 2011-03-01 00:00 through 2011-03-10 23:00 UTC (**240 UTC hour slots / 120 original two-hour GIM epochs**).

**Purpose:** Verify that one fresh, real-model run can progress from Evidence Collection, through Assessment Draft and deterministic Hard Validation, to Human Review **without using saved-draft recovery**. This is a software/workflow acceptance record, **not a scientific finding of earthquake causality**.

## What was executed

- **Date:** December 8, 2026, researcher-controlled Windows PowerShell run.
- **Backend:** GPT-6 Astra High, OpenAI Responses API; explicit 600-second per-SDK-request timeout.
- **Bounds:** at most 10 model requests, 8 evidence retrieval attempts, 1 host-finalized assessment, 0 SDK or automatic full-run retries.
- **Scientific data:** previously verified saved A+B+C+D and space-weather evidence; this run **did not execute or recalculate scientific frameworks**.
- **Controller:** fresh evaluation, not `resume_from`, `recover_no_draft`, scripted FakeModel, or a replayed model conversation.
- **Evidence tools:** 8 model-selected read-only retrieval calls in Evidence Collection, followed by `submit_assessment_draft` in request 9.
- **Outcome:** process exit code 0; `ready_for_human_review`; independent `uninterrupted_workflow_verified=true`; first Draft `validated=true`, no validation issues; one final assessment; no automatic retries.
- **Authority:** `scientific_approval=false`, `framework_execution=false`; interpretation is **unverified** and requires human scientific review.

## Saved public-verification facts (not raw model payloads)

| Check | Observed result |
| --- | --- |
| Real LLM interaction | 9 model requests |
| Evidence retrieval | 8/8, within the same fresh execution |
| Draft generation | 1 preserved Draft in the same execution |
| Hard validation | `decision=validated`, `validation_issues=[]` |
| Finalization | `ready_for_human_review`, 1 finalized assessment |
| Independent process outcome | `uninterrupted_workflow_verified=true`, exit code 0 |
| Recovery path | Not used |
| Scientific approval / framework execution | False / False |

The trace shows a progression through saved temporal TEC, historical statistical/clustering context, positive spatial analysis, descriptive EPZ context, space-weather evidence, opposite-polarity same-window diagnostics, case configuration, and a short local space-weather inspection before Draft submission. Tool choice and ordering are observations of **this run**, not a fixed required sequence for future models.

## Scientific scope and interpretation boundaries

The technical validation accepted citations/Fact Registry bindings and deterministic numerical/scientific-role consistency. The resulting interpretation discussed positive TEC candidate evidence, nonlocal opposite-polarity diagnostics, background geomagnetic/solar activity, input quality, and limitations of descriptive EPZ geometry. No scientific acceptance rule, causal mechanism, or prospective predictive skill was established.

The human-readable assessment recommended requesting external evidence/researcher application of published spatial or EPZ acceptance criteria. This recommendation is **not** an authorization to execute another experiment, nor a reason to treat the technically validated Draft as a scientifically proven earthquake precursor.

## Reproducibility and privacy

The original live `agent_trace.json`, `draft_00.arguments.txt`, `draft_00.validation.json`, `scientific_assessment.json/.md`, `run_record.json`, independent process outcome, and source pins remain **researcher-held local outputs**. They are not uploaded to this public repository because they may contain raw model replies, sensitive environment context, or original evidence values. No raw TEC/GIM, NPY/NPZ, historical catalog, private launcher, or API credential is redistributed.

The local preflight reported **238 focused tests passed** and a **2,467-pass / 2-skip** broader suite with no failures; it reported 1,572 historical output files byte-identical and zero production source changes. This preflight and the live result are separate events. The run is a **single successful case**, not a multi-run reliability estimate.

Historical records remain distinct: an earlier full evaluation timed out at its first Draft request after eight retrievals; a separate saved-evidence recovery later produced a valid Draft. Neither is retrospectively relabeled as the 2026-12-08 uninterrupted success.

Next: [Beginner User Guide](agent_user_guide.md), then a separate, explicitly labeled Replay GUI and optional local LLM adapter, each subject to their own validation.
