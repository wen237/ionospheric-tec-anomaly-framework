> Historical implementation/evaluation record. Earlier policy and launch instructions describe that checkpoint; see [current closeout](mvp04_closeout.md) for the final architecture and status. Local machine path prefixes are redacted where present; scientific findings are unchanged.

# Scientific Semantic Integrity & Polarity-Aligned Astra Readiness Review

Completed offline, 2026-11-25. No API call, real A/B/C/D execution, scientific
recomputation, historical rewrite, authorization change or Git publication occurred.

## Scientific design

The new polarity-aligned mode derives each primary polarity from the pinned
researcher selection, matching selected cluster identity, approved UTC bounds,
validated daily-policy candidate and saved executed window. Missing or ambiguous
matches fail closed. An anchor alone cannot authorize a spatial experiment.
This shared case-bound policy has no Tohoku-specific values or branch.

Tohoku selects Cluster 1, positive, March 1-10 (240 inclusive UTC hour slots,
120 native two-hour observations). Cluster 0 has 13 members (12 negative, 1
positive), anchor Day -17, no valid negative candidate and no approved negative
experiment. The actual negative-selection control fails to derive an approved
context. Cluster 1 has 19 positive members, no negatives, anchor Day -3.

Default new-mode spatial, regional, cell and EPZ views prioritize the selected
polarity. Temporal evidence, both historical clusters, weather, geography and
quality remain available. Opposite maps remain measured, read-only diagnostics;
inspect_opposite_spatial_diagnostics requires an explicit scientific reason and
returns the same saved experiment identity, never a second window. Both signs
can occur at different locations/times within one window; only an individual
grid-time category is mutually exclusive. Material contradictions must not be
ignored. Context and prompt explicitly state these distinctions.

Old tool views remain available for exact historical replay. New controlled live
Astra use explicitly requires --polarity-aligned and fact_registry_v1. Legacy
Afghanistan is preserved; the shared new mode operates on case-bound evidence.
The negative-focused policy is verified with generalized synthetic selections.

## Exact Run 04 reproduction

Turn 9's exact original argument string is saved in original_turn09_arguments.json;
all selected IDs, values, pointers and source pins are in run04_fact_mapping.json.
Nothing was corrected in the historical model submission.

| Original assertion | Cited source | Correct interpretation |
|---|---|---|
| Positive global maximum uses `R4:beebbf23f1eef050a32c:0R` | `/data/peaks/negative/maximum_ratio_percent` = 46.666666666666664 | Negative maximum, 56/120, at (-85,-60) |
| Negative maximum uses `R4:beebbf23f1eef050a32c:0V` | `/data/peaks/positive/maximum_ratio_percent` = 85.83333333333333 | Positive maximum, 103/120, at (42.5,145) |
| Positive Cluster 1 is described with `R2:4704ed8fa694c9997447:2P` as its member count | `/data/anchors/0/n_positive` = 1 | Cluster 0's positive-member count, not Cluster 1 or total membership |

The positive nearest epicentral grid is separate: (37.5,140), 91/120 or
75.83333333333333%. New peak views include counts queried directly from the saved
array at each peak coordinate; no detector or scientific algorithm is rerun.

The original four findings reproduce before implementation. Inference 1 contains
unbound cluster-1/cluster-0 identifiers as well as wrong membership meaning.
Inference 2 contains an unbound nearest-grid percentage as well as swapped peaks.
These numerical violations remain rejected; no rounding or alternate ID is supplied.
The alternatives clause “plausible alternatives, not resolved causes:” uses an
attribution noun, not a causal assertion. “establish temporal overlap at inspected
times only” is an observation claim, not physical causality. Narrow language checks
now permit these constructions while subsequent unique-causality/prediction claims
still fail. No case-specific vocabulary or numerical exceptions were added.

Before: four validation findings. After: six findings -- two genuine numerical
binding violations and four precise semantic diagnostics (cross-cluster identity,
member quantity and both swapped polarities). The two language false positives
are removed. Original Run 04 remains flagged_abstention / flagged_first_submission;
the unchanged original still fails current validation. It is not an accepted recovery.

Its broader PEIA framework interpretation remains a researcher-review scientific
inference, distinct from physical proof. Its unsupported statement that the
historical selection was not reviewed should not override researcher-confirmed
source/settings provenance. Weather overlap and EPZ limitations remain qualified
context; no deterministic guard decides a physical mechanism or the full framework
acceptance judgement.

## Implementation and semantic contract

- src/agent/polarity_context.py: derive approved context and bounded primary views.
- src/agent/scientific_semantics.py: derive roles from actual inspected pointers
  and original result context; validate typed observations and clear local prose labels.
- src/agent/fact_registry.py: optional compact scientific_roles indexed by published
  codes, within the original tool cap; retain strict resolution and exact values.
- src/agent/scientific_evidence_tools.py: explicit new mode and same-window diagnostic
  retrieval; source bytes and historical views remain unchanged.
- src/agent/scientific_review_agent.py: role checks, precise diagnostics, narrowly
  corrected language scope and explicit Astra profile; unchanged submission/retry safeguards.
- examples/run_afghanistan_mvp_agent.py: explicit --model-profile astra-high and
  --polarity-aligned flags on the existing shared CLI.
