> Historical implementation/evaluation record. Earlier policy and launch instructions describe that checkpoint; see [current closeout](mvp04_closeout.md) for the final architecture and status. Local machine path prefixes are redacted where present; scientific findings are unchanged.

# Scientific Agent citation reliability integration

2026-11-23. **Citation Reliability Integration Review.** The shared Agent now
uses model-selected Fact IDs for live assessments. Python generates the exact
original pointers and values, then runs the existing strict citation, equality,
native-window, framework and authorization checks. This is an offline software
change; no scientific framework or live model was run.

New artifacts: `outputs/citation_reliability_integration_20261123/`.
The authoritative completed replay is `verified_final/`; earlier development
replays are retained separately. The original Live Run 02 remains rejected.

## Responsibility and contract

| Responsibility | Previous interface | New live interface |
|---|---|---|
| Choose relevant evidence | Model | Model |
| Construct exact source location | Model-authored result ID and JSON Pointer | Python-generated Fact ID catalog and local resolver |
| Repeat observed values | Model-authored `value_json` | Python copies exact source values/types |
| Numerical statements in prose | Digits rejected outside structured facts | Explicit Fact-ID tokens rendered and checked locally |
| Evaluate scientific claims | Existing evidence/framework/language checks and researcher review | Same checks, with three narrowly corrected limitation matches |
| Select or execute an experiment | Researcher only | Researcher only |

Each successful retrieved result produces an evaluation-local catalog. A full
Fact ID is `<result ID>:<20-character content digest>:<short code>`. The digest
binds actual result data, source pins and tool identity. Codes use two base-36
characters, tied to source positions so a smaller publication budget cannot
reassign an ID to another field. The same retrieved inputs produce the same IDs; changed values,
sources, cases or tools produce different namespaces. There is no global fact
database. An ID is valid only after its result was retrieved in the current
evaluation. An identical ID for identical evidence can become current only
after that same evidence is actually retrieved again.

The model receives original `data` unchanged, plus a compact `fact_registry`
catalog. Its `prefix` plus `:` plus a selected code forms the ID. `tree` mirrors
data fields: a scalar leaf is its code; a container is `[own code or null,
children]`. Repeated records share a `columns`/`rows` code table, with field-name
paths relative to each record. `other` retains irregular records. Source values
are not duplicated in the catalog. Indexing is deliberately partial and marked
`truncated` when applicable; raw observation pages remain complete even when
their Fact catalog is partial.

The model-facing assessment schema requires `citation_protocol=fact_registry_v1`.
`observed_facts`, inference/recommendation citations and proposal support use
`{"fact_id":"<published ID>"}`. `proposed_windows` selects IDs for inspected
window objects. The schema contains no model-authored `pointer`, `result_id` or
`value_json` citation fields. In this mode, submitting the legacy citation
structure is rejected rather than silently converted.

For numerical narrative the model writes, for example:

```text
Cluster [[<cluster-ID fact>]] has Day [[<relative-day fact>]] anchor
[[<UTC-timestamp fact>]] and [[<count fact>]] observations.
```

Python replaces only valid complete Fact-ID tokens with exact source scalars.
The rendered text can naturally contain cluster IDs, dates, counts, statistics
or weather measurements. It records every source pointer, value/type and text
span. Bare numbers and mismatched dates remain rejected, even if an unrelated
fact appears elsewhere in the submission. Joining IDs, adding signs, composing
decimals or performing unsupported arithmetic cannot manufacture new numbers.
Structured values are supported as evidence/facts, not interpolated into prose.

Every selected ID resolves against the original successful result and its
current full content digest. The ordinary strict JSON Pointer resolver is still
called; observed values still undergo exact JSON equality. Unknown, fabricated,
stale or uninspected IDs fail closed. Python never guesses intended evidence,
repairs an invalid legacy pointer or retrieves extra evidence during resolution.

## Inspection, repeated metadata and limits

The registry attaches origin metadata: original result ID, exact pointer,
scientific tool, returned case identity, source pins, exact value and JSON type.
Integer/float, boolean/null, categorical strings, UTC strings and structured
values remain distinct. The saved audit index refers back to exact original
results instead of duplicating every scientific array.

