# CDQAI file version: 2.6.0
"""Optional person-severity review; crash-level severity remains authoritative."""
from __future__ import annotations

import math
import re
import pandas as pd

from cdqai.evidence.objects import Evidence
from cdqai.evidence.severity import Severity
from cdqai.kentucky.records import RecordType
from cdqai.kentucky.quality import QualityCharacteristic
from cdqai.kentucky.systems import TrafficRecordSystem

INJURY_CODES = {"1": "K", "2": "A", "3": "B", "4": "C", "5": "O"}
ORDER = {"O": 0, "C": 1, "B": 2, "A": 3, "K": 4}


def key(value):
    if pd.isna(value):
        return ""
    value = str(value).strip()
    if re.fullmatch(r"\d+\.0", value):
        value = value[:-2]
    return value


def injury_code(value):
    value = key(value)
    return value.lstrip("0") or "0" if value else ""


def quoted_table(value):
    parts = str(value).split(".")
    if len(parts) != 3 or any(not re.fullmatch(r"[A-Za-z_][A-Za-z_0-9]*", p) for p in parts):
        raise ValueError("person_severity.table requires database.schema.table identifiers.")
    return ".".join(f"[{p}]" for p in parts)


def attach_person_severity(dataset, config, logger, db=None):
    cfg = config.raw.get("person_severity", {})
    if cfg.get("enabled") is not True:
        return dataset
    from cdqai.data.database import DatabaseManager
    db = db or DatabaseManager(config, logger)
    # Explicit projection: no names, addresses, birth dates, or license numbers.
    query = ("SELECT [Master File], [Unit Number], [Person Number], [Injury Severity], [YR] FROM "
             + quoted_table(cfg.get("table", "")))
    persons = pd.read_sql(query, db.engine)
    dataset.person_severity_review = review_person_severity(dataset.merged, persons, config)
    logger.info("Person severity review prepared; crash-level priority severity retained.")
    return dataset


