# CDQAI file version: 2.6.0
from __future__ import annotations

from datetime import datetime
import re

import pandas as pd

from cdqai.core.config import CDQAIConfig
from cdqai.data.dataset import CrashDataset
from cdqai.evidence.objects import Evidence
from cdqai.evidence.severity import Severity
from cdqai.findings.severity_context import code_key, severity_code_mapping
from cdqai.kentucky.factor_codes import FACTOR_CATALOGS, normalize_factor_code
from cdqai.kentucky.quality import QualityCharacteristic
from cdqai.kentucky.records import RecordType
from cdqai.kentucky.systems import TrafficRecordSystem
from cdqai.data.person_severity import key as normalized_key
from cdqai.rules.base import BaseDatasetRule, BaseRule, RuleResult


class _BaseFactorRule(BaseDatasetRule):
    def is_enabled(self, config: CDQAIConfig) -> bool:
        return (
            config.raw.get("factor_review", {}).get("enabled") is True
            and super().is_enabled(config)
        )


class CrashSeverityCodeValidityRule(BaseRule):
    rule_id = "KY_CRASH_SEVERITY_CODE_VALIDITY"
    name = "Crash severity code validity"
    description = "Flags nonblank crash-severity values not present in the configured mapping."

    def is_enabled(self, config: CDQAIConfig) -> bool:
        return bool(config.raw.get("rules", {}).get("crash_severity_code_validity", {}).get("enabled", True))

    def required_columns(self, config: CDQAIConfig) -> list[str]:
        fields = config.raw.get("fields", {})
        severity_field = config.raw.get("review_priority", {}).get("severity_field", "")
        return [field for field in (fields.get("normalized_mfn_field"), severity_field) if field]

    def evaluate(self, df: pd.DataFrame, config: CDQAIConfig) -> RuleResult:
        fields = config.raw.get("fields", {})
        mfn_field = fields.get("normalized_mfn_field", "")
        severity_field = config.raw.get("review_priority", {}).get("severity_field", "")
        if not mfn_field or not severity_field:
            raise ValueError("Configure fields.normalized_mfn_field and review_priority.severity_field.")

        valid_codes = set(severity_code_mapping(config))
        invalid = df[
            df[severity_field].map(code_key).ne("")
            & ~df[severity_field].map(code_key).isin(valid_codes)
        ]
        evidence = [
            Evidence(
                mfn=str(row[mfn_field]),
                record_type=RecordType.CRASH,
                traffic_record_system=TrafficRecordSystem.CRASH,
                quality_characteristic=QualityCharacteristic.UNIFORMITY,
                category="Unmapped Crash Severity Code",
                severity=Severity.LOW,
                confidence=0.95,
                message=(
                    f"Crash severity value in '{severity_field}' is not in the configured mapping. "
                    "Verify the source codebook and mapping; no replacement value is inferred."
                ),
                source=self.rule_id,
                supporting_fields=[severity_field],
                supporting_values={severity_field: row[severity_field]},
                source_family="Rule",
            )
            for _, row in invalid.iterrows()
        ]
        return RuleResult(rule_id=self.rule_id, evidence=evidence)


class FactorCodeValidityRule(_BaseFactorRule):
    rule_id = "KY_FACTOR_CODE_VALIDITY"
    name = "Contributing factor code validity"
    description = "Flags nonblank factor codes outside the configured project catalogs."
    config_key = "factor_code_validity"

    def evaluate(self, dataset: CrashDataset, _: CDQAIConfig) -> RuleResult:
        records = _dataset_factor_records(dataset)
        evidence = []
        seen = set()
        for row in records:
            factor_type = _normalized_factor_type(row["FactorType"])
            normalized_code = _normalized_factor_code(row["Code"])
            mfn = normalized_key(row["MFN"])
            year = normalized_key(row["Year"])
            if not factor_type or not normalized_code or not mfn or not year:
                continue
            identity = (factor_type, mfn, year, normalized_code)
            if identity in seen:
                continue
            seen.add(identity)
            catalog = FACTOR_CATALOGS.get(factor_type)
            if catalog is not None and normalized_code in catalog["codes"]:
                continue
            evidence.append(Evidence(
                mfn=mfn,
                record_type=RecordType.CRASH,
                traffic_record_system=TrafficRecordSystem.CRASH,
                quality_characteristic=QualityCharacteristic.UNIFORMITY,
                category="Unmapped Contributing Factor Code",
                severity=Severity.LOW,
                confidence=0.95,
                message=(
                    f"Factor code '{normalized_code}' is not in the current {factor_type or 'unknown'} "
                    "factor catalog. Verify the source codebook and mapping; no replacement is inferred."
                ),
                source=self.rule_id,
                supporting_fields=["FactorType", "Code"],
                supporting_values={
                    "FactorType": factor_type,
                    "Year": year,
                    "Code": row["Code"],
                    "NormalizedCode": normalized_code,
                },
                source_family="Rule",
            ))
        return RuleResult(rule_id=self.rule_id, evidence=evidence)


