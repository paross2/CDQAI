<!-- CDQAI file version: 2.6.1 -->
# CDQAI 2.5.2 — AI Powered Crash Data Anomaly Detector

## What changed

- Expands deterministic data-quality checks with configured crash-severity mapping validation, optional person-key and injury-code findings, factor-code domain and `99` consistency checks, and common injury-narrative negation handling.
- Adds a conservative narrative phone/distraction phrase check against coded Human Factor values. Findings retain the exact narrative span and do not claim driver identity or causation.
- Reconciles crash-level injured/killed counts with person records only when identifiers, severity values, and crash totals are complete and comparable.
- Validates crash dates and date/year consistency; weekday-code validation remains inactive unless a verified source mapping is configured.
- Supports additional code-domain validation only for explicitly configured fields and allowed values; no unverified codebook is assumed.
- Detects repeated MFN/year crash groups in raw crash records. For merged-cache data, reports only conflicting configured crash attributes to avoid mistaking join fan-out for duplicates.
- Raises the default bounded narrative sentence-review cap from 20 to 100 records so more narratives can receive sentence-level review and highlights.
- Groups deterministic rule evidence into one priority source family while retaining each rule's identity, so multiple deterministic checks alone do not count as independent corroboration.
- Removes optional local generative review drafts and their setup utilities. Deterministic evidence facts and priority explanations remain; the separate narrative embedding model is unaffected.
- Updates the dashboard and user-facing documentation to describe the expanded deterministic checks and replaces the launcher header with a legible ASCII CDQAI banner.

Findings identify observable conditions or possible inconsistencies. They do
not determine which source value is correct.

## Release metadata

The release name remains **AI Powered Crash Data Anomaly Detector**. The
application version is synchronized to 2.5.2 in runtime, package, example
configuration, citation, launcher, and maintained documentation metadata.

## Validation

Validation: the full test suite passed with 152 passed and 2 skipped. The
source-only release verifier passed with 150 passed, 2 skipped, and 2
workbook-dependent tests deselected. It uses fabricated data and does not read
local configuration, crash data, narratives, or existing outputs. The synthetic
smoke pipeline completed successfully and wrote a dashboard and manifest marked
2.5.2.
