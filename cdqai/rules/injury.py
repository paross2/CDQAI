# CDQAI file version: 2.6.0
from __future__ import annotations

import re
import hashlib

import pandas as pd

from cdqai.core.config import CDQAIConfig
from cdqai.evidence.objects import Evidence
from cdqai.evidence.severity import Severity
from cdqai.kentucky.quality import QualityCharacteristic
from cdqai.kentucky.records import RecordType
from cdqai.kentucky.systems import TrafficRecordSystem
from cdqai.rules.base import BaseRule, RuleResult


INJURY_SIGNAL_RE = re.compile(
    r"\b(?:"
    r"injur(?:y|ed|ies)?|"
    r"hurt|pain|"
    r"hospital|"
    r"ems|ambulance|"
    r"transport(?:ed)?|"
    r"airlift(?:ed)?|"
    r"fatal(?:ity)?|"
    r"killed|dead|deceased"
    r")\b",
    flags=re.IGNORECASE,
)
NEGATED_SIGNAL_RE = re.compile(
    r"(?:\bno\b|\bnot\b|\bnever\b|\bwithout\b|\bden(?:y|ies|ied)\b|"
    r"\bnegative\s+for\b|\bruled\s+out\b|\babsence\s+of\b|"
    r"\b\w+n't\b)(?:\W+\w+){0,3}\W*$",
    flags=re.IGNORECASE,
)
NOT_ONLY_RE = re.compile(r"\bnot\s+only\b(?:\W+\w+){0,3}\W*$", re.IGNORECASE)
POST_NEGATION_RE = re.compile(
    r"^\W*(?:\w+\W+){0,2}(?:(?:was|were|is|are|has|have|had|did|does|do)\W+){0,2}"
    r"(?:not\s+(?:needed|required|called|dispatched|involved|reported|present|"
    r"sustained|transported|admitted|occurred|found|confirmed|observed)|"
    r"never\s+(?:needed|required|called|dispatched|involved|reported|present)|"
    r"ruled\s+out|denied|absent|negative)\b",
    re.IGNORECASE,
)
CLAUSE_BOUNDARY_RE = re.compile(r"[.!?;,]|\b(?:but|however|although|except)\b", re.IGNORECASE)


def injury_signal_matches(text: str) -> list[re.Match[str]]:
    """Return injury signals not explicitly negated in their local clause."""
    matches = []
    for match in INJURY_SIGNAL_RE.finditer(text):
        prefix = text[:match.start()]
        boundaries = list(CLAUSE_BOUNDARY_RE.finditer(prefix))
        clause_prefix = prefix[boundaries[-1].end():] if boundaries else prefix
        suffix = text[match.end():]
        suffix_boundaries = list(CLAUSE_BOUNDARY_RE.finditer(suffix))
        clause_suffix = suffix[:suffix_boundaries[0].start()] if suffix_boundaries else suffix
        if NOT_ONLY_RE.search(clause_prefix):
            matches.append(match)
        elif not NEGATED_SIGNAL_RE.search(clause_prefix) and not POST_NEGATION_RE.search(clause_suffix):
            matches.append(match)
    return matches


class NarrativeInjuryConflictRule(BaseRule):
    rule_id = "KY_CRASH_NARRATIVE_INJURY_CONFLICT"
    name = "Narrative injury signal conflicts with coded no-injury value"
    description = "Flags records where the narrative suggests injury/EMS/hospital/fatality but a candidate injury field indicates no injury."

    def is_enabled(self, config: CDQAIConfig) -> bool:
        return bool(config.raw.get("rules", {}).get("injury_conflict", {}).get("enabled", True))

    def evaluate(self, df: pd.DataFrame, config: CDQAIConfig) -> RuleResult:
        mfn = config.raw["fields"]["normalized_mfn_field"]
        narrative = config.raw["fields"]["narrative_text_field"]
        rule_config = config.raw.get("rules", {}).get("injury_conflict", {})

        candidate_fields = list(rule_config.get("injury_field_candidates", []))
        no_injury_values = {
            str(value).strip().lower()
            for value in rule_config.get("no_injury_values", [])
        }

        if narrative not in df.columns:
            return RuleResult(rule_id=self.rule_id, evidence=[])

        available_fields = [field for field in candidate_fields if field in df.columns]

        if not available_fields:
            return RuleResult(rule_id=self.rule_id, evidence=[])

        evidence: list[Evidence] = []

        for field in available_fields:
            coded_values = df[field].fillna("").astype(str).str.strip().str.lower()
            coded_no_injury = coded_values.isin(no_injury_values)
            for _, row in df[coded_no_injury].iterrows():
                narrative_value = "" if pd.isna(row[narrative]) else str(row[narrative])
                matches = injury_signal_matches(narrative_value)
                if not matches:
                    continue
                evidence.append(
                    Evidence(
                        mfn=str(row[mfn]),
                        record_type=RecordType.CRASH,
                        traffic_record_system=TrafficRecordSystem.CRASH,
                        quality_characteristic=QualityCharacteristic.ACCURACY,
                        category="Narrative Injury Conflict",
                        severity=Severity.HIGH,
                        confidence=0.90,
                        message=(
                            "Narrative contains injury, EMS, hospital, or fatality language, "
                            f"but field '{field}' appears to indicate no injury."
                        ),
                        source=self.rule_id,
                        supporting_fields=[narrative, field],
                        supporting_values={
                            narrative: narrative_value[:500],
                            field: row[field],
                            "narrative_spans": [dict(start=m.start(), end=m.end(), text=m.group(),
                                method="direct_rule_phrase", reason=f"Matched injury-language rule; compare with {field}.",
                                narrative_sha256=hashlib.sha256(narrative_value.encode('utf-8')).hexdigest())
                                for m in matches],
                        },
                        source_family="Rule",
                    )
                )

        return RuleResult(rule_id=self.rule_id, evidence=evidence)