The registry allows at most eight result IDs and 384 published facts per result.
Structured values remain inside the existing 5000-byte fact-value limit;
pointers retain the 256-character bound and traversal has a fixed depth bound.
Small arrays are indexed within a fixed limit; large arrays provide a bounded
preview rather than a grid-wide index. IDs not in the published catalog cannot
be cited. This is a small in-memory evaluation index, not a general database.

Parent-window facts retain a common evidence identity across pages. R5/R6's
positive count is one parent value of 91, not two independent observations or
182 positives. Repeated groups are explicitly `counts_not_additive`. The
resolver rejects attempted aggregation of the repeated values. Proposed
windows still require genuinely inspected observations: a window Fact ID alone
does not bypass the complete-parent/native-row checks. All pages and their
citations remain required.

Catalogs count toward the existing **24576-byte tool response** and
**131072-byte history** limits. Resolved assessments/audits also have an explicit
history-size bound and are rejected rather than truncated if expansion would
exceed it. If a view cannot be delivered within history limits, its IDs are
removed and its result is not marked inspected.

Live defaults require Fact IDs and **one submission**; an attempted live legacy
interface or extra submission budget is refused. Limits remain **10 turns,
8 retrievals, 6144 output tokens per response, zero transport/automatic retries,
store=False**. Offline scripted legacy mode retains its historical behavior for
compatibility; it does not grant another live attempt or execution permission.

## Narrow scientific-language corrections

The three Run 02 limitation statements now pass without changing their meaning:

- `do not treat descriptive distances as validated EPZ results`: a narrow
  negative-comparison construction, not affirmative EPZ validation.
- `not a claim ... a unique seismogenic cause`: the attribution noun lies inside
  an explicit limitation, with guards against ambiguous/double negation.
- `distinguish seismic from geomagnetic or other causes`: an attribution-evidence
  request, not an asserted causal verb.

These exceptions do not exempt a later affirmative clause. Unsupported EPZ
membership/validation, claims that unexecuted D passed, unique causal proof and
earthquake prediction claims still fail. Scoped pre-spatial candidate language,
qualified seismic/geomagnetic contributions and post-spatial operational PEIA
identification retain the published-framework policy. Post-spatial identification
requires the existing saved A/B+C/D/EPZ context, method scope and noncontradictory
criteria; it does not require independent proof of a unique physical mechanism.

## Run 02 offline example and compatibility

The original Run 02 has 66 citation occurrences and twelve invalid pointers.
Those artifacts are unchanged. The new example starts from the separately
documented pointer-only diagnostic, selects actual registered IDs, and explicitly
human-amends numerical prose to use source tokens. It is not attributed to the
original model. Cluster evidence references were selected explicitly to retain
the existing per-claim bound; window IDs select the same original intervals.

The actual validator accepts this separate example. Checks demonstrate:

- All 66 original reference occurrences have exact registered counterparts;
  all **24 observed values** remain exact.
- Positive Day -3 and negative Day -17 anchors, including exact saved UTC
  timestamps, render naturally from checked scalar tokens.
- The March 1-10 parent remains **240 inclusive hours / 120 native observations**,
  fully supported by both original pages of **84 and 36** rows. The positive
  count remains 91, negative zero, normal 29.
- February 22 still produces no valid negative candidate. February 23-28 remains
  a separate exploratory comparison. No researcher-selected experiment changes.
- Existing weather context and its limits remain; D and EPZ are unexecuted.
  The researcher may prioritize March independently of the exploratory proposal.

The bounded scripted replay used eight retrievals, nine simulated turns, one
submission and no flags. Largest model tool view: **15365 bytes**. Peak history:
**128178 bytes**, below 131072. This full, verbose replay has only 2894 bytes of
history margin. Live assistant/opaque reasoning items also consume that existing
budget; the hard stop remains in force. Compact assessments and economical
retrieval remain useful, and future live completion is not guaranteed by a
scripted replay. No empirical claim about a new model's Fact-ID compliance is
made without a separately authorized live evaluation.

Legacy schemas and strict pointer/value validation remain available for saved
assessments. A saved accepted Afghanistan assessment still validates. The
original Tohoku Run 02 still reads as rejected. The new Fact-ID saved run
round-trips through the same offline review entry point; altered catalogs are
rejected. Native page/preview review uses the original pinned host context,
without calling tools or adding uninspected results.

