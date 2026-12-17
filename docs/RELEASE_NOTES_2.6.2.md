<!-- CDQAI file version: 2.6.2 -->
# CDQAI 2.6.2 — Reviewer Validation and Feedback

## What changed

- Adds `reviewer_dashboard.html` as a separate, unlinked dashboard for internal tool validation.
- Adds per-finding reviewer responses: **Not reviewed**, **True disagreement**, **Reasonable match**, and **Unresolved**. Responses persist across filters and pages for the current browser session only.
- Adds a local Save As workflow for reviewed-only CSV feedback. The suggested destination is `outputs/review_feedback`; reviewers must choose that folder in the browser picker. Exports include MFN and finding metadata, but not narrative text, raw structured values, reviewer identity, or free-text notes. No feedback is uploaded.
- Renames the existing crash-selection control to **Add to PDF** and adds version-specific prompts covering current deterministic review topics.
- Adds a centered **Loading Findings** display with a compact, custom Kentucky-roadway animation during filtering and detail loading. It respects reduced-motion settings.
- Keeps reviewer and evidence dashboards independent, with no navigation links between them.

## Validation

Release verification passed: **163 passed, 2 skipped, 2 deselected** with `py -3.14 tools/verify_release.py`. Synthetic smoke dashboard metadata checks and the opt-in Edge regression passed (**1 passed**). The version synchronization and Git inventory checks also passed.

No protected crash data, local configuration, caches, or generated production outputs are included in this release.
