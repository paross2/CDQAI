# CDQAI file version: 2.6.1
from copy import deepcopy
from types import SimpleNamespace
import hashlib

import pandas as pd

from cdqai.core.config import DEFAULT_CONFIG
from cdqai.data.person_severity import review_person_severity, severity_evidence
from cdqai.rules.distraction import NarrativeDistractionFactorRule
from cdqai.rules.narrative_factors import NarrativeTabularFactorRule
from cdqai.rules.validity import (
    ConfiguredCodeDomainValidityRule,
    CrashTemporalConsistencyRule,
    DuplicateCrashRecordRule,
)


def config():
    raw = deepcopy(DEFAULT_CONFIG)
    raw["fields"] = {"normalized_mfn_field": "MFN", "narrative_text_field": "Narrative"}
    return SimpleNamespace(raw=raw)


def test_distraction_phrase_requires_missing_code_and_preserves_exact_span():
    cfg = config()
    cfg.raw["factor_review"]["enabled"] = True
    dataset = SimpleNamespace(
        merged=pd.DataFrame({
            "MFN": ["1", "2", "3"],
            "YR": [2025, 2025, 2025],
            "Narrative": [
                "🚗 Driver was looking down at her cell phone.",
                "Driver was not distracted and did not use a phone.",
                "Driver was texting at the time of the collision.",
            ],
        }),
        factor_records=pd.DataFrame([
            {"FactorType": "human", "MFN": "3", "Year": 2025, "Code": "02"},
        ]),
    )

    evidence = NarrativeDistractionFactorRule().evaluate(dataset, cfg).evidence

    assert [item.mfn for item in evidence] == ["1"]
    span = evidence[0].supporting_values["narrative_spans"][0]
    assert span["text"] == "looking down at her cell phone"
    assert evidence[0].supporting_values["narrative_tabular_conflict_types"] == [
        "Distraction / Phone Use",
    ]
    narrative = dataset.merged.iloc[0]["Narrative"]
    assert narrative[span["start"]:span["end"]] == span["text"]
    assert span["narrative_sha256"] == hashlib.sha256(narrative.encode()).hexdigest()


def test_direct_narrative_factor_conflict_requires_explicit_opposing_values():
    cfg = config()
    cfg.raw["factor_review"]["enabled"] = True
    dataset = SimpleNamespace(
        merged=pd.DataFrame({
            "MFN": ["1", "2", "3"],
            "YR": [2025, 2025, 2025],
            "Narrative": [
                "Driver was drunk and lost control.",
                "Narrative says no construction zone.",
                "Narrative says a tractor trailer was involved.",
            ],
            "DUI Impairment Status": ["N", "Y", "Y"],
            "Is Construction": ["Y", "Y", "N"],
            "Is CMV Related": ["N", "N", "Y"],
        }),
    )

    evidence = NarrativeTabularFactorRule().evaluate(dataset, cfg).evidence

    assert [item.mfn for item in evidence] == ["1", "2"]
    assert evidence[0].supporting_values["narrative_tabular_conflict_category"] == "Human Factors"
    assert evidence[1].supporting_values["narrative_tabular_conflict_category"] == "Environmental Factors"
    assert evidence[0].supporting_values["narrative_tabular_conflict_types"] == ["DUI Impairment Status"]
    assert evidence[1].supporting_values["narrative_tabular_conflict_types"] == ["Is Construction"]
    assert evidence[0].supporting_values["narrative_spans"][0]["text"] == "drunk"


def test_direct_narrative_factor_conflict_accepts_actual_cache_column_aliases():
    cfg = config()
    cfg.raw["factor_review"]["enabled"] = True
    dataset = SimpleNamespace(
        merged=pd.DataFrame({
            "MFN": ["1", "2", "3"],
            "YR": [2025, 2025, 2025],
            "Narrative": [
                "Driver was aggressive and tailgating.",
                "Vehicle departed the roadway.",
                "Hit and run, vehicle fled the scene.",
            ],
            "agressive": ["0", "0", "0"],
            "RoadwayDeparture": ["0", "1", "0"],
            "Hit&RunIndicator": ["N", "N", "N"],
        }),
    )

    evidence = NarrativeTabularFactorRule().evaluate(dataset, cfg).evidence

    assert [item.mfn for item in evidence] == ["1", "3"]
    assert evidence[0].supporting_values["tabular_field"] == "agressive"
    assert evidence[1].supporting_values["tabular_field"] == "Hit&RunIndicator"


