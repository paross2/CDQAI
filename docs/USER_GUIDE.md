<!-- CDQAI file version: 2.6.2 -->
# CDQAI 2.6.2 User Guide

## Purpose

CDQAI prioritizes crash records for human review by combining deterministic evidence and machine-learning evidence. Findings are review leads, not declarations of error.

## Analytical Workflow

### Load and validate

Crash and narrative records are loaded from the configured SQL Server tables, MFNs are normalized, narrative text is normalized, and the sources are merged by MFN.

### Deterministic rules

The rule layer identifies observable conditions:

- missing narratives;
- narratives below the configured minimum length;
- null or blank configured required fields;
- potential injury conflicts between positive narrative language and configured coded no-injury values, with common local negations excluded;
- explicit, non-negated phone-use or distraction language without matching human-factor codes, when factor review is enabled; exact phrases are shown for review and are not treated as proof of causation;
- explicit Narrative/Structured Data conflicts for configured direct factors, including aggressive driving, DUI impairment, lane departure, hit-and-run, speeding, vehicle maneuver/direction, crash manner, traffic control, construction, CMV involvement, collision object, and junction relationship; unknown or blank structured values remain unresolved;
- nonblank crash-severity values not represented in the configured severity mapping;
- optional person-record checks for missing or duplicate unit/person keys and blank or currently unmapped injury-severity codes; and
- person-versus-crash injury/fatality count comparisons only when matched person records, keys, severities, and both crash counts are complete;
- crash-date validity and date/year consistency, plus optional weekday consistency when a verified code map is configured;
- repeated crash identifiers in raw crash records, or conflicting rows sharing an identifier when only merged-cache data is available; and
- additional configured code-domain checks, which remain inactive until verified valid-code lists are supplied.

The sparse-narrative default is 40 characters. The required fields, candidate injury fields, and no-injury values are configurable. Rule evidence describes a condition that warrants review; it does not determine correctness.

The optional person-severity review is disabled by default. Code `09` is kept
unresolved, not classified as invalid. The optional contributing-factor rules
check loaded factor values against the current project catalogs and flag code
`99` (None Detected) coexisting with another code for the same factor group and
year. An unmapped value may indicate a codebook or local-mapping update, not a
proven data error. Person-count reconciliation assumes the matched person rows
cover the crash; incomplete keys or unresolved injury codes suppress the
comparison. Weekday codes are not interpreted unless their mapping is explicitly
configured. Extra code domains must come from the applicable source codebook;
CDQAI does not infer allowed values.

### Structured anomaly model

Approved numeric crash fields are evaluated by an Isolation Forest after median imputation. Identifiers, geography, county codes, raw HHMM time, and context fields are excluded by the field-role policy. There is no robust-scaling step. Records isolated in fewer model partitions receive higher anomaly values. CDQAI percentile-ranks those values as `StructuredScore_pct` so analysts can interpret each record relative to the analyzed dataset.

### Narrative anomaly model

Complete narratives are split into overlapping token-budgeted chunks. Their embeddings are pooled as a weighted mean plus an elementwise maximum, then scored together. Narrative and sentence-review coverage are shown separately in the dashboard. The first run after this upgrade rebuilds older truncated embedding caches.

Narratives are transformed into semantic embeddings using `sentence-transformers/all-MiniLM-L6-v2`. An Isolation Forest identifies embeddings that are isolated from the broader narrative corpus. This can reflect rare events, unusual concept combinations, atypical language or structure, or other semantic differences. The result is percentile-ranked as `NarrativeScore_pct`.

### Evidence thresholds

Default Version 2.6.2 thresholds are:

- Structured Anomaly: 99.0th percentile
- Narrative Anomaly: 99.0th percentile
- Ensemble Anomaly: 99.5th percentile
- High severity: 99.75th percentile
- Critical severity: 99.9th percentile
- Multi-Model Anomaly: at least two qualifying model signals

The dashboard displays values from the active configuration used for the run. Isolation Forest contamination defaults to 2% for both models and sets their decision threshold; it is not the evidence-selection threshold.

### Finding synthesis

Evidence is grouped by MFN. The deterministic Finding Engine assigns a finding type, selects a primary issue, computes priority, and assembles the existing evidence messages into an explanation. Recorded review facts add field-level context from the evidence.

Records supported only by missing- or sparse-narrative evidence remain completeness findings. They enter the actionable queue only when another signal exists for the same MFN.

### Narrative-Derived Classifications

The dashboard includes a separate **Narrative-Derived Classifications** section
for future field-level extraction results. The current release does not produce
these extracted values. Narrative anomaly scores and optional scooter
coding-review alerts remain findings and are not field-level classifications.

### Optional e-scooter narrative review

The local e-scooter classifier is disabled by default. When enabled, CDQAI trains
a TF-IDF/Logistic Regression classifier at run time from a labeled CSV stored
outside the repository, checks its precision on a stratified holdout, and
compares high-scoring narratives with a minimal projection of configured crash
identifier, year, and unit-type code. It emits review evidence only when the configured scooter
unit code is absent. The model score is not a calibrated probability or a
confirmed vehicle classification.

Before enabling it, configure the local `scooter_classifier` section in the
ignored `config/config.yaml`: set the private training-file path and local data
source identifiers and field names, and map `crash_year_field` to the matching
crash-source year field. The CSV defaults to `Narrative` and
`Scooter` columns with `1` as the positive class and `0` as the negative class;
column and label names can be configured. Keep all labeled crash records, connection details, and outputs out of GitHub.
The scooter code is configurable; verify it against the applicable codebook and
change the local setting if needed. The classifier
requires at least five distinct labeled narratives in each class, keeps
duplicate normalized narratives together during its holdout check, and rejects
models whose holdout precision is below the configured minimum.

