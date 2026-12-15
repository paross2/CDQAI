# CDQAI file version: 2.6.0
from __future__ import annotations

import hashlib
import re

import pandas as pd

from cdqai.core.config import CDQAIConfig
from cdqai.data.dataset import CrashDataset
from cdqai.evidence.objects import Evidence
from cdqai.evidence.severity import Severity
from cdqai.kentucky.quality import QualityCharacteristic
from cdqai.kentucky.records import RecordType
from cdqai.kentucky.systems import TrafficRecordSystem
from cdqai.data.person_severity import key as normalized_key
from cdqai.rules.base import BaseDatasetRule, RuleResult


def _term(*phrases: str) -> re.Pattern[str]:
    return re.compile(r"\b(?:" + "|".join(re.escape(p) for p in phrases) + r")\b", re.IGNORECASE)


DIRECT_NARRATIVE_FACTORS = (
    {
        "field": "Aggressive Driving Action",
        "aliases": ("agressive",),
        "category": "Human Factors",
        "positive": _term("aggressive", "aggressively", "road rage", "erratic", "tailgating", "following too close"),
        "negative": _term("not aggressive", "no aggressive", "denied aggressive", "calm"),
    },
    {
        "field": "Is Aggressive Driving Related",
        "aliases": ("agressive",),
        "category": "Human Factors",
        "positive": _term("aggressive driving", "road rage", "aggressive maneuver", "aggressive action"),
        "negative": _term("not aggressive", "not road rage", "no aggressive driving", "denied aggressive"),
    },
    {
        "field": "DUI Impairment Status",
        "aliases": ("Impaired",),
        "category": "Human Factors",
        "positive": _term("dui", "dwi", "drunk", "intoxicated", "under the influence", "impaired", "alcohol"),
        "negative": _term("not drunk", "not impaired", "not intoxicated", "sober", "no alcohol", "denied alcohol"),
    },
    {
        "field": "Is Lane Departure Related",
        "aliases": ("RoadwayDeparture", "Roadway Departure"),
        "category": "Human Factors",
        "positive": _term("lane departure", "departed the roadway", "ran off road", "left the roadway", "crossed the center line", "crossed centerline", "drifted"),
        "negative": _term("no lane departure", "not lane departure", "not a lane departure", "remained in lane"),
    },
    {
        "field": "Hit and Run Classification",
        "aliases": ("Hit&RunIndicator",),
        "category": "Human Factors",
        "positive": _term("hit and run", "left the scene", "fled the scene", "drove away", "failed to stop"),
        "negative": _term("did not leave", "did not flee", "remained at the scene", "stopped at the scene"),
    },
    {
        "field": "Num Speeding",
        "category": "Human Factors",
        "positive": _term("speeding", "excessive speed", "too fast", "high rate of speed", "well above"),
        "negative": _term("not speeding", "no speeding", "within the speed limit", "below the speed limit"),
    },
    {
        "field": "Vehicle Maneuver",
        "aliases": ("DirectionalAnalysis",),
        "category": "Vehicle Factors",
        "positive": _term("backing", "backed", "turning", "turned", "passing", "passed", "merging", "merged", "changing lanes", "u-turn"),
        "negative": _term("no maneuver", "no improper maneuver"),
    },
    {
        "field": "Vehicle Travel Direction",
        "aliases": ("DirectionalAnalysis", "DirectionfromMilepoint_NSEW_", "DirectionFromCity_NSEW_", "IntersectionWith_Direction_", "RoadwayName_Direction_"),
        "category": "Vehicle Factors",
        "positive": _term("northbound", "southbound", "eastbound", "westbound"),
        "negative": _term("not northbound", "not southbound", "not eastbound", "not westbound"),
    },
    {
        "field": "Manner of Crash",
        "aliases": ("MannerofCollisionCode",),
        "category": "Crash Context",
        "positive": _term("head-on", "head on", "rear-end", "rear end", "sideswipe", "angle crash", "rollover", "ran off road"),
        "negative": _term("not a head-on", "not head-on", "not rear-end", "not a sideswipe"),
    },
    {
        "field": "Traffic Control Type",
        "category": "Environmental Factors",
        "positive": _term("stop sign", "yield sign", "red light", "traffic signal", "traffic light", "flashing light", "railroad crossing"),
        "negative": _term("no stop sign", "no traffic control", "no signal", "no controls"),
    },
    {
        "field": "Is Construction",
        "category": "Environmental Factors",
        "positive": _term("construction zone", "work zone", "road work", "construction", "orange cones", "flagger"),
        "negative": _term("no construction", "not a construction zone", "no work zone"),
    },
    {
        "field": "Is CMV Related",
        "aliases": ("CommercialVehicle",),
        "category": "Vehicle Factors",
        "positive": _term("tractor trailer", "tractor-trailer", "semi truck", "semi-truck", "commercial vehicle", "18 wheeler", "18-wheeler"),
        "negative": _term("not a commercial vehicle", "not cmv", "not a tractor trailer", "no commercial vehicle"),
    },
    {
        "field": "Collision Object",
        "category": "Crash Context",
        "positive": _term("pedestrian", "bicycle", "cyclist", "guardrail", "guard rail", "utility pole", "tree", "fixed object", "deer", "animal"),
        "negative": _term("no pedestrian", "no bicycle", "no fixed object", "did not strike"),
    },
    {
        "field": "Relation to Junction",
        "aliases": ("Intersection", "RampIndicator"),
        "category": "Environmental Factors",
        "positive": _term("intersection", "driveway", "ramp", "interchange", "alley", "median crossover", "junction"),
        "negative": _term("not at an intersection", "not in an intersection", "away from the intersection"),
    },
)
NARRATIVE_CONFLICT_FILTER_TYPES = tuple(
    (spec["category"], spec["field"])
    for spec in DIRECT_NARRATIVE_FACTORS
) + (("Human Factors", "Distraction / Phone Use"),)


