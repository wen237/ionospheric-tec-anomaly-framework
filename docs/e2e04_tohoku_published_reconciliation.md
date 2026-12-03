> Historical implementation/evaluation record. Earlier policy and launch instructions describe that checkpoint; see [current closeout](mvp04_closeout.md) for the final architecture and status. Local machine path prefixes are redacted where present; scientific findings are unchanged.

# Tohoku published-result reconciliation: read-only findings

2026-11-22. **The original files were located and examined.**
`<LOCAL_RESEARCH_ROOT>/Meeting/Afghanistan/2024/R1/control group` is accessible. Its Japan/2011
parameters confirm the researcher's identification despite the parent folder name.
Live API evaluation, Framework D execution and Phase 5 remain on hold.

**Main finding:** the current and archived clustering partitions differ. On the
same 32 ordered significant points, the current implicit one-start K-Means gives
negative mean day **-16.076923076923077**. A controlled ten-start calculation gives
**-17.076923076923077** and matches **all 32 memberships read from the original
saved clustering figure**. This is a clustering-solution difference, not a UTC
conversion or rounding correction. The exact paper-era scikit-learn version and
effective `n_init` have not been recovered; ten starts reproduce the archived
partition but are not a recovered historical environment record.

No Framework code/configuration or accepted artifact was changed. New diagnostics,
reference records and previews are under
`outputs/e2e04_published_reconciliation_20261122/` only.

## Original source inventory

Full filenames, paths, SHA-256 hashes and sizes are in `original_file_inventory.json`.
Literal parameters and roles are in `original_code_roles_and_parameters.json`.

| Original file | Role / relevant parameters | SHA-256 prefix |
|---|---|---|
| `TS_code.txt` | A temporal detector; Japan point (38.3,142.37), ref=15, k=1.5; native 12/day in 2011; 31 displayed days ending March 11 | `72639b65a7b9dc53` |
| `OST_KMeans_code.txt` | B caller and C/K-Means; Japan 1999-2010, M>=6, ref=15, +/-30 days, hourly, k=1.5, z=1.96; two clusters, seed 42, circular hours and standardization | `9cb898568ed525f5` |
| `SS_1_code.txt` | D/global plots; explicit March 1 00:00-March 10 23:00, ref=15, k=1.5, 12 native maps/day | `20fc62861f444004` |
| `SS_2_code.txt` | D/regional plots; the same interval, reference and threshold | `1146ae3b038fe7ea` |
| `SP_code.txt` | Saved space-weather plotting; file/title refer to 2011 but date-header variables say 2022 | `65f9468cf6cd00d5` |
| `EQ_map_code.txt` | Japan historical earthquake map; 1999-2010, M>=6, plotted region 30-45 N / 135-145 E | `944d2b432d1ad1b8` |
| `GIM_map_code.txt` | A single global GIM snapshot near the event; 2011-03-11 05 UTC; not the anomaly detector | `a2d975b5d1597e6e` |

`OST_KMeans_code.txt:16` imports `OneSampleTest_latest`. The uniquely located
available source candidate is `<LOCAL_RESEARCH_ROOT>/python/base/OneSampleTest_latest.py`; its
full hash is recorded. Its statistical functions were compared directly. Its
Afghanistan `__main__` block was not used: the Japan caller explicitly supplies
the Tohoku settings above. The historical import path/hash cannot be established
solely from the import statement.

Window selection is not an automatic expansion function in these seven scripts:
the D scripts explicitly configure March 1-10, while the paper describes the
scientific derivation. No D module or original script main block was executed.

