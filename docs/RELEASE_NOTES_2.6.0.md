<!-- CDQAI file version: 2.6.2 -->
# CDQAI 2.6.0 — Narrative/Tabular Review and Run Experience

## What changed

- Adds direct narrative-versus-tabular review checks for 14 crash-field concepts across Human Factors, Environmental Factors, Vehicle Factors, and Crash Context.
- Adds exact conflict-type selections in All Findings. The dashboard reference documents the matching concepts and current phone/distraction phrases.
- Flags only clear, explicit opposing narrative and tabular signals. Blank, unknown, and unrecognized tabular values remain unresolved; findings are review leads, not proof of error or causation.
- Adds visible dashboard loading and filtering states.
- Improves the Windows launcher with a live elapsed-time title, a completion dialog with dashboard/log actions, and `CDQAI-Results-*` dated output folders.
- Adds console color cues for run status, log levels, file paths, progress bars, and project/output locations. Saved log files remain plain text.

## Compatibility and interpretation

The rule compares explicit phrases with recognized values in the available merged crash fields. Field aliases account for current source-column names. This is not general narrative extraction and does not infer a cause, driver identity, or which data source is correct. Analysts should check the full narrative and source record.

## Validation

- Source-only verification: 162 passed, 2 skipped, 2 workbook-dependent tests deselected.
- Synthetic Edge dashboard regression: 1 passed.
- Synthetic smoke pipeline: passed; run manifest and dashboard report version `2.6.0`. Outputs were isolated in a temporary directory.

No protected crash data, local configuration, caches, or generated production outputs are included in the release.