class FactorNoneDetectedConflictRule(_BaseFactorRule):
    rule_id = "KY_FACTOR_NONE_DETECTED_CONFLICT"
    name = "None Detected factor conflict"
    description = "Flags factor groups containing code 99 and another factor code."
    config_key = "factor_none_detected_conflict"

    def evaluate(self, dataset: CrashDataset, _: CDQAIConfig) -> RuleResult:
        records = _dataset_factor_records(dataset)
        groups: dict[tuple[str, str, str], set[str]] = {}
        for row in records:
            factor_type = _normalized_factor_type(row["FactorType"])
            mfn = normalized_key(row["MFN"])
            year = normalized_key(row["Year"])
            code = _normalized_factor_code(row["Code"])
            if factor_type not in FACTOR_CATALOGS or not mfn or not year or not code:
                continue
            groups.setdefault((factor_type, mfn, year), set()).add(code)

        evidence = []
        for (factor_type, mfn, year), codes in groups.items():
            if "99" not in codes or len(codes) < 2:
                continue
            evidence.append(Evidence(
                mfn=mfn,
                record_type=RecordType.CRASH,
                traffic_record_system=TrafficRecordSystem.CRASH,
                quality_characteristic=QualityCharacteristic.ACCURACY,
                category="Contributing Factor None Detected Conflict",
                severity=Severity.MEDIUM,
                confidence=0.95,
                message=(
                    f"The {factor_type} factor group contains code 99 (None Detected) and another "
                    "code. This identifies a possible inconsistency, not which code is correct."
                ),
                source=self.rule_id,
                supporting_fields=["FactorType", "Code"],
                supporting_values={
                    "FactorType": factor_type,
                    "Year": year,
                    "Codes": sorted(codes),
                },
                source_family="Rule",
            ))
        return RuleResult(rule_id=self.rule_id, evidence=evidence)


