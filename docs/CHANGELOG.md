<!-- CDQAI file version: 2.6.2 -->
# CDQAI Changelog

## 2.6.2 - Reviewer Validation and Feedback

- Adds a separate, unlinked reviewer dashboard for internal validation, with per-finding True disagreement, Reasonable match, and Unresolved responses.
- Saves reviewed-only feedback through a local Save As picker with a suggested workspace destination; responses remain session-only and exclude narrative text, raw structured values, reviewer identity, and free-text notes.
- Renames the existing crash-selection control to Add to PDF and adds version-specific guidance covering current deterministic review topics.
- Adds a centered Loading Findings display with a custom Kentucky-roadway animation for filtering and detail loading, including reduced-motion support.

See [2.6.2 release notes](RELEASE_NOTES_2.6.2.md), [2.6.1 release notes](RELEASE_NOTES_2.6.1.md), and the [root changelog](../CHANGELOG.md).

## 2.6.1 - Narrative/Structured Data Transparency

- Renames the dashboard filter and deterministic reference to Narrative/Structured Data; adds a pale-pink potential-conflicts panel with a clear review-only disclaimer.
- Expands the reference with factor headings, per-factor phrase lists, structured column aliases, accepted value states, filter behavior, and known matching limitations.
- Separates the phone/distraction phrase and coded-factor check from direct structured-field comparisons.

See [2.6.1 release notes](RELEASE_NOTES_2.6.1.md) and the [root changelog](../CHANGELOG.md).

## 2.6.0 - Narrative/Tabular Review and Run Experience

- Adds direct narrative-versus-tabular review checks for 14 crash-field concepts and phone/distraction language. Evidence is created only for explicit, opposing narrative and tabular values; blank or unknown values remain unresolved.
- Groups selectable conflict types under color-coded Human, Environmental, Vehicle, and Crash Context dashboard cards; improves dashboard loading/filtering feedback.
- Adds a collapsible deterministic phrase reference and documents that these matches are review leads, not proof of causation or coding error.
- Updates the Windows launcher with an elapsed timer, success/failure dialog, dashboard/log actions, `CDQAI-Results-*` output folders, and color-coded console feedback.

See [2.6.0 release notes](RELEASE_NOTES_2.6.0.md) and the [root changelog](../CHANGELOG.md).

## 2.5.2 - AI Powered Crash Data Anomaly Detector

- Expands deterministic QA with configured crash-severity mapping checks, optional person-key and injury-code findings, factor-code domain and `99` consistency checks, and common injury-narrative negation handling.
- Adds review-only narrative distraction consistency, guarded crash/person injury-count reconciliation, date/year consistency, duplicate identifier, and explicitly configured code-domain checks.
- Preserves exact narrative phrase spans for highlighting and increases the default model sentence-review limit from 20 to 100 narratives.
- Groups deterministic rule evidence into one priority source family while preserving individual rule IDs, preventing multiple rules alone from counting as independent corroboration.
- Removes optional generative review drafts and setup utilities; deterministic evidence facts and priority explanations remain.
- Updates the dashboard and user-facing documentation and adds a legible ASCII CDQAI launcher banner.

See [2.5.2 release notes](RELEASE_NOTES_2.5.2.md) and the [root changelog](../CHANGELOG.md).

## 2.5.1 - Public Configuration Privacy

- Replaces provider-specific record labels and source mappings in public code and documentation with generic crash, vehicle, and person concepts.
- Uses generic placeholders for public source configuration and keeps real local source mappings in ignored configuration.
- Changes optional-feature setup to preserve existing local data sources and cache names.

## 2.5.0 - Contributing-Factor Review

- Adds optional Human, Environmental, and Vehicle factor-code loading with explicit local table mappings and projected MFN/year/code columns only.
- Adds per-category multi-select filters to All Findings (OR within a category, AND across categories) using only codes present in configured tabular data, plus year-aware coded-factor details.
- Clearly distinguishes unavailable tabular data from code 99 (None Detected) and adds a separate placeholder for future narrative-derived factors.
- Removes the separate scooter MFN-only PDF control; e-scooter findings remain in the findings tables.
- Paginates All Findings with full-set filtering/sorting and on-demand detail and narrative chunks.

