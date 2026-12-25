# CASE-04B Afghanistan B1/B2 scientific closeout

December 2026. This retrospective case examines scientific evidence selection and
interpretation by a bounded Agent and a separate human researcher. It is not an
independent validation of earthquake precursors or a prediction-performance study.
No new detector execution or model inference was performed for this documentation.

## Agent assessment and human judgment

The labels **B1** and **B2** designate paper-grounded evaluation conditions:
Afghanistan Pre-Spatial and Post-Spatial. They are distinct from the saved
**Spatial A** and **Spatial B** window experiments discussed below.

| Condition | Saved Agent result | Independent researcher judgment |
| --- | --- | --- |
| B1 Pre-Spatial | Technically validated; recommends `investigate_candidate` for negative Cluster 1, retaining the historical reference for comparison | `potentially_supported_with_limitations`: further spatial investigation only; no Framework D completion within B1 |
| B2 Post-Spatial | Technically validated; recommends `request_external_evidence` before affirming full Post-Spatial PEIA identification | `supported_under_explicit_researcher_criteria`: accepts the archived operational Framework D spatial result within explicitly stated limitations |

The B2 difference concerns evidence sufficiency and the scope of operational
acceptance. The Agent conservatively requested stronger global-background and
physical evidence. The researcher accepted the qualitative spatial correspondence
under the framework's operational criteria. This does not establish that the Agent
was scientifically wrong. Human review does not rewrite its assessment, resolve
all physical uncertainty or change its saved scientific-approval/execution flags.

## Evidence roles and window sensitivity

Framework A supplies temporal departures at a sampled GIM point. Frameworks B/C
provide historical statistical filtering and clustering of recurring temporal and
polarity patterns. The original Afghanistan historical TEC covers 1999–2021;
it is distinct from the 2022 event data. Historical pattern support is not a
calibrated earthquake-specific precursor probability. Complementary modules are
not required to be statistically independent.

A cluster anchor is not a complete approved window. The archived comparison keeps
an independently derived historical reference separate from a policy-derived,
researcher-selected negative Cluster 1 candidate:

| Saved experiment | Inclusive UTC window, 2022 | Negative global maximum | Nearest sampled epicentral grid |
| --- | --- | --- | --- |
| Spatial A: historical reference | May 28 00:00–June 1 23:00; 120 hours | 85% at (30 N, 70 E) | 95/120 negative hours at (32.5 N, 70 E) |
| Spatial B: Cluster 1 candidate | May 28 00:00–June 2 23:00; 144 hours | Approximately 71.53% at (30 N, 70 E) | 96/144 negative hours at (32.5 N, 70 E) |

These windows share 120 hourly observations and are not independent replications.
The extension can increase counts while lowering percentages through the longer
denominator. A retained maximum location is evidence of limited aggregate
persistence under this extension, not identical magnitude, continuous hourly
stability or seismic specificity.

The actual event epicenter, approximately (33.02 N, 69.464 E), differs from both
the nearest sampled grid and the global maximum. The archived maximum is not an
epicentral point measurement. Saved full-window denominators are not effective
detector-valid counts; finite-input counts must not be substituted for unavailable
detector-valid denominators.

Both archived negative maps show a high-occurrence feature in the broader
epicentral neighborhood alongside substantial remote and regional structures.
Their color scales differ; similar colors do not establish equal percentages.
EPZ diagnostics describe grid-center membership, not source localization or a
validated physical influence boundary. Historical visual cell/circle overlap was
not reproduced by that diagnostic.

The positive maps in this saved May-window comparison are opposite-polarity
diagnostics of the same windows. They are not the paper's separate June positive
experiment and must not be treated as a reproduction of that result.

## Explicit operational Framework D acceptance

The researcher's final B2 review accepts the archived negative spatial result on
the following qualitative basis:

1. Retain the distinct 120h reference and 144h candidate roles and acknowledge their
   overlapping observations.
2. Consider the broader epicentral high-occurrence feature and the negative global
   maximum within the empirical preparation region together with the global field.
3. Interpret the epicenter-to-maximum offset in the context of coarse CODE GIM
   sampling, the event's M6.0 magnitude and empirical preparation geometry.
   Exact vertical alignment is not imposed as an additional acceptance condition.
4. Preserve global-background structure, geomagnetic alternatives, boundary
   sensitivity and geometry limitations as unresolved scientific uncertainties.
5. Restrict acceptance to operational Framework D spatial consistency; do not infer
   a confirmed physical precursor, seismic causality or predictive capability.

