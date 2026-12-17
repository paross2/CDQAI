<!-- CDQAI file version: 2.6.2 -->
# CDQAI Technical Architecture

`run_cdqai.py` delegates to `cdqai.main`. The `--run-all` workflow loads a `CrashDataset`, runs `RuleEngine`, runs structured and narrative model scoring, converts extreme scores through `cdqai.evidence.model_evidence`, combines evidence in `EvidenceCollection`, synthesizes MFN-level findings through `FindingEngine`, and writes reports and the dashboard.

The Evidence object is the integration contract. Rules and models produce evidence; findings and reports consume evidence. This preserves deterministic traceability while allowing additional detectors to be added without rewriting downstream reporting.

The rule engine evaluates both merged crash records and optional related-record
projections. Current checks cover configured required fields, narrative
completeness and injury signals, configured crash-severity code mappings,
explicit phone/distraction phrase review, eligible person/crash injury counts,
date/year consistency, configured weekday and code-domain mappings, repeated
crash identifiers, optional person-key and injury-code quality, and optional
factor-code domains and `99`/other-code consistency. Findings describe
observable conditions; they do not choose a corrected value. Individual rule
IDs are preserved for audit, while deterministic rules share one source family
for priority and corroboration calculations.

Model thresholds are configured under `model_evidence`. Defaults are 99th percentile for structured and narrative evidence, 99.5th percentile for ensemble evidence, 99.75th percentile for High severity, and 99.9th percentile for Critical severity.
