<!-- CDQAI file version: 2.6.1 -->
# Deterministic analyst review context and priority

Finding explanations, recorded review context, and recommendations are generated
deterministically from the evidence.

## What recorded review facts can establish

Rule evidence identifies the rule, supporting field names, and available coded values.
Structured-model evidence includes observed values outside the cohort's 1st-99th
percentile range when available. These comparisons describe unusual values; they do
not establish which field caused an Isolation Forest score. Some unusual combinations
have no individually extreme field, and the dashboard says so. Narrative scores do
not establish that a particular word caused an anomaly.

Review facts accompany the original evidence with stable E-numbers. They may include
bounded sentence-sensitivity excerpts that show which narrative sentences affected
the fitted anomaly score. Such sensitivity does not establish a cause, an error, or
a contradiction. These facts are recorded evidence context, not generated advice,
and do not change a finding, score, or rank.

A narrow deterministic phrase check can flag explicit phone-use or distraction
language when matching Human Factor codes are absent and factor review is enabled.
It is a coding-review lead, not causal attribution or general human-factor
extraction; inspect the exact narrative excerpt and its surrounding context.

## Priority policy

Blank narratives are excluded from semantic model fitting and percentile ranking.
The ensemble renormalizes available model weights. A single available model does
not create additional ensemble or multi-model evidence. Derived summaries do not
inflate agreement/confidence when base evidence is available. Missing/sparse narrative
rules remain unchanged; they remain visible as completeness evidence.

Configure `review_priority.severity_field` to the actual crash-level maximum-severity
column. The default name is `KABCO`, with K/A/B/C/O code meanings supplied by the
project owner. If that field/code is unavailable, severity is unknown; it is not
assumed to be property-damage-only. Numeric codes require a separately reviewed mapping.

| Crash code | Narrative-model priority multiplier | Missing/sparse narrative bonus |
|---|---:|---:|
| K | 1.0 | +1.5 |
| A | 1.0 | +1.0 |
| B or C | 0.75 | +0.25 |
| O | 0.5 | +0.0 |
| Unknown | 1.0 | +0.0 |

These are provisional, editable review-policy choices, not empirically calibrated
weights. The multiplier affects the narrative model's severity/confidence contribution
to finding priority, not the raw anomaly percentile. Structured and deterministic
substantive evidence remain eligible regardless of crash severity. Completeness adds
only the bounded bonus once; it cannot independently add a model-agreement bonus or
raise confidence. Completeness-only findings remain outside the actionable queue.
Deterministic rule IDs remain individually visible, but share one source family for
priority and corroboration. Multiple rule findings alone do not count as independent
evidence sources.

Review the displayed rationale and compare representative findings privately before
adopting these weights. A severe crash is not automatically a data-quality error.

## Verification scope

Tests use fabricated evidence to verify recorded review facts, bounded narrative
sensitivity excerpts, severity mappings, priority, and source-family signal counting.
Production-record ranking should be reviewed privately before adopting provisional
priority weights.
