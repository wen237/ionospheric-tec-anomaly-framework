> Historical implementation/evaluation record. Earlier policy and launch instructions describe that checkpoint; see [current closeout](mvp04_closeout.md) for the final architecture and status. Local machine path prefixes are redacted where present; scientific findings are unchanged.

# Astra Run 02 ? Offline Validator and Scientific Assessment Review

Completed offline, 2026-11-25. No API call, framework execution, new live preparation,
scientific recomputation, original-outcome change or Git publication occurred.

## Exact failure and minimal correction

The exact Turn 9 submission reproduces only two language flags:

| Field | Original wording / trigger | Fault in the old rule | Correction |
|---|---|---|---|
| /limitations/2 | finite availability and absent anomalies **do not by themselves establish normal conditions** | The generic establish trigger requires negation immediately before the verb. The intervening qualifier prevents matching `do not`. | Permit only the bounded `by itself` / `by themselves` qualifier after an existing negation. Earlier outer negations and all later assertions remain checked. |
| /limitations/4 | local weather inspection **establishes index behavior within the selected window, not matched TEC/weather coincidence at every epoch** | The generic establishes trigger treats the observational object as physical attribution. | Extend the existing bounded-observation exception to index behavior within a selected/inspected/requested window/interval, requiring a clause boundary. Additive `not just` and `not only` clauses are NOT exemptions. |

Both are genuine false positives. The first denies an invalid normality inference;
the second states the scope of observed indices and expressly limits cross-series
coincidence. Neither asserts earthquake causality, a physical mechanism or prediction.
No case name, date, number, Fact prefix or original sentence is hardcoded in the
production correction. Only src/agent/scientific_review_agent.py changed in product
code. No citation, numerical, semantic, schema, scientific or execution rule relaxed.

An initial synthetic counterexample using an additive ?not just? clause exposed an
over-broad boundary; the final expression explicitly rejects that exemption. The
initial failing XML is retained; final tests have no failures. Counterexamples also
cover unique causality, earthquake mechanisms, prediction, outer/double negation,
`not only`, compound claims and unsupported assertions after valid limitations.

## Exact before/after replay

before_replay.json: rejected with exactly /limitations/2 and /limitations/4.
after_replay.json: the UNCHANGED original passes structure, strict citations,
exact numerical rendering/binding, typed semantic roles, observation support and
language validation. The replay uses the original eight successful tool results,
scientific-role Fact catalog mode and polarity-aligned host context. Every
reconstructed catalog equals what the model actually saw; no new manuscript or
other evidence was injected into validation. The actual repository Assessment
Validator is called, not a substitute checker or a whitelist of this submission.

Original live status remains **flagged_abstention / flagged_first_submission**.
The accepted offline result is a separate human-review artifact, not a relabeled
live success or scientific approval. Original token strings are in
original_turn09_arguments.json. offline_validated_assessment.json contains the
separate checked assessment; MODEL_ASSESSMENT.md displays original prose with
only deterministic exact scalar rendering. Conclusions and recommendation remain
unaltered, including request_external_evidence.

## Independent scientific review

The model handles the approved positive interval and primary polarity correctly.
It distinguishes recurring positive detections from continuous activity, uses
91 nearest-grid positive observations out of 120 native targets at two-hour cadence,
and preserves the historical positive Cluster 1 membership (19 total, 19 positive),
critical Z 1.96 and 20 positive pre-event significant cells. It distinguishes event/
configured coordinates from the nearest grid and the global maximum. The positive
maximum is 85.83333333333333% at (42.5,145); the opposite diagnostic is
46.666666666666664% at (-85,-60), with zero negative nearest-grid detections.
It treats both signs as one executed window, not approval of Cluster 0 or another
experiment. Counts, percentages and EPZ aggregates are used without the earlier
Luna polarity/member/unit confusions.

The local Dst/Kp observations and the daily F10.7 export support external-forcing
hypotheses, not quantified attribution of each TEC anomaly. The model properly
limits epoch matching, input availability, detector exposure, spatial simultaneity,
independent samples and physical area. It notes the stale pre-execution alignment
status while using dedicated real D evidence for outcomes. Broad positive signals
outside Japan were not regionally inspected in this run; this remains a real scope
limitation, not evidence of geographic isolation. No unique causality or prospective
predictive performance is established.

