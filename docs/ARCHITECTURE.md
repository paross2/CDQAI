<!-- CDQAI file version: 2.6.1 -->
# CDQAI Architecture

CDQAI is organized around stable architectural layers rather than temporary sprint folders.

## Domain Layer

Defines normalized traffic-record concepts without requiring a particular
provider's physical schema:

- Crash and roadway
- Vehicle
- Person (optional severity comparison, key-integrity checks, and injury-code quality; broader person evaluation is future work)

## Core

Shared utilities such as configuration, logging, path discovery, timing, and run manifests.

## Data

Database access, caching, preprocessing, and dataset objects.

## Models

Structured and narrative model scoring.

## Evidence

The central abstraction of CDQAI. Models, rules, and future detectors produce evidence. Classifiers, explanations, reports, and dashboards consume evidence.

## Rules

Deterministic data quality checks. Rules may evaluate the merged crash frame or
optional related-record projections. Evidence retains its individual rule ID,
while deterministic checks share the `Rule` source family for finding-priority
independence; multiple rules on the same record do not, by themselves, count as
independent corroboration.

Code-domain rules use the configured crash-severity mapping, the currently
recognized person injury-severity codes, and project factor catalogs. They
identify unmapped values without selecting a replacement. Person code `09`
remains unresolved. Factor code `99` is checked for coexistence with another
code in the same factor/year group. The injury narrative rule excludes common,
local-clause negations before emitting spans; the distraction phrase check
likewise provides review excerpts, not full language or participant attribution.
Date/year checks use configured date formats; weekday checks require an explicit
code map. Extra code domains are validated only against supplied codebooks.
Person-count comparisons require complete matched person keys and injury codes.
Duplicate checks prefer raw crash rows; cached merged rows are checked only for
distinct conflicting crash attributes so narrative join fan-out is not mislabeled.

## Classifiers

The `findings/` package transforms evidence into analyst-facing findings. The
separate `classifiers/` package is a reserved extension point.

## Explain

Deterministic explanations are currently assembled by the finding engine.
The separate `explain/` package is a reserved extension point.

## Reports

Writes CSV/JSON reports, the HTML dashboard, its narrative companion file, and
persisted narrative evidence. These are protected local runtime artifacts.