def review_person_severity(crashes, persons, config):
    required = ["Master File", "Unit Number", "Person Number", "Injury Severity", "YR"]
    if any(c not in persons for c in required):
        raise ValueError("Person-severity review is missing required schema fields.")
    mfn = config.raw["fields"]["normalized_mfn_field"]
    if any(c not in crashes for c in [mfn, "YR", "KABCO"]):
        raise ValueError("Severity review requires crash identifier, YR, and KABCO.")
    p = persons[required].copy()
    p["_mfn"] = p["Master File"].map(key)
    p["_year"] = p["YR"].map(key)
    p["_unit"] = p["Unit Number"].map(key)
    p["_person"] = p["Person Number"].map(key)
    p["_code"] = p["Injury Severity"].map(injury_code)
    p["_duplicate"] = p.duplicated(["_mfn", "_year", "_unit", "_person"], keep=False)
    groups = {k: g for k, g in p.groupby(["_mfn", "_year"], sort=False) if all(k)}
    severity_cfg = config.raw.get("person_severity", {})
    injured_count_field = severity_cfg.get("crash_injured_count_field", "NumberInjured")
    killed_count_field = severity_cfg.get("crash_killed_count_field", "NumberKilled")
    count_fields = [field for field in (injured_count_field, killed_count_field) if field in crashes.columns]
    rows = []
    for _, crash in crashes[[mfn, "YR", "KABCO", *count_fields]].drop_duplicates().iterrows():
        group = groups.get((key(crash[mfn]), key(crash["YR"])))
        reported = key(crash["KABCO"]).upper()
        known = [] if group is None else [INJURY_CODES[c] for c in group["_code"] if c in INJURY_CODES]
        highest = max(known, key=ORDER.get) if known else ""
        reconciled = 0 if group is None else int(group["_code"].eq("9").sum())
        unresolved = 0 if group is None else int((~group["_code"].isin(INJURY_CODES)).sum())
        bad_keys = False if group is None else bool((group["_duplicate"] | group["_unit"].eq("") | group["_person"].eq("")).any())
        missing_unit = 0 if group is None else int(group["_unit"].eq("").sum())
        missing_person = 0 if group is None else int(group["_person"].eq("").sum())
        complete_keys = None if group is None else (
            group["_unit"].ne("") & group["_person"].ne("")
        )
        duplicate_key_rows = 0 if group is None else int(group.loc[complete_keys, "_duplicate"].sum())
        bad_key_rows = 0 if group is None else int(
            (group["_duplicate"] | group["_unit"].eq("") | group["_person"].eq("")).sum()
        )
        missing_severity = 0 if group is None else int(group["_code"].eq("").sum())
        unmapped_severity = 0 if group is None else int(
            (~group["_code"].isin((*INJURY_CODES, "9", ""))).sum()
        )
        complete = group is not None and unresolved == 0 and not bad_keys
        person_injured = 0 if group is None else int(group["_code"].isin(("2", "3", "4")).sum())
        person_killed = 0 if group is None else int(group["_code"].eq("1").sum())
        reported_injured = _nonnegative_integer(crash.get(injured_count_field))
        reported_killed = _nonnegative_integer(crash.get(killed_count_field))
        counts_comparable = (
            group is not None and not bad_keys and missing_severity == 0 and unresolved == 0
            and reported_injured is not None and reported_killed is not None
        )
        # A known higher injury establishes a discrepancy even when other persons are unresolved.
        conflict = bool(reported in ORDER and highest and not bad_keys and
                        (ORDER[highest] > ORDER[reported] or (complete and highest != reported)))
        status = ("No matched persons" if group is None else "Invalid person keys" if bad_keys else
                  "Unresolved person severity" if unresolved else "Comparable")
        rows.append({"MFN": key(crash[mfn]), "YR": key(crash["YR"]), "CrashKABCO": reported,
                     "HighestKnownPersonSeverity": highest, "PersonSeverityResolved": complete,
                     "Reconciliation09Count": reconciled, "UnresolvedPersonCount": unresolved,
                     "SeverityReviewStatus": status, "SeverityDiscrepancy": conflict,
                     "ReportedInjuredCount": reported_injured, "ReportedKilledCount": reported_killed,
                     "ReportedInjuredField": injured_count_field, "ReportedKilledField": killed_count_field,
                     "PersonInjuredCount": person_injured, "PersonKilledCount": person_killed,
                     "PersonCountsComparable": counts_comparable,
                     "MissingUnitNumberCount": missing_unit, "MissingPersonNumberCount": missing_person,
                     "DuplicatePersonKeyRowCount": duplicate_key_rows,
                     "InvalidPersonKeyRowCount": bad_key_rows,
                     "MissingPersonInjurySeverityCount": missing_severity,
                     "UnmappedPersonInjurySeverityCount": unmapped_severity})
    return pd.DataFrame(rows, columns=["MFN", "YR", "CrashKABCO", "HighestKnownPersonSeverity",
        "PersonSeverityResolved", "Reconciliation09Count", "UnresolvedPersonCount",
        "SeverityReviewStatus", "SeverityDiscrepancy", "MissingUnitNumberCount",
        "MissingPersonNumberCount", "DuplicatePersonKeyRowCount", "InvalidPersonKeyRowCount",
        "MissingPersonInjurySeverityCount", "UnmappedPersonInjurySeverityCount",
        "ReportedInjuredCount", "ReportedKilledCount", "PersonInjuredCount", "PersonKilledCount",
        "ReportedInjuredField", "ReportedKilledField", "PersonCountsComparable"])


def _nonnegative_integer(value):
    if value is None or pd.isna(value):
        return None
    try:
        numeric = float(value)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(numeric) or numeric < 0 or not numeric.is_integer():
        return None
    return int(numeric)