Potential e-scooter findings remain in the findings tables and still require
human review. There is no separate MFN-only export control.

### Contributing-factor review

The dashboard and deterministic rules can load the coded Human, Environmental,
and Vehicle factor records for a local review run. This feature is disabled by
default. To enable it, configure `factor_review` in the ignored local
`config/config.yaml`:

- Set `enabled: true`.
- For each category, provide one or more local `database.schema.table` entries
  under `tables`.
- Confirm the MFN, year, and factor-code field names against the local schema.

Only MFN, year, and factor-code columns are projected from those tables. Use
generic placeholders in shared configuration; do not put local server names,
credentials, crash records, or training data in the repository.

In **All Findings**, structured coded-factor filters include only codes present in
the configured factor tables; they do not inspect narrative text. Each category
filter supports multiple selected codes.
Within each category, selections match any selected code by default (**Any
(OR)**). Switch to **All (AND)** in that category to require every selected
code. Active filters across categories are combined with AND, regardless of
each category's mode. Record details show the coded factor codes and
descriptions. Code 97 is **Other** and code 99 is **None Detected**.

The **Potential Conflicts between Narrative and Structured Data** panel is
shaded pale pink as a review cue. It separately filters direct
narrative-versus-structured-data signals by specific factor type, grouped into
Human, Environmental, Vehicle, and Crash Context columns. Selections support
Any (OR) or All (AND); selected conflict types are combined with other active
filters using AND. The disclaimer and expandable **Deterministic
Narrative/Structured Data Reference** clarify that these are explicit phrase
checks, not general narrative extraction, a determination of which source is
correct, or proof of causation. The reference lists phrases, structured-field
aliases, recognized values, and matching limitations. Factor data that was not
loaded is identified as unavailable, not interpreted as “None Detected.”

## Priority Levels

The Finding Engine combines substantive severity/confidence contributions and
source-family diversity bonuses. Individual deterministic rule IDs remain
visible, but all deterministic checks share one source family, so multiple rule
matches alone do not count as independent corroboration. Derived ensemble
summaries and narrative completeness do not inflate base-signal agreement.
Narrative priority uses crash-severity weights; see
[ANALYST_GUIDANCE.md](ANALYST_GUIDANCE.md) for the provisional policy.

- **Critical:** priority score of 13 or higher.
- **High:** 10 to less than 13.
- **Medium:** 7 to less than 10.
- **Low:** less than 7.

A higher priority means stronger or more diverse evidence, not a greater proven probability that the record is wrong.

## Output Files

The `Run_CDQAI.bat` launcher places each live run in a new folder under
`outputs` named `CDQAI-Results-MM-DD-YYYY_HHMMAM` (or `...PM`) using local time;
for example, `CDQAI-Results-11-17-2026_1050AM`. On each run, existing folders
using this or the legacy `test_run_live_*` naming are moved into
`outputs/older runs`; they are preserved and are not overwritten. If a folder
for the same minute already exists, the launcher stops rather than replacing
it; start the next run after the clock advances to a new minute.

The current run folder keeps `dashboard.html` and `reviewer_dashboard.html` at
its root. Both dashboards use the same `dashboard_data` index/detail JavaScript
files; keep those files together. CSV and other report exports are in
`evidence`, and the run log is in `logs`.
The prominent **Loading Findings** banner appears while the dashboard initializes,
filters records, or loads expanded finding details. Its motion is disabled when
the operating system requests reduced motion.

While the run is active, the command-window title shows its elapsed time. At
completion, a dialog reports success or failure and runtime, with an option to
open the dashboard after success or the log after failure.

Before a run, the launcher checks imports for packages declared in
`requirements.txt` and uses the selected Python interpreter's `pip` to install
only missing packages. Internet access may be required. If installation fails,
the launcher stops and displays the pip error rather than continuing with a
partial run.

- `evidence.csv` contains one row per evidence signal.
- `findings.csv` groups all signals by MFN.
- `actionable_findings.csv` excludes records supported only by missing or sparse narratives.
- `top_findings.csv` is the ranked analyst queue.
- `annual_findings.csv` summarizes actionable findings by crash year when a supported year field is available.
- `dashboard_summary.csv` contains the metrics displayed on the dashboard.
- `dashboard.html` explains the active rules, models, thresholds, synthesis mechanism, and limitations.
- `reviewer_dashboard.html` provides per-finding analyst feedback and a local CSV download.

## Review Workflow

1. Open `dashboard.html` to inspect findings and use **Add to PDF** when you need a printable local report.
2. Open `reviewer_dashboard.html` to record validation feedback. Expand a finding and select **True disagreement**, **Reasonable match**, or **Unresolved**; **Not reviewed** is the default.
3. Use the independent expand/collapse controls and, in **All Findings**, filter by one or more coded factors.
4. Locate the MFN in the appropriate source system and compare coded fields, narrative text, and supporting evidence.
5. Use **Submit feedback and save CSV** before reloading or closing the reviewer dashboard. In the Save As dialog, choose the project workspace's `outputs/review_feedback` folder. Each file contains only findings with a submitted response, with MFN, run/version identifiers, finding labels, response, and UTC review time. It excludes narratives, raw structured values, reviewer identity, and free-text notes; the dashboard does not upload feedback.
6. Treat MFNs and downloaded feedback as sensitive. Keep the CSV and any PDF in approved local storage; the browser-session responses are not saved automatically.

A high model percentile means unusual relative to this run—not necessarily wrong.
