# CDQAI file version: 2.6.1
from __future__ import annotations

import hashlib
import re

import pandas as pd

from cdqai.core.config import CDQAIConfig
from cdqai.data.dataset import CrashDataset
from cdqai.evidence.objects import Evidence
from cdqai.evidence.severity import Severity
from cdqai.data.person_severity import key as normalized_key
from cdqai.kentucky.factor_codes import normalize_factor_code
from cdqai.kentucky.quality import QualityCharacteristic
from cdqai.kentucky.records import RecordType
from cdqai.kentucky.systems import TrafficRecordSystem
from cdqai.rules.base import BaseDatasetRule, RuleResult


_PHONE = r"(?:cell(?:ular)?[\s-]*phone|mobile[\s-]*phone|smartphone|phone|device)"
_DISTRACTION_PATTERNS = (
    re.compile(r"\b(?:texting|texted|text\s+messages?)\b", re.IGNORECASE),
    re.compile(rf"\b(?:using|talking on|looking at|looking down at|checking|reading|typing on)\s+(?:(?:a|the|his|her|their)\s+)?{_PHONE}\b", re.IGNORECASE),
    re.compile(rf"\b{_PHONE}\s+(?:use|usage|conversation|call)\b", re.IGNORECASE),
    re.compile(r"\bdistract(?:ed|ing|ion)?\b", re.IGNORECASE),
)
_NEGATION_BEFORE = re.compile(
    r"\b(?:no|not|never|denied|denies|without|didn't|doesn't|wasn't|weren't)\b"
    r"(?:\W+\w+){0,4}\W*$",
    re.IGNORECASE,
)
_NEGATION_AFTER = re.compile(r"^\W*(?:was not|were not|did not|does not|not|never|denied|ruled out)\b", re.IGNORECASE)


def distraction_matches(text: str) -> list[re.Match[str]]:
    """Return distinct, locally non-negated mentions of distraction or phone use."""
    matches = sorted(
        (match for pattern in _DISTRACTION_PATTERNS for match in pattern.finditer(text)),
        key=lambda match: (match.start(), -(match.end() - match.start())),
    )
    selected = []
    for match in matches:
        if selected and match.start() < selected[-1].end():
            continue
        prefix = text[max(0, match.start() - 80):match.start()]
        suffix = text[match.end():match.end() + 80]
        if _NEGATION_BEFORE.search(prefix) or _NEGATION_AFTER.search(suffix):
            continue
        selected.append(match)
    return selected


class NarrativeDistractionFactorRule(BaseDatasetRule):
    rule_id = "KY_CRASH_NARRATIVE_DISTRACTION_FACTOR_REVIEW"
    name = "Narrative distraction mention without matching coded factor"
    description = "Flags explicit, non-negated phone/distraction mentions absent from configured human-factor codes."
    config_key = "narrative_distraction_factor"

    def is_enabled(self, config: CDQAIConfig) -> bool:
        return (
            config.raw.get("factor_review", {}).get("enabled") is True
            and super().is_enabled(config)
        )

    def evaluate(self, dataset: CrashDataset, config: CDQAIConfig) -> RuleResult:
        cfg = config.raw.get("rules", {}).get(self.config_key, {})
        mfn_field = config.raw["fields"]["normalized_mfn_field"]
        narrative_field = config.raw["fields"]["narrative_text_field"]
        year_field = cfg.get("year_field", "YR")
        allowed_codes = {
            normalize_factor_code(code)
            for code in cfg.get("matching_human_factor_codes", ["02", "04"])
        }
        factor_records = dataset.factor_records
        if factor_records is None:
            raise RuntimeError("Distraction review is enabled, but factor records were not loaded.")
        required_factor_columns = {"FactorType", "MFN", "Year", "Code"}
        if not required_factor_columns.issubset(factor_records.columns):
            raise ValueError("Distraction review factor records are missing required columns.")

        coded: dict[tuple[str, str], set[str]] = {}
        for row in factor_records.to_dict("records"):
            factor_type = str(row.get("FactorType", "")).strip().casefold()
            mfn = normalized_key(row.get("MFN"))
            year = normalized_key(row.get("Year"))
            if factor_type == "human" and mfn and year:
                coded.setdefault((mfn, year), set()).add(normalize_factor_code(row.get("Code")))

        evidence = []
        seen: set[tuple[str, str, str]] = set()
        for _, row in dataset.merged.iterrows():
            text = "" if pd.isna(row.get(narrative_field)) else str(row[narrative_field])
            if not text.strip():
                continue
            mfn = normalized_key(row.get(mfn_field))
            year = normalized_key(row.get(year_field))
            if not mfn or not year:
                continue
            matches = distraction_matches(text)
            if not matches or coded.get((mfn, year), set()).intersection(allowed_codes):
                continue
            digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
            identity = (mfn, year, digest)
            if identity in seen:
                continue
            seen.add(identity)
            spans = [
                {
                    "start": match.start(),
                    "end": match.end(),
                    "text": match.group(),
                    "method": "direct_rule_phrase",
                    "reason": "Explicit distraction or phone-use language; verify the coded factor and report context.",
                    "narrative_sha256": digest,
                }
                for match in matches
            ]
            evidence.append(Evidence(
                mfn=mfn,
                record_type=RecordType.CRASH,
                traffic_record_system=TrafficRecordSystem.CRASH,
                quality_characteristic=QualityCharacteristic.ACCURACY,
                category="Possible Distracted Driving Coding Review",
                severity=Severity.LOW,
                confidence=0.75,
                message=(
                    "The narrative contains explicit, non-negated distraction or phone-use language, "
                    "but no matching human-factor code was found. This is a review signal, not a causal finding."
                ),
                source=self.rule_id,
                supporting_fields=[narrative_field, "HumanFactorCode"],
                supporting_values={
                    narrative_field: text[:500],
                    "narrative_spans": spans,
                    "matching_human_factor_codes": sorted(allowed_codes),
                    "narrative_tabular_conflict_category": "Human Factors",
                    "narrative_tabular_conflict_categories": ["Human Factors"],
                    "narrative_tabular_conflict_types": ["Distraction / Phone Use"],
                },
                source_family="Rule",
            ))
        return RuleResult(rule_id=self.rule_id, evidence=evidence)
