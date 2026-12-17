<!-- CDQAI file version: 2.6.2 -->
# CDQAI 2.6.1 — Narrative/Structured Data Transparency

## What changed

- Renames the dashboard conflict filter and its expandable reference to **Narrative/Structured Data** terminology.
- Labels the filter panel **Potential Conflicts between Narrative and Structured Data**, gives only that panel a subtle pink background, and explains that results are review leads—not claims about source correctness or causation.
- Expands the deterministic reference with factor-domain headings and specific-factor subheadings, exact positive/negative narrative phrases, structured field names and aliases, accepted structured values, and known limitations.
- Explains the filter's Any (OR) and All (AND) behavior and that it intersects with other active dashboard filters.
- Clarifies that phone/distraction phrase matching and its configured coded-factor lookup are separate from direct structured-field comparisons.

## Validation

- Source-only verification: 162 passed, 2 skipped, 2 workbook-dependent tests deselected.
- Synthetic Edge dashboard regression: 1 passed.
- Synthetic smoke pipeline: passed; manifest, dashboard title/header/footer, and updated conflict-panel labels report version `2.6.1`. Outputs were isolated in a temporary directory.

No protected crash data, local configuration, caches, or generated production outputs are included in this release.