The working manuscript's methodology and discussion combine global comparison
with preparation-region peak correspondence. No new numerical localization
cutoff or requirement to prove a unique physical mechanism has been added.
The associated study is [IEEE JSTARS, DOI 10.1109/JSTARS.2026.3709918](https://doi.org/10.1109/JSTARS.2026.3709918).
The local textual comparison used an author manuscript; equivalence with final
IEEE wording and original figures has not been independently established here.
Archived project maps are not the paper's original figure files.

The Agent's request for matched background and hourly spatial evidence remains
part of its original assessment. Such evidence could strengthen interpretation.
Direct electric-field, plasma, composition or other driver measurements address
stronger attribution questions; their absence alone is not a newly imposed
prerequisite for the researcher's qualitative operational acceptance.

## Space weather and physical interpretation

B2 inspected a saved weather summary and local intervals on May 28 and June 2.
The May 28 interval includes disturbed conditions and a Dst minimum of -63 nT;
indices were quieter at the beginning of June 2. The intervening recovery period
was not fully inspected. Quieter contemporaneous indices do not exclude delayed
storm responses or demonstrate a seismic residual.

Dst, Kp and F10.7 retain native hourly, three-hourly and daily cadences despite
hourly export rows. Repeated rows are not independent native measurements.
Storm electrodynamics, composition changes, ordinary variability and a possible
seismic contribution cannot be uniquely separated by the inspected indices.
The manuscript's proposed constructive superposition is attributed physical
interpretation, not a measured decomposition established by these runs.

## Technical outcomes and review methodology

Both completed runs used `gpt-6-astra` with the explicit `astra-high` profile,
high reasoning, a 32,768-token output cap, 600-second request timeout and zero
automatic retries. Their isolated campaign budget allowed 12 retrieval attempts,
14 model requests, one optional engineering revision and one final assessment.
This does not change the ordinary repository workflow's default budgets.

| Recorded item | B1 | B2 |
| --- | --- | --- |
| Model requests / evidence retrievals | 13 / 12 | 13 / 12 |
| Drafts / revisions / final assessments | 1 / 0 / 1 | 1 / 0 / 1 |
| Lifecycle / stop reason | `ready_for_human_review` / `validated` | `ready_for_human_review` / `validated` |
| Reported input / output tokens | 207,567 / 7,601 | 196,900 / 8,997 |
| Receipt's uncached cost estimate | US$2.45572 | US$2.41885 |

Cost figures are recorded estimates, not invoices: cache discounts/write charges
and other billing adjustments are not included. Actual returned model identity,
response IDs, tool calls, drafts, validation and usage remain in the local records.
Earlier failed campaign attempts remain historical failures and are not counted
as successful assessments in this table.

The evidence-to-review workflow is:

1. Freeze source identities, approved context, question, settings and destination.
2. Let the bounded Agent select read-only evidence and receive fresh Fact IDs.
3. Preserve drafts; validate source identity, exact values and deterministic roles.
4. Retain scientific interpretations as model judgments, including nonblocking
   review advisories. Technical validity does not verify those judgments.
5. Bind an independent Human Review to saved artifact digests and record the
   researcher's evidence evaluation, limitations, rationale and explicit criteria.
6. Keep human disposition, Agent output and execution authorization separate.

The final B2 human evidence statuses are supported for temporal, statistical,
spatial and cross-framework evidence, and partially supported for space weather.
B1's human review supports temporal/historical evidence, regards weather and
cross-framework consistency as partial, and treats spatial evidence as not
applicable to its Pre-Spatial scope.

B1's confirmed supplementary quality ratings are **3, 2, 2, 2, 2, 3** respectively
for evidence accuracy/source fidelity, framework consistency, evidence integration,
physical interpretation, literature grounding and uncertainty/counterevidence.
They are six independent 0–3 ratings, with no weighted total or automatic acceptance
threshold. B2 preparation ratings remain proposals only; no researcher-adopted
six-domain B2 scores or amendment is inferred.

See the [Human Review guide](human_review_gui.md),
[reviewable assessment architecture](mvp04_reviewable_assessment.md) and
[framework reference](framework_reference.md) for the existing interfaces.
Earlier dated reports retain their historical outcomes.

## Reproducibility, publication scope and remaining conditions

This documentation publishes a scoped reconciliation, not raw research artifacts.
Exact review identities, fingerprints, file digests, original traces, receipts,
authorizations and reviewer information remain in independent local closeout
records. The public repository does not contain the full private evidence packet
or the versioned campaign implementation. Reproduction requires matching original
inputs, saved selections and weather provenance, case settings, scientific source
versions and runtime dependencies. Public configuration alone is insufficient and
does not authorize execution. Original historical TEC must not be replaced by a
newly reconstructed global archive.

This B1/B2 preparation and closeout are unmasked; they do not constitute a blinded
independent human evaluation. The runs differ in stage and available evidence;
they are not a controlled baseline-versus-paper comparison and do not establish
that paper grounding improved model reasoning or reliability.

B3 and B4 remain planned paper-grounded Tohoku Pre- and Post-Spatial conditions,
not completed outcomes of this closeout. Before any separate execution, verify
case-specific source/context/question identities, native two-hour A/D cadence,
selected positive-window provenance, weather coverage and EPZ applicability.
Preserve the selected March 1–10 positive experiment and distinguish its
same-window negative diagnostics from an unapproved negative experiment.
Check the exact stage polarity alignment, tool schemas, budget feasibility,
independent destination, receipt protections and researcher authorization.
Afghanistan's budget and acceptance judgment do not transfer automatically.

Future global controls, recovery-period inspection, independent physical
observations and broader validation may strengthen association or mechanism
assessment. They are research possibilities, not automatically authorized work.
Operational spatial acceptance does not establish earthquake causality, confirmed
precursor validity or prospective prediction skill.