## 2.4.0 - Local E-Scooter Narrative Review

- Adds an opt-in TF-IDF/Logistic Regression narrative classifier trained from a user-configured local CSV with a stratified holdout precision check.
- Compares candidate narratives with a minimal configured crash-identifier/year/unit-code projection and creates review-only evidence when the configured scooter code is absent.
- Adds a separate MFN-only dashboard PDF export; training data, server settings, narratives, and scores are not included in that export.
- Keeps the feature disabled by default and documents that unit type code 12 is provisional and model scores are not calibrated probabilities.

## 2.3.7 - Automated Main-Branch Releases

- Publishes a formal GitHub Release after each successful push to `main`.
- Verifies maintained file versions, tracked-path policy, and source-only tests before release.
- Preserves historical documents, external workbooks, local configuration, and runtime data.

## 2.3.6 - AI Powered Crash Data Anomaly Detector

- Scores complete narratives with overlapping token-budgeted chunks and combined weighted-mean/maximum features; no silent fallback to truncated inputs.
- Rebuilds embedding caches when ordered record/text hashes, model weights, tokenizer, software stack, or chunk settings change. Cache integrity checks reject older or mismatched arrays.
- Re-encodes the full remaining narrative during sentence-removal review; preserves original offsets for highlights and reports complete/limited/unavailable review separately.
- Exports coverage in model scores, finding evidence, dashboard companion data, and manifest summary. Keeps duplicate-ID previews aligned with their original rows.
- Includes the pending dashboard Expand all/Collapse all controls, accurate highlight guidance, release preflight audit, and automatic temporary-workspace cleanup.

## 2.3.5 - Reliable Yellow Narrative Highlights

- Builds on the published 2.3.2 release, retaining analyst guidance, selected-crash PDF reports, severity-aware prioritization, and recorded rule/model narrative spans.
- Normalizes expand-button MFNs to match narrative companion keys, so numeric IDs such as 123.0 load the correct narrative.
- Uses bright yellow highlighting with explicit dark text for supported narrative evidence.
- Adds end-to-end coverage for triggers beyond character 500, Unicode offsets, and narrative lookup from expanded findings.
- Synchronizes every maintained public release file to 2.3.5 using the release inventory.

## 2.3.2 — Plain-Language Analyst Guidance (2026-09-30)

Released conversational, evidence-grounded local Llama drafts. See
[release notes](RELEASE_NOTES_2.3.2.md) and the [root changelog](../CHANGELOG.md).

## 2.3.1 — Analyst Review and Selected-Crash Reports (2026-09-30)

Published the accumulated local changes. See [release notes](RELEASE_NOTES_2.3.1.md)
and the [root changelog](../CHANGELOG.md).

## 2.3.0 — Narrative Evidence and Analyst Review

- Added full-narrative rule highlights and bounded model sentence sensitivity.
- Added local analyst guidance, severity-aware priority, and optional person-severity reconciliation.
- Added offline model loading and corrected the DVMT CountyCode alias.
- See [2.3.0 release notes](RELEASE_NOTES_2.3.0.md) and the [root changelog](../CHANGELOG.md).

## 2.2.5 - Local Setup and Synthetic Validation (2026-09-23)

- Added a fabricated-data smoke run, development dependencies, and beginner setup instructions.
- Deferred narrative imports when disabled and removed a test dependency on private configuration.
- Updated release metadata and documented safe local operation and publication.
- Production analytical behavior is unchanged. See [release notes](RELEASE_NOTES_2.2.5.md) and the [root changelog](../CHANGELOG.md).

## 2.2.3 — Lightweight On-Demand Narrative Evidence

- Moved complete narrative payloads out of `dashboard.html` into `dashboard_narratives.js`.
- Added on-demand rendering when a finding row is expanded.
- Added persisted `finding_evidence.parquet` with full narratives and structured evidence spans.
- Added explicit missing-narrative warnings and analyst spot-check instructions.
- Preserved direct rule phrase highlighting without false token attribution for embedding-only anomalies.