def direct_narrative_matches(text: str) -> list[dict[str, object]]:
    matches: list[dict[str, object]] = []
    for spec in DIRECT_NARRATIVE_FACTORS:
        positive = spec["positive"].search(text)
        negative = spec["negative"].search(text)
        match = negative or positive
        if match:
            matches.append({
                "field": spec["field"],
                "category": spec["category"],
                "state": "negative" if negative else "positive",
                "text": match.group(),
                "start": match.start(),
                "end": match.end(),
            })
    return matches


def _explicit_positive(value: object) -> bool:
    if pd.isna(value):
        return False
    normalized = str(value).strip().casefold()
    return normalized in {"y", "yes", "true", "1", "related", "detected", "present"}


def _explicit_negative(value: object) -> bool:
    if pd.isna(value):
        return False
    normalized = str(value).strip().casefold()
    return normalized in {"n", "no", "false", "0", "not related", "none", "none detected", "unrelated", "absent"}


def _numeric_positive(value: object) -> bool:
    if pd.isna(value):
        return False
    try:
        return float(str(value).strip()) > 0
    except (TypeError, ValueError):
        return False


def _tabular_state(field: str, value: object) -> str | None:
    if field == "Num Speeding":
        if _numeric_positive(value):
            return "positive"
        if _explicit_negative(value):
            return "negative"
        return None
    if _explicit_positive(value):
        return "positive"
    if _explicit_negative(value):
        return "negative"
    return None


class NarrativeTabularFactorRule(BaseDatasetRule):
    rule_id = "KY_CRASH_NARRATIVE_TABULAR_FACTOR_CONFLICT"
    name = "Narrative/tabular direct-factor conflict"
    description = "Compares explicit narrative language with direct coded or tabular crash fields."
    config_key = "narrative_tabular_factor_conflicts"

    def is_enabled(self, config: CDQAIConfig) -> bool:
        return (
            config.raw.get("factor_review", {}).get("enabled") is True
            and super().is_enabled(config)
        )

    def evaluate(self, dataset: CrashDataset, config: CDQAIConfig) -> RuleResult:
        mfn_field = config.raw["fields"]["normalized_mfn_field"]
        narrative_field = config.raw["fields"]["narrative_text_field"]
        evidence: list[Evidence] = []

        for _, row in dataset.merged.iterrows():
            text = "" if pd.isna(row.get(narrative_field)) else str(row[narrative_field])
            if not text.strip():
                continue
            mfn = normalized_key(row.get(mfn_field))
            if not mfn:
                continue

            for match in direct_narrative_matches(text):
                field = str(match["field"])
                spec = next(
                    (item for item in DIRECT_NARRATIVE_FACTORS if item["field"] == field),
                    None,
                )
                aliases = tuple(spec.get("aliases", ())) if spec else ()
                tabular_field = next(
                    (
                        candidate
                        for candidate in (field, *aliases)
                        if candidate in dataset.merged.columns
                    ),
                    None,
                )
                if tabular_field is None:
                    continue
                tabular_state = _tabular_state(field, row.get(tabular_field))
                if tabular_state is None or tabular_state == match["state"]:
                    continue

                digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
                conflict_category = str(match["category"])
                evidence.append(Evidence(
                    mfn=mfn,
                    record_type=RecordType.CRASH,
                    traffic_record_system=TrafficRecordSystem.CRASH,
                    quality_characteristic=QualityCharacteristic.ACCURACY,
                    category=f"Narrative/Tabular Conflict: {field}",
                    severity=Severity.LOW,
                    confidence=0.7,
                    message=(
                        f"The narrative states or describes '{match['text']}', which conflicts with "
                        f"the explicit tabular value for {field}. This is a coding-review lead."
                    ),
                    source=self.rule_id,
                    supporting_fields=[narrative_field, tabular_field],
                    supporting_values={
                        narrative_field: text[:500],
                        field: row.get(tabular_field),
                        "tabular_field": tabular_field,
                        "narrative_tabular_conflict_category": conflict_category,
                        "narrative_tabular_conflict_categories": [conflict_category],
                        "narrative_tabular_conflict_types": [field],
                        "narrative_spans": [{
                            "start": match["start"],
                            "end": match["end"],
                            "text": match["text"],
                            "method": "direct_rule_phrase",
                            "reason": f"Narrative/tabular conflict: {field}",
                            "narrative_sha256": digest,
                        }],
                    },
                    source_family="Rule",
                ))
        return RuleResult(rule_id=self.rule_id, evidence=evidence)