def severity_evidence(review):
    if review is None or review.empty:
        return []
    items = []
    for row in review.to_dict("records"):
        if row.get("InvalidPersonKeyRowCount", 0):
            items.append(Evidence(row["MFN"], RecordType.PERSON, TrafficRecordSystem.CRASH,
                QualityCharacteristic.INTEGRATION, "Invalid Person Record Keys", Severity.MEDIUM, 0.95,
                "One or more matched person records have a missing unit/person number or a duplicate "
                "composite key. This finding identifies a linkage issue; it does not determine which "
                "record is correct.",
                "PERSON_RECORD_KEY_INTEGRITY",
                ["Master File", "YR", "Unit Number", "Person Number"],
                {"invalid_person_key_rows": row["InvalidPersonKeyRowCount"],
                 "missing_unit_number_rows": row.get("MissingUnitNumberCount", 0),
                 "missing_person_number_rows": row.get("MissingPersonNumberCount", 0),
                 "duplicate_person_key_rows": row.get("DuplicatePersonKeyRowCount", 0)},
                source_family="Rule"))
        if row.get("MissingPersonInjurySeverityCount", 0):
            items.append(Evidence(row["MFN"], RecordType.PERSON, TrafficRecordSystem.CRASH,
                QualityCharacteristic.COMPLETENESS, "Missing Person Injury Severity", Severity.LOW, 1.0,
                "One or more matched person records have a blank injury-severity code.",
                "PERSON_INJURY_SEVERITY_COMPLETENESS", ["Injury Severity"],
                {"missing_injury_severity_rows": row["MissingPersonInjurySeverityCount"]},
                source_family="Rule"))
        if row.get("UnmappedPersonInjurySeverityCount", 0):
            items.append(Evidence(row["MFN"], RecordType.PERSON, TrafficRecordSystem.CRASH,
                QualityCharacteristic.UNIFORMITY, "Unmapped Person Injury Severity Code", Severity.LOW, 0.95,
                "One or more person injury-severity values are outside the codes currently recognized "
                "by CDQAI. Verify the source codebook and mapping; no replacement value is inferred.",
                "PERSON_INJURY_SEVERITY_VALIDITY", ["Injury Severity"],
                {"unmapped_injury_severity_rows": row["UnmappedPersonInjurySeverityCount"]},
                source_family="Rule"))
        if row.get("PersonCountsComparable", False) and (
            row["ReportedInjuredCount"] != row["PersonInjuredCount"]
            or row["ReportedKilledCount"] != row["PersonKilledCount"]
        ):
            items.append(Evidence(row["MFN"], RecordType.PERSON, TrafficRecordSystem.CRASH,
                QualityCharacteristic.ACCURACY, "Crash/Person Injury Count Conflict", Severity.MEDIUM, 0.90,
                "Crash-level injured/killed totals do not match counts derived from matched person injury-severity records. "
                "Compare source coverage and coding before correction.",
                "PERSON_INJURY_COUNT_RECONCILIATION",
                [row.get("ReportedInjuredField", "NumberInjured"),
                 row.get("ReportedKilledField", "NumberKilled"), "Injury Severity"],
                {"reported_injured": row["ReportedInjuredCount"],
                 "person_injured": row["PersonInjuredCount"],
                 "reported_killed": row["ReportedKilledCount"],
                 "person_killed": row["PersonKilledCount"]},
                source_family="Rule"))
        if not row["SeverityDiscrepancy"]:
            continue
        items.append(Evidence(row["MFN"], RecordType.PERSON, TrafficRecordSystem.CRASH,
            QualityCharacteristic.ACCURACY, "Crash/Person Severity Conflict", Severity.MEDIUM, 0.95,
            f"Crash-level KABCO is {row['CrashKABCO']}; highest known person injury severity is "
            f"{row['HighestKnownPersonSeverity']}. Review source coding and reconciliation history. "
            "Code 09 remains unresolved; crash-level KABCO still controls crash-priority weighting.",
            "PERSON_SEVERITY_REVIEW", ["KABCO", "Injury Severity"], row,
            source_family="Rule"))
    return items