## Artifacts and changed paths

Under `outputs/citation_reliability_integration_20261123/`:

| Path | Purpose |
|---|---|
| `verified_final/human_amended_submission_fact_ids.json` | Explicit human-amended, model-facing Fact-ID submission |
| `verified_final/human_amendment_record.json` | Exact amendment description, unchanged values/windows and no approval |
| `verified_final/resolved_assessment_for_human_review.json` | Locally resolved assessment, validator accepted; scientific review pending |
| `verified_final/fact_registry_snapshot.json`, `verified_final/model_fact_catalogs.json` | Deterministic source index and published catalogs |
| `verified_final/offline_fact_interface_run/` | Five standard artifacts from the scripted offline adapter |
| `verified_final/replay_validation.json`, `verified_final/bounded_replay_diagnostic.json` | Exact values, page support and execution-size receipts |
| `verified_saved_fact_roundtrip.json`, `legacy_afghanistan_review.json`, `legacy_tohoku_original_review.json` | Backward/forward saved-assessment checks |
| `focused_release_tests.xml`, `full_offline_release_tests.xml`, `full_offline_release_tests.log` | Authoritative final regression results |
| `baseline.json`, `preservation_check.json`, `artifact_inventory.json` | Previous-output hashes and exact changed-file inventory |
| `replay_run02.py`, `verify_preservation.py`, `execution_commands.json` | Offline reproduction, preservation recipe and commands |

Earlier development results and interrupted preliminary suites are retained
in the same new root; they are not new live attempts or final acceptance records.

Product changes are limited to:

- `src/agent/fact_registry.py`: registry, compact catalogs, strict local resolver,
  typed narrative bindings and size/composition guards.
- `src/agent/scientific_review_agent.py`: Fact-ID submission schema and loop,
  narrow language fixes, numerical validation, source audits and saved reports.
- `examples/run_afghanistan_mvp_agent.py`: shared CLI protocol selection and
  one-submission default for future reviewed use.
- `examples/prepare_pre_spatial_evaluation.py`: future preparation guidance.
- `examples/review_saved_agent_submission.py`: offline Fact/legacy review using
  original pinned context and exact published catalogs.
- `tests/agent/test_fact_registry.py`: new synthetic contract/security tests.
- `tests/agent/test_run02_citation_recovery.py`: updated expectations for the
  specifically approved language fixes; legacy unbound numbers still fail.
- This report and `docs/agent_handoff.md`: integration handoff.

No scientific algorithm, case parameter, source dataset, source grid, existing
selection, protected-execution permission or accepted artifact was changed.

## Validation and readiness

Focused final tests: **239 passed**, zero failures/errors, in 10.41 seconds.
The complete offline suite finished successfully: **2299 passed, 2 skipped,
1 warning**, exit code **0**, in **989.79 seconds**. The skips are unavailable
Windows symlink privileges and the optional sibling weather toolkit/requests
dependency. The warning is the existing deliberate Stage 2 cleanup-failure test.
The final XML and log were recovered after interruption and checked against the
unchanged replay source pins; no duplicate full-suite run was necessary.

The final preservation receipt verifies **all 571 prior output files** against
the pre-task baseline, including the five original Live Run 02 artifacts. Both
case configurations and all scientific source modules remain unchanged. There
are six modified and three added product/test/documentation paths, listed above;
the wider Git working tree also contains preserved changes from earlier tasks.
The separate human-amended example passes the actual validator with no flags;
the original live submission remains `rejected_assessment` with its twelve
invalid citation locations. Legacy Afghanistan and new Fact-ID saved-assessment
reviews both pass. Strict reference/value validation remains in force.

The Fact-ID interface is ready for a future separately authorized bounded live
evaluation, subject to the measured history margin and ordinary human review.
An additional paid run is **not scientifically necessary** to recover or review
the existing pre-spatial content before considering Phase 5. A future paid run
would test unassisted model compliance, not supply missing scientific evidence.
Existing researcher window selection, spatial/EPZ methodology review and
separate execution authorization remain required before any real D progression.
No new review stage or automatic Phase 5 action is introduced.

Stopped at Citation Reliability Integration Review. No OpenAI request, real
Framework A/B+C/D run, automatic live retry or Git publication was performed.