class CrashTemporalConsistencyRule(BaseRule):
    rule_id = "KY_CRASH_TEMPORAL_CONSISTENCY"
    name = "Crash date and year consistency"
    description = "Flags invalid crash dates and disagreement between the crash date and reported year/day."

    def is_enabled(self, config: CDQAIConfig) -> bool:
        return bool(config.raw.get("rules", {}).get("temporal_consistency", {}).get("enabled", True))

    def _fields(self, config: CDQAIConfig) -> tuple[str, str, str]:
        cfg = config.raw.get("rules", {}).get("temporal_consistency", {})
        return (
            config.raw["fields"]["normalized_mfn_field"],
            str(cfg.get("date_field", "CollisionDate")),
            str(cfg.get("year_field", "YR")),
        )

    def required_columns(self, config: CDQAIConfig) -> list[str]:
        return list(self._fields(config))

    def evaluate(self, df: pd.DataFrame, config: CDQAIConfig) -> RuleResult:
        cfg = config.raw.get("rules", {}).get("temporal_consistency", {})
        mfn_field, date_field, year_field = self._fields(config)
        date_format = str(cfg.get("date_format", "%Y%m%d"))
        day_field = str(cfg.get("day_of_week_field", "CollisionDayWeekCode"))
        day_codes = {
            str(code).strip().casefold(): str(day).strip().casefold()
            for code, day in cfg.get("day_of_week_codes", {}).items()
        }
        evidence = []
        for _, row in df.iterrows():
            raw_date = row[date_field]
            if pd.isna(raw_date) or not str(raw_date).strip():
                continue
            date_text = str(raw_date).strip()
            if re.fullmatch(r"\d+\.0+", date_text):
                date_text = date_text.split(".", 1)[0]
            issues = []
            try:
                crash_date = datetime.strptime(date_text, date_format).date()
                if crash_date.strftime(date_format) != date_text:
                    raise ValueError("date does not match the configured format exactly")
            except ValueError:
                issues.append(f"{date_field} is not a valid date in format {date_format}.")
                crash_date = None

            if crash_date is not None:
                reported_year = str(row[year_field]).strip()
                if re.fullmatch(r"\d+\.0+", reported_year):
                    reported_year = reported_year.split(".", 1)[0]
                if reported_year:
                    if not reported_year.isdigit():
                        issues.append(f"{year_field} is not an integer year.")
                    elif int(reported_year) != crash_date.year:
                        issues.append(
                            f"{date_field} year ({crash_date.year}) disagrees with {year_field} ({reported_year})."
                        )
                if day_codes and day_field in df.columns and not pd.isna(row[day_field]):
                    reported_day = day_codes.get(str(row[day_field]).strip().casefold())
                    actual_day = crash_date.strftime("%A").casefold()
                    if reported_day and reported_day != actual_day:
                        issues.append(
                            f"The weekday code in {day_field} maps to {reported_day.title()}, but {date_field} falls on "
                            f"{crash_date.strftime('%A')}."
                        )
            if not issues:
                continue
            issue = " ".join(issues)
            evidence.append(Evidence(
                mfn=str(row[mfn_field]),
                record_type=RecordType.CRASH,
                traffic_record_system=TrafficRecordSystem.CRASH,
                quality_characteristic=QualityCharacteristic.ACCURACY,
                category="Crash Date/Year/Weekday Inconsistency",
                severity=Severity.LOW,
                confidence=0.95,
                message=issue + " Verify the source date format and codebook; no value is inferred.",
                source=self.rule_id,
                supporting_fields=[date_field, year_field] + ([day_field] if day_codes else []),
                supporting_values={date_field: raw_date, year_field: row[year_field],
                                   **({day_field: row.get(day_field)} if day_codes else {})},
                source_family="Rule",
            ))
        return RuleResult(rule_id=self.rule_id, evidence=evidence)


class ConfiguredCodeDomainValidityRule(BaseRule):
    rule_id = "KY_CONFIGURED_CODE_DOMAIN_VALIDITY"
    name = "Configured code-domain validity"
    description = "Flags nonblank values outside explicitly configured code domains."

    def _field_domains(self, config: CDQAIConfig) -> dict:
        cfg = config.raw.get("rules", {}).get("additional_code_domains", {})
        return cfg.get("fields", {})

    def is_enabled(self, config: CDQAIConfig) -> bool:
        cfg = config.raw.get("rules", {}).get("additional_code_domains", {})
        return bool(cfg.get("enabled", True)) and bool(self._field_domains(config))

    def required_columns(self, config: CDQAIConfig) -> list[str]:
        return [config.raw["fields"]["normalized_mfn_field"], *self._field_domains(config).keys()]

    def evaluate(self, df: pd.DataFrame, config: CDQAIConfig) -> RuleResult:
        mfn_field = config.raw["fields"]["normalized_mfn_field"]
        evidence = []
        for field, domain in self._field_domains(config).items():
            if isinstance(domain, dict):
                valid_codes = domain.get("valid_codes", [])
            else:
                valid_codes = domain
            if not isinstance(valid_codes, (list, tuple, set)) or not valid_codes:
                raise ValueError(f"rules.additional_code_domains.fields.{field}.valid_codes must be a nonempty list.")
            valid = {str(code).strip().upper() for code in valid_codes}
            values = df[field].fillna("").astype(str).str.strip()
            invalid = df[(values != "") & ~values.str.upper().isin(valid)]
            for _, row in invalid.iterrows():
                evidence.append(Evidence(
                    mfn=str(row[mfn_field]),
                    record_type=RecordType.CRASH,
                    traffic_record_system=TrafficRecordSystem.CRASH,
                    quality_characteristic=QualityCharacteristic.UNIFORMITY,
                    category="Unmapped Configured Code",
                    severity=Severity.LOW,
                    confidence=0.95,
                    message=f"Value in '{field}' is outside its configured code domain; verify the source codebook.",
                    source=self.rule_id,
                    supporting_fields=[field],
                    supporting_values={field: row[field]},
                    source_family="Rule",
                ))
        return RuleResult(rule_id=self.rule_id, evidence=evidence)