- tests/agent/test_scientific_semantics.py: generalized and preserved-evidence tests.
- docs/scientific_semantic_integrity.md and docs/agent_handoff.md: review/handoff.

High-risk scalar observations in new-mode prose require observational_claims with
fact_id, framework, polarity, quantity, scope, cluster_id and experiment. Python
compares all roles against the authoritative source; unknown roles fail typed
certification. Scalar tokens still render exact originals; explicit arrays retain
the twelve-reference cap and never grow through normalization. Submitted roles
and narrative are retained, not silently repaired. The guard distinguishes polarity,
cluster totals versus signed membership, count/percent, native counts/hours,
occurrences/grid positions, EPZ/global scope and unsupported experiment inference.
In historical_cluster roles, polarity is cluster dominance; n_positive/n_negative
identify member sign separately, so a positive member in a negative-dominant
cluster is not mislabeled as a negative member or a different cluster.
Physical hypotheses remain LLM/researcher work, not deterministic verdicts.

Coverage is intentionally bounded: typed role equality and specified local prose
constructions are checked, not every possible paraphrase or scientific relationship.
A correct role annotation does not prove the rest of a free-text interpretation.
The larger source object, geographic associations, window context and remaining
semantic ambiguity still require researcher review. This does not certify autonomous
scientific truth or unique causality.

## Astra profile and cost review

The [official model reference](https://developers.openai.com/api/docs/models/gpt-6-astra)
documents high reasoning, Responses/function calling, structured output, a 1.05M
context and 128K output limit. The installed SDK accepts reasoning/high and the
existing response parameters. Account/model access was not tested.

Proposed explicit profile: gpt-6-astra, reasoning.effort=high, max_output_tokens=32768,
timeout 180 seconds, history cap 512 KiB and response-envelope cap 256 KiB. Retain
10 turns, 8 retrievals, 24 KiB tool results, 32 KiB function arguments, concise
schema/narrative limits, required single tool choice, parallel calls disabled,
store=False, one submission and zero automatic/transport retries. Luna defaults
remain 6144 tokens and 60 seconds. Historical shared readers are unchanged.

The [reasoning guide](https://developers.openai.com/api/docs/guides/reasoning)
explains that the output cap includes reasoning and may be exhausted before a
visible response. The chosen candidate provides reasoning headroom, not permission
for larger unsupported arguments. Incomplete responses and byte limits still stop
without retry. Opaque reasoning state is replayed in memory; usage details and safe
status diagnostics are retained. Dynamic legacy budget reductions still take effect
at each check; larger caps apply only to the explicit profile.

Run 04 was not truncated: all nine statuses were completed, maximum output 2042
tokens, maximum reasoning 455, and maximum input 24969. Increasing a limit alone
cannot repair its role errors. At the documented standard rate of $50/M output
tokens, ten full allocations would be $16.384 output-only; input/cache charges
are additional. The model page lists higher long-context rates above 272K input
tokens. Byte caps are not token or monetary caps. Existing Project spending controls
remain; researcher model/budget/sharing authorization is still required.

## Verification and preservation

Final focused tests: **42 passed**. Final complete offline suite: **2398 passed,
2 skipped**, exit 0; actual warning/details are in full_tests.log and XML.
Exact commands and source pins are in test_execution_receipt.json. The full command
is `.venv\Scripts\python.exe -B -m pytest tests -q -p no:cacheprovider --tb=short --junitxml=outputs/scientific_semantic_integrity_20261125/full_tests.xml`.
Initial broad runs were stopped after exposing legacy-fixture and dynamic-budget
compatibility failures. Those were corrected without relaxing scientific checks;
the partial log is retained and is not counted as a passing full run.

The persistent injected-SDK demonstration retrieves eight real saved evidence views
across A/B+C, candidates, spatial, EPZ, region and weather, then submits once at
Turn 9. Fact roles, normalization, validation, reasoning-state replay and all five
saved artifacts pass. It is a scripted interface proof with live=False, not LLM
reasoning performance or scientific approval. The negative control cannot promote
Cluster 0 to an approved experiment. Saved Afghanistan legacy and earlier Tohoku
offline Fact-ID examples still pass without modification.

All **894 pre-existing output artifacts** match their baseline
SHA-256 pins, including live Runs 01-04, real D arrays/plots, A/B+C, source bundles,
selections, space weather and prior diagnostics. Unchanged scientific modules and
both case configurations also match the pre-task source baseline. Original research
files were not reopened or modified. Exact receipts and new artifact inventory are
in outputs/scientific_semantic_integrity_20261125/.

## Readiness decision

The offline implementation is ready for review and a separately authorized controlled
Astra evaluation, not certified scientific autonomy. astra_evaluation_preparation.json
pins the evidence and proposes a fresh future_astra_live_01 destination, which remains
absent. No paid launcher is issued in this review. After acceptance, prepare a fresh
source-pinned manual launcher; never reuse consumed Luna launchers. Review scientific
roles, units, geographic/temporal scope, hypotheses and actual recommendation separately
from Validator acceptance. Remaining risks are live model compliance, account/quota/
network access, bounded high-reasoning latency and unrestricted-prose ambiguity.

**Stop: Scientific Semantic Integrity & Polarity-Aligned Astra Readiness Review.**