The [author manuscript](https://www.researchgate.net/publication/408518629_A_Hybrid_Approach_Using_Statistics_and_Unsupervised_Learning_to_Investigate_the_Impact_of_Ionospheric_Storm_Disturbances_on_Pre-earthquake_Total_Electron_Content_Anomalies)
for DOI **10.1109/JSTARS.2026.3709918**, Fig. 6-7 and the Tohoku discussion, agrees
with the researcher's stated days, positive window and negative-polarity finding.
The local final author manuscript at `2024/Final/JSTARS-2025-03305-TrackChanges.docx`
was also checked; its path/hash and literature URLs are in `literature_sources.json`.
The publisher DOI endpoint was unavailable to the web tool, so no claim of direct
publisher-PDF inspection is made.

## Concise discrepancy table

| Published / original reference | Current computed or recorded value | Source evidence | Exact discrepancy | Verified or suspected cause | Recommended correction |
|---|---|---|---|---|---|
| Positive centroid Day -3 | Day -3; raw mean -3.368421 | Original C source/figures; saved Phase 3 summary; controlled replay | Rounded day agrees, but membership and raw mean differ from the archived partition (-2.684211) | Verified different local optimum; agreement of one rounded day concealed the difference | Pin approved initialization settings and version the new derivation; do not use day agreement alone as equivalence proof |
| Negative centroid Day -17, February 22 | Day -16, February 23; raw mean -16.076923 | Original figure membership and direct C replay | One calendar day later; archived memberships imply -17.076923 | Verified initialization-count sensitivity; historical default/version drift is strongly supported but not a recovered runtime fact | Review explicit `n_init=10` as the paper-compatible setting; no hard-coded day subtraction |
| B: 60 eligible events, 32 pre-event significant points | 60 events, 32 points; full mask has 70 cells | Actual original dependency arithmetic with the two confirmed Japan files | No difference in the mask or ordered clustering input | Verified exact mask, point-order and standardized-feature agreement | Preserve the approved datasets, statistical filters, k and z |
| Published positive window March 1-10, 240 hours | Published-reference field is null; Live 01 alternative is March 4-10, 168 hours | SS scripts, manuscript, current case and Turn 9 | Missing literature reference and an exploratory subset substituted in the live proposal | Verified previews were skipped; 168-hour query/validation constraint prevents a checked 240-hour parent | Published reference restored in a separate record; propose metadata binding plus preview and long-window read support |
| Published negative anchor February 22 fails polarity consistency; no valid negative window | Current -16 preview would be February 23-25; model proposed February 20-26 | Saved A daily observations; unchanged deterministic planner; original paper | A different anchor produces a different preview; the model window is mixed-polarity and not a rule-derived negative selection | Verified C partition difference plus unattempted expansion; exploratory proposal is a separate hypothesis | Retain the published rejection; never promote the exploratory window to published/validated status |
| Anchor-based daily expansion before spatial-window choice | `selected_cluster_ids=[]`; all expansions `not_selected` / `not_attempted` | Saved candidate report, planner source and R4 | Policy name was present, but no preview was calculated for the model | Verified dual use of selection as the gate for computation | Separate preview evaluation from formal researcher selection; expose stop reasons before alternatives |
| D uses k=1.5 in original SS scripts | Current unused Tohoku D override is 3.0 | SS_1/SS_2 main parameters; current case JSON | A further configuration discrepancy; no current Tohoku D result exists | Verified unused setting differs; not a cause of C | Review correction to 1.5 before any later D execution; preserve Afghanistan k=3 |
| Original A script displays through March 11 | Accepted A ends March 10 | `TS_code.txt:22-26`; accepted temporal evidence | One extra displayed event day in the original script | Verified display/coverage difference; not a historical C input difference | Preserve accepted A; distinguish current coverage from an independently verified March 11 stopping boundary |

## Direct B+C comparison, not a Legacy-equivalence assumption

The forensic replay compiles only selected calculation definitions from the original
text and dependency. Its ROC-saving callback is replaced by an in-memory no-op;
original plotting, exports, interactive prompts and main blocks are excluded.
No original file is edited or imported in a way that writes bytecode there.

Using the researcher-confirmed `tec38.3_142.37.npy` and `eqlist.npy`, the available
original B source reproduces the exact selected event dates/magnitudes, n=60,
population counts 24276 positive / 23198 negative out of 104832 values, full saved
significance mask and all 32 pre-event C points. The ordered list is exported in
`ordered_significant_points.json`, with hour, relative day, polarity and both
cluster assignments for every point.

Original preprocessing takes the first 31 rows of the -30..+30 mask, flips them
to Day 0 down to Day -30, then places positive cells before negative cells. Within
each polarity, days descend and hours ascend. The shared implementation produces
the identical ordered matrix. A comment mentioning Day -1 does not change the
actual zero-based indexing. Both implementations then use
`[sin(hour), cos(hour), day, polarity]` and `StandardScaler`; their standardized
features are identical. Both use two clusters, seed 42 and implicit k-means++.

Both calls omit `n_init`. The installed scikit-learn 1.7.2 default is `auto`, which
uses one initialization for k-means++. The [1.3 documentation](https://scikit-learn.org/1.3/modules/generated/sklearn.cluster.KMeans.html)
documents the older ten-start default; the [API history](https://scikit-learn.org/stable/modules/generated/sklearn.cluster.KMeans.html)
records the switch to `auto` in 1.4. This is the verified reproducibility hazard.
A fixed seed does not make different restart counts equivalent.

| Controlled calculation on identical ordered features | Positive cluster | Negative cluster | Inertia | Silhouette |
|---|---|---|---:|---:|
| Original code in current environment, effective n_init=1 | mean day -3.368421052631577; hour 3; 18 positive + 1 negative | mean day -16.076923076923077; hour 13; 2 positive + 11 negative | 54.95818020058296 | 0.5294141402946043 |
| Original code with explicit n_init=10 | mean day -2.6842105263157867; hour 4; 19 positive | mean day -17.076923076923077; hour 13; 1 positive + 12 negative | 53.98923962678412 | 0.5364082108391529 |

The raw standardized and inverse-transformed centers, scaler means/scales and
labels are retained at full floating-point precision in `framework_bc_comparison.json`.
Repeating the ten-start comparison gives identical results. The hour changes too;
the paper's textual day references do not establish its exact centroid UTC hours.

Two points exchange cluster membership:

| Exact point | Current cluster polarity | Archived / ten-start cluster polarity |
|---|---|---|
| Day -1, 14 UTC, positive | Negative | Positive |
| Day -14, 03 UTC, negative | Positive | Negative |

The negative cluster still has 13 members, but its summed day coordinate changes
from -209 to -222. Its mean therefore changes by -13/13 = -1 day. This is a real
membership change, not a one-day offset applied to unchanged centers. The positive
mean changes as well, even though both positive means round to Day -3. Numeric
cluster IDs also swap, so future selections must be versioned by derivation and
polarity rather than carried across by numeric ID alone.

## Independent check against the archived figures

`Kmeans_H_D.png` and `Kmeans_P_D.png` were examined read-only. Using the original
hours-days axis rectangle, limits and 32 known point coordinates, an image-read
diagnostic samples the cluster-color fill at each point. All 32 memberships match
the ten-start partition; two differ from the current partition, after accounting
for arbitrary cluster-ID swaps. No source image is edited or saved.

`archived_plot_partition.json` records the registration, color evidence and
reconstructed membership means. The archived negative mean is -17.076923076923077;
the positive mean is -2.6842105263157894. These are reconstructed means from the
archived partition and exact input points, not a recovered serialized model's
floating-point centers. Their tiny final-digit differences from inverse scaling
are ordinary floating-point arithmetic, not calendar shifts.

**Verified:** current one-start clustering differs from the archived partition;
ten starts recover it on the unchanged point set. **Unresolved:** the precise
historical scikit-learn version, effective restart count and dependency hash.
The PNG metadata names Matplotlib 3.5.3, which does not identify scikit-learn.
Other historical initialization/version behavior could also reach this partition;
matching the archive does not uniquely prove that exactly ten starts were used.

The original plotting code leaves day centers continuous; only hours are rounded
there. Current NumPy rounding correctly maps -16.076923 to -16. A uniform floor
would give the current positive center Day -4, contradicting the published -3.
UTC calendar conversion itself is correct: March 11 minus 17 days is February 22;
minus 16 is February 23. No rounding or UTC repair is justified.

## Reconciled windows and selection status

`published_reference.json` restores March 1 00:00-March 10 23:00 as the authoritative
**literature-reference record** and preserves the February 22 negative-polarity
finding. It is separate from current computations and authorizes no execution.
The existing case's null reference field is deliberately not edited during this
read-only task; its proposed correction is in `proposed_changes_not_applied.json`.

The unchanged `anchor_based_daily_expansion_v1` function, evaluated on saved A
observations for preview only, gives:

| Anchor source / polarity | Deterministic preview | Saved evidence and stopping reason |
|---|---|---|
| Current Day -3 positive, March 8 | March 1-10: 240 inclusive hours, 120 native observations | 91 positive, 0 negative, 29 normal. February 28 has opposite-polarity anomalies. March 11 is outside accepted coverage. |
| Current Day -16 negative, February 23 | February 23-25: 72 hours, 36 native observations | Negative counts 2, 7, 5; zero positives. February 22 is opposite polarity; February 26 is mixed. |
| Published Day -17 negative, February 22 | No valid negative candidate | February 22 has 1 positive, 0 negative and 11 normal observations; the same day predicate rejects it as `opposite_polarity_only`. |

The published-anchor check supplies the literature date/polarity to the existing
day predicate. It does not modify the current centroid. Previews evaluate all
current anchors in memory; `selected_cluster_ids` remains empty in the accepted
case. Output labels distinguish `anchor_evaluated_for_preview` from
`researcher_selected=False`. No preview is an approved experimental window.

March 10 is the current coverage edge: the preview matches the published bounds,
but this alone does not independently establish March 11's polarity or a closed
physical boundary. The ten-day interval spans 239 elapsed hours, 240 inclusive
UTC hour slots and 120 native epochs, ending at March 10 22:00. No interpolation
or duplicate midnight observation is introduced.

The original Live 01 alternatives remain exploratory, rejected-run proposals:
February 20-26 contains both polarities and is not the negative rule-based window.
March 4-10 is a qualifying positive subset but not the full anchor expansion; it
omits 36 native observations on March 1-3, including 30 positive detections.
The saved candidate tool never attempted expansion because all clusters were
unselected. **Researcher-approved experimental windows remain an empty set.**

## Why the seven-day proposals are not a scientific boundary

The existing temporal tool rejects a single 240-hour inspection. Live 01's two
queries both use exactly its 168-hour cap. Proposal validation then requires a
complete proposed window to equal one inspected top-level window; it does not
recognize the union of pages. A read-only contract check confirms that even a
fully read two-page parent is rejected as `proposal_window_not_inspected`.
Thus the current interface prevents this checked 240-hour parent proposal.

This is a verified constraint, not proof of the model's private motivation.
The trace does not establish why the model chose those particular seven-day
boundaries. The earlier negative alternative could have been shorter within the
cap; the missing deterministic preview is a separate problem.

A bounded read-only demonstration covers the unchanged March 1-10 parent with:

- March 1-7: 168 UTC hours, 84 native rows.
- March 8-10: 72 UTC hours, 36 native rows.

The exact union matches all 120 saved parent timestamps, with no overlap or gap.
The parent remains March 1-10; page edges are transport details. Full results and
source pins are in `published_positive_window_read_coverage.json`.

**Proposed interface change:** expose a bounded full-window summary containing
exact parent bounds, native alignment, full counts, daily decisions and quality,
with optional bounded native-row pages. Validate full-parent coverage from the
same pinned source rather than requiring the parent to equal one page. Keep the
existing tool-byte and model-call budgets. A plan of core summaries, preview,
complete-window summaries and focused local-weather reads can remain bounded.
This integration is proposed, not installed in the accepted Agent.

## Agent evidence roles and changes requiring review

`agent_reconciliation_context_for_review.json` separates four roles:
published references/findings, deterministic previews, model exploratory
alternatives and researcher-approved experiments. It preserves the failed run's
source pin and has no approved experiments. It is a review sidecar, not a newly
registered Agent binding or an execution token.

Before any resumption, review these changes:

1. Confirm the paper-reproduction initialization setting, or recover the original
   environment/model record. Explicit n_init=10 reproduces the archived partition;
   approve and pin it before creating a new version of Japan C evidence. Preserve
   current -16 outputs as historical evidence and keep Afghanistan unchanged.
2. Approve shared case-level initialization provenance, published-reference
   metadata, preview-versus-selection separation and full-parent bounded reads.
   Previews must be available before the Agent suggests exploratory alternatives.
   No global day correction or global switch of every case to ten starts.
3. Before any later D run, reconcile its unused k=3 setting with original k=1.5,
   select complete windows explicitly and retain the existing execution controls.
   Original code uses a magnitude-based EPZ expression; it is recorded, not adopted
   as a newly approved physical radius here.

Original A points (38.3,142.37) and current requested coordinates select the same
GIM center (37.5,140), using their respective grid representations. Source GIM
paths differ in the scripts/provenance, and original A includes the event day;
no duplicate-storage comparison or new GIM reconstruction was performed. Neither
explains the verified historical C membership difference. The stale SP year
header is also not a C input and was not used to alter the accepted UTC evidence.

## Verification, preservation and artifacts

The read-only diagnostics assert exact B mask/point-order/feature agreement,
repeatable ten-start results, archived partition agreement, expected previews,
published-negative rejection and complete bounded parent coverage. **117 existing
clustering, planning and Afghanistan regression tests passed in 2.18 seconds.**
Production source and configuration are unchanged; no full-suite rerun is claimed.
The previously accepted test records and scientific evidence remain intact.

Original files, current Framework sources, accepted historical artifacts and the
five failed Live 01 outputs are checked in `preservation_check.json`. Diagnostic
scripts are local-only under the new reconciliation root:

```powershell
.venv\Scripts\python.exe -B -m outputs.e2e04_published_reconciliation_20261122.reconcile
.venv\Scripts\python.exe -B -m outputs.e2e04_published_reconciliation_20261122.inspect_constraints
.venv\Scripts\python.exe -B -m outputs.e2e04_published_reconciliation_20261122.read_archived_partition
.venv\Scripts\python.exe -B -m outputs.e2e04_published_reconciliation_20261122.proposed_integration
.venv\Scripts\python.exe -B -m pytest tests/statistical_clustering tests/workflow/test_window_planning.py tests/regression -q -p no:cacheprovider
```

These scripts create fresh diagnostic files and reject existing destinations;
use a fresh reconciliation root for a repeat. B+C comparisons/tests use
OMP/OPENBLAS/MKL thread counts of one. Original image reads retain PIL's size
guard; reading the large archived figure emits its standard size warning, without
disabling the guard or modifying the image.

The only repository documentation addition is this report. All other new files
are ignored diagnostic artifacts. **No Framework changes were applied.** Work
stops at read-only scientific reconciliation. The earlier recommendation to try
Run 02 does not override this publication-reconciliation hold.