class DuplicateCrashRecordRule(BaseDatasetRule):
    rule_id = "KY_DUPLICATE_CRASH_IDENTIFIER"
    name = "Repeated crash identifier"
    description = "Flags repeated crash identifiers in raw crash records, or conflicting rows when using a merged cache."
    config_key = "duplicate_crash_records"

    def evaluate(self, dataset: CrashDataset, config: CDQAIConfig) -> RuleResult:
        cfg = config.raw.get("rules", {}).get(self.config_key, {})
        mfn_field = config.raw["fields"]["normalized_mfn_field"]
        year_field = str(cfg.get("year_field", "YR"))
        crashes = getattr(dataset, "crashes", None)
        raw_source_available = crashes is not None and not crashes.empty
        source = crashes if raw_source_available else dataset.merged
        if mfn_field not in source.columns or year_field not in source.columns:
            return RuleResult(rule_id=self.rule_id, evidence=[])

        candidates = source.copy()
        if not raw_source_available:
            signature_fields = cfg.get(
                "signature_fields", ["CollisionDate", "NumberInjured", "NumberKilled", "KABCO"]
            )
            signature_fields = [field for field in signature_fields if field in candidates.columns]
            if not signature_fields:
                return RuleResult(rule_id=self.rule_id, evidence=[])
            candidates = candidates[[mfn_field, year_field, *signature_fields]].drop_duplicates()
        candidates["_normalized_mfn"] = candidates[mfn_field].map(normalized_key)
        candidates["_normalized_year"] = candidates[year_field].map(normalized_key)
        candidates = candidates[
            candidates["_normalized_mfn"].ne("") & candidates["_normalized_year"].ne("")
        ]
        counts = candidates.groupby(["_normalized_mfn", "_normalized_year"], sort=False).size()
        evidence = []
        for (mfn, year), count in counts[counts > 1].items():
            category = "Duplicate Crash Record" if raw_source_available else "Conflicting Crash Rows Share Identifier"
            message = (
                f"{int(count)} source crash rows share MFN {mfn} and year {year}."
                if raw_source_available else
                f"Distinct configured crash attributes share MFN {mfn} and year {year} in the merged cache; "
                "exact duplicate rows cannot be distinguished from cached join fan-out."
            )
            evidence.append(Evidence(
                mfn=mfn,
                record_type=RecordType.CRASH,
                traffic_record_system=TrafficRecordSystem.CRASH,
                quality_characteristic=QualityCharacteristic.INTEGRATION,
                category=category,
                severity=Severity.MEDIUM,
                confidence=0.90,
                message=message + " Verify the source records before deduplicating.",
                source=self.rule_id,
                supporting_fields=[mfn_field, year_field],
                supporting_values={"year": year, "row_count": int(count),
                                   "signature_fields": signature_fields if not raw_source_available else []},
                source_family="Rule",
            ))
        return RuleResult(rule_id=self.rule_id, evidence=evidence)


def _factor_records(records: pd.DataFrame | None) -> list[dict]:
    if records is None or records.empty:
        return []
    required = {"FactorType", "MFN", "Year", "Code"}
    missing = required.difference(records.columns)
    if missing:
        raise ValueError(f"Factor rule input is missing required columns: {sorted(missing)}")
    return records.to_dict("records")


def _dataset_factor_records(dataset: CrashDataset) -> list[dict]:
    records = getattr(dataset, "factor_records", None)
    if records is None:
        raise RuntimeError("Factor review is enabled, but factor records were not loaded.")
    return _factor_records(records)


def _normalized_factor_type(value: object) -> str:
    return "" if pd.isna(value) else str(value).strip().casefold()


def _normalized_factor_code(value: object) -> str:
    return "" if pd.isna(value) else normalize_factor_code(value)