## 2.2.2 — Transparent Narrative Evidence

- Added narratives and rule-grounded phrase highlighting to expanded dashboard findings.
- Added Git, Windows 11, GPU, AI-stack, model, and system provenance reporting.
- Added explicit attribution limitations for embedding-only narrative anomalies.

## 2.1.2 — Collapsible Dashboard & Findings Explorer

- Added collapsible accordion sections for How CDQAI Works, About CDQAI, Top Actionable Findings, and All Findings.
- Added a complete findings explorer with text search, Primary Issue, Evidence Strength, Analyst Priority, and confidence-range filters.
- Added ascending and descending sorting for findings columns and a live visible-findings count.
- Standardized the project directory and launcher/document names to `CDQAI`, `Run_CDQAI.bat`, and `INSTALL.txt`.
- No analytical models, evidence rules, or scoring behavior changed.


## 2.1.1 — Build Metadata & Provenance

- Added centralized build metadata and runtime provenance.
- Added developer, contributor, AI-assistance, and funding attribution.
- Added MIT software license and CC BY 4.0 documentation license.
- Added citation metadata and dashboard About/Provenance content.
- Corrected stale current-release version references and filenames.

# Changelog

## 2.0.2 — Annual Reporting Reliability

### Fixed

- Added robust `CrashYear` mapping using explicit year fields, including `YR`.
- Added collision-date fallback parsing for supported date fields.
- Restored populated annual findings output.

### Changed

- Updated release metadata and Windows launcher to Version 2.0.2.
- Expanded Git exclusions and removed compiled Python artifacts.
- Added standard release metadata and runtime-folder placeholders.

## 2.0.1 — Documentation and Transparency Update

- Expanded the dashboard and documentation to explain the implemented deterministic rules, structured Isolation Forest, narrative embeddings, evidence thresholds, ensemble calculation, finding synthesis, priority formula, and limitations.
- Made the dashboard explanation read active configuration values rather than hard-code thresholds and rule settings.
- Added regression tests for configuration-driven threshold display and accurate disclosure of deterministic, non-LLM finding synthesis.
- Added Version 2.0.1 release notes.

## Version 1.4.0 — Evidence Framework

### Added

- Kentucky-specific record type definitions.
- Kentucky traffic records system definitions.
- Traffic records quality characteristic definitions.
- Severity definitions.
- Evidence dataclass.
- EvidenceBundle dataclass.
- Evidence summary helpers.
- Evidence report writer.
- README version history.

## Version 1.3.0 — Model Layer

### Added

- Structured anomaly detector.
- Narrative embedding manager.
- Narrative anomaly detector.
- Embedding cache.
- Combined model score output.
- Model output report files.

## Version 1.2.0 — Data Layer

### Added

- DatabaseManager.
- CrashDataset and DatasetMetadata.
- SQL Server data loading.
- MFN normalization and merge pipeline.
- Parquet caching.
- Dataset summary and run manifest outputs.

## Version 1.1.0 — Foundation

### Added

- CDQAI project foundation.
- Configuration loader.
- Logging system.
- Runtime folder creation.
- CLI health check.
- Initial package structure.
- Documentation scaffolding.

## 2.0.0 — Unified Evidence Platform
- Integrated structured, narrative, ensemble, and multi-model evidence.
- Added MFN-level finding synthesis and priority ranking.
- Added actionable, top-finding, annual, dashboard, and summary reports.
- Added Windows launcher and Version 2.0 documentation.
- Clarified that CDQAI reports evidence rather than conclusions.

## 2.1.0 — Responsive Analyst Decision Support

- Replaced the wide dashboard findings table with a compact, expandable analyst queue.
- Added responsive viewport-based layout, horizontal table containment, sticky headers, wrapping, print rules, and client-side sorting.
- Added deterministic `ConfidenceScore`, `EvidenceAgreement`, `EvidenceStrength`, `AnalystPriority`, and `RecommendedAction` fields to finding exports.
- Preserved the existing priority score and evidence synthesis logic for backward compatibility.