### Are published criteria actually missing?

There are three different scopes:

1. **Inspected live tool views:** these supply numeric outputs, published findings,
   references and descriptive EPZ caveats, but not the complete method text or an
   affirmative researcher-applied scientific-consistency decision. R4 explicitly
   says that descriptive membership does not infer a pass/fail. R8 provides paper
   findings, not the full operational criteria. The model's wording about the
   *inspected records* is therefore defensible.
2. **Available local research evidence:** the preserved final author manuscript
   DOES contain criteria. Its SHA-256 matches the previous literature record:
   `0cc58f32cc2360a9e10c32bc2872aa6d2b84955d1632679f4e375d65525a004f`. Section II-D describes polarity-matched anchor expansion
   and global occurrence comparison with the preparation zone; the discussion
   specifies retaining clusters whose occurrence peaks lie within the expected
   preparation zone, with epicenter-focused enhancement relative to background.
   The Tohoku discussion identifies the positive March 1-10 feature as retained,
   while the opposite-polarity negative anchor yields no valid window. The existing
   reconciliation and spatial verification reports already document this reference.
   No assertion is made that the publisher PDF was newly inspected.
3. **Application to the current reproduction:** existing A+B+C support, approved
   matching positive window and real D map provide the required framework evidence.
   Read-only inspection of the ORIGINAL saved arrays confirms positive peak 103/120,
   saved epicentral distance 517.5249036015385 km and saved legacy EPZ membership
   True (saved_peak_review.json). This supports the published operational spatial
   criterion together with regional enhancement; membership alone is not independent
   proof of association. The very large Mw9.1 legacy radius remains poorly
   discriminative. No new numerical concentration threshold is invented.

The request_external_evidence recommendation is a qualified request for a criteria
crosswalk and documented researcher interpretation, explicitly separate from unique
causality. It is not a scientific reasoning failure or rejection of measured
anomalies. However, a claim that the criteria are unavailable *anywhere* would be
incorrect: they are available locally. No new paid run, external measurements or
proof of a unique mechanism is required merely to consider operational PEIA
identification under the published methodology. The researcher can close the
criteria/application gap from the preserved manuscript and reproduction now.

The evidence supports consideration of a framework-defined positive PEIA under
that operational method, with researcher sign-off and the stated EPZ/weather
qualifications. This independent review does not rewrite the model's more cautious
undecided identification or automatically declare all scientific criteria passed.
Additional weather controls and independent cases would address stronger physical
or predictive claims, not an invented prerequisite for framework-only identification.

## Tests, files and preservation

Final focused: **124 passed**. Language/adapter regression subset: **31 passed,
70 deselected**. Fact Registry, submission, single-experiment and prior citation
regressions: **119 passed**. Total **274 executed tests passed**; zero final
failures. No expensive full-suite repetition for this isolated language correction.
The earlier 2398-pass suite is historical, not represented as a new full-suite run.
Exact commands/results are in test_execution_receipt.json and XML files.

Changed product file: src/agent/scientific_review_agent.py. Added focused tests:
tests/agent/test_astra_run02_language_review.py. Documentation: this report and
an appended docs/agent_handoff.md note. Other source, case settings, scientific
algorithms and original artifacts remain unchanged. All **982
pre-existing output artifacts** match the baseline, including every original live
attempt and scientific output. Original live-file SHA-256 values and source changes
are recorded in preservation_receipt.json. Manuscript and original research scripts
were read-only; no Framework was rerun.

## Recommendation

**Another live run is unnecessary to recover or review this assessment.** The
unchanged original now passes the deterministic validator offline, and the remaining
criteria question can be resolved through researcher review of existing material.
Any future live run would test fresh model behavior, not repair this historical
submission, and would need separate authorization. This task prepares none.

The correction remains scoped language handling, not a general truth evaluator.
Passing numerical/semantic checks does not prove every free-text inference or a
physical mechanism. Preserve uncertainty and retain human scientific review.

Stop: **Astra Run 02 ? Offline Validator and Scientific Assessment Review**.