def test_temporal_rule_checks_valid_date_year_and_configured_weekday():
    cfg = config()
    cfg.raw["rules"]["temporal_consistency"]["day_of_week_codes"] = {
        "6": "Saturday",
        "7": "Monday",
    }
    frame = pd.DataFrame({
        "MFN": ["valid", "mismatch", "invalid"],
        "CollisionDate": [20240615, 20240615, 20240230],
        "YR": [2024, 2023, 2024],
        "CollisionDayWeekCode": ["6", "7", "6"],
    })

    evidence = CrashTemporalConsistencyRule().evaluate(frame, cfg).evidence

    assert [item.mfn for item in evidence] == ["mismatch", "invalid"]
    assert "year" in evidence[0].message and "weekday" in evidence[0].message.lower()
    assert "not a valid date" in evidence[1].message


def test_configured_code_domain_ignores_blanks_and_flags_only_unmapped_values():
    cfg = config()
    cfg.raw["rules"]["additional_code_domains"]["fields"] = {
        "CollisionType": {"valid_codes": ["01", "02"]}
    }
    frame = pd.DataFrame({"MFN": ["1", "2", "3"], "CollisionType": ["01", "X", ""]})

    evidence = ConfiguredCodeDomainValidityRule().evaluate(frame, cfg).evidence

    assert [item.mfn for item in evidence] == ["2"]
    assert evidence[0].supporting_values["CollisionType"] == "X"


def test_duplicate_rule_avoids_false_duplicates_from_narrative_join_fanout():
    cfg = config()
    rule = DuplicateCrashRecordRule()
    merged = pd.DataFrame({
        "MFN": ["1", "1"],
        "YR": [2025, 2025],
        "CollisionDate": [20250101, 20250101],
        "Narrative": ["First version.", "Second version."],
    })
    cached_dataset = SimpleNamespace(crashes=pd.DataFrame(), merged=merged)

    assert not rule.evaluate(cached_dataset, cfg).evidence

    conflicting_cache = merged.copy()
    conflicting_cache.loc[1, "CollisionDate"] = 20250102
    cached_conflict = rule.evaluate(
        SimpleNamespace(crashes=pd.DataFrame(), merged=conflicting_cache), cfg
    ).evidence
    assert len(cached_conflict) == 1
    assert cached_conflict[0].category == "Conflicting Crash Rows Share Identifier"

    raw_dataset = SimpleNamespace(
        crashes=pd.DataFrame({"MFN": ["1", "1"], "YR": [2025, 2025]}),
        merged=merged,
    )
    evidence = rule.evaluate(raw_dataset, cfg).evidence
    assert len(evidence) == 1
    assert evidence[0].category == "Duplicate Crash Record"
    assert evidence[0].supporting_values["row_count"] == 2


def test_person_count_reconciliation_requires_complete_person_records():
    cfg = config()
    crashes = pd.DataFrame({
        "MFN": ["1"],
        "YR": [2025],
        "KABCO": ["B"],
        "NumberInjured": [1],
        "NumberKilled": [0],
    })
    persons = pd.DataFrame([
        ["1", 1, 1, "2", 2025],
        ["1", 1, 2, "3", 2025],
    ], columns=["Master File", "Unit Number", "Person Number", "Injury Severity", "YR"])

    review = review_person_severity(crashes, persons, cfg)
    conflict = [
        item for item in severity_evidence(review)
        if item.category == "Crash/Person Injury Count Conflict"
    ]
    assert review.iloc[0].PersonCountsComparable
    assert len(conflict) == 1
    assert conflict[0].supporting_values["person_injured"] == 2

    persons.loc[1, "Injury Severity"] = None
    incomplete = review_person_severity(crashes, persons, cfg)
    assert not incomplete.iloc[0].PersonCountsComparable
    assert not any(
        item.category == "Crash/Person Injury Count Conflict"
        for item in severity_evidence(incomplete)
    )
