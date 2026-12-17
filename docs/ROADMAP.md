<!-- CDQAI file version: 2.6.2 -->
# CDQAI Roadmap

## Current baseline

The current application includes configured source/cache loading, deterministic crash-data rules,
structured and narrative models, evidence collection, finding synthesis, local
reports, and an interactive dashboard. The synthetic smoke run and user guide
support local setup. See VERSION for the current release.

Version 2.4.0 added an optional local e-scooter narrative classifier. It is
disabled by default, relies on private user-supplied labels and configured
vehicle-record sources, and does not change crash coding. The scooter code is
configurable and must be confirmed against the applicable codebook.

Version 2.5.0 adds optional coded-factor filters and record details for Human,
Environmental, and Vehicle factors. It projects only configured identifiers,
years, and factor codes from local sources. Factor-specific narrative predictions are not
implemented; the dashboard states this limitation explicitly. The separate
scooter MFN-only PDF control has been removed.

The current deterministic rules also check configured crash-severity mappings,
person-key and person-injury-code quality, eligible crash/person injury counts,
date/year consistency, repeated crash identifiers, and factor-code domains and
`99` consistency. A conservative phone/distraction phrase check can expose an
uncoded human-factor review lead when factor data is loaded. Additional code
domains and weekday validation require explicit source-code mappings. Full
person, vehicle, driver, and crash-to-unit relationship validation remains
future work.

## Next work, after local analyst review

Future research may evaluate broader narrative-derived factors beyond the
current narrow phone/distraction phrase check. Any broader category-specific
model will require supervised training, negation/context handling, supporting
excerpts, and analyst validation. Do not present synthetic examples or
candidate vocabulary as production training data.

1. Make MFN normalization and duplicate handling consistent across joins and reports.
2. Validate embedding caches against narrative content and model identity.
3. Validate the corrected base-signal agreement and provisional severity weights.
4. Improve specific explanations, recommended actions, and crash-year fallback.
5. Measure embedding runtime and memory at the intended dataset scale.
6. Use analyst dispositions to evaluate thresholds and scoring weights.

Full vehicle/person relationship validation remains part of the intended scope.
Optional local LLM assistance was removed; broader narrative fact extraction
requires separate design and validation. No new feature version is assigned
until its scope is agreed. Historical release notes preserve earlier milestone
descriptions.

See DEVELOPMENT_REVIEW.md for the evidence behind these priorities. Real-data
runs and output review are performed privately by authorized users.
