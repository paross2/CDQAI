# CDQAI file version: 2.6.2
import json
import logging

import pandas as pd

from cdqai.reports.dashboard_report import (
    _build_reviewer_dashboard_document,
    _findings_table,
    _write_paginated_findings_assets,
)


def test_all_findings_table_includes_filters_and_unique_table_id():
    frame = pd.DataFrame([
        {
            "MFN": "123",
            "CrashYear": 2024,
            "PrimaryIssue": "Narrative Anomaly",
            "PriorityLevel": "High",
            "ConfidenceScore": 98.5,
            "EvidenceStrength": "Strong",
            "EvidenceCount": 3,
            "AnalystPriority": "Immediate Review",
            "EvidenceAgreement": "Multiple sources agree",
            "RecommendedAction": "Review narrative and coded fields",
            "IssueCategories": "Narrative Anomaly; Ensemble Anomaly",
            "QualityCharacteristics": "Accuracy",
            "Explanation": "Test explanation",
            "RuleIDs": "MODEL_NARRATIVE; MODEL_ENSEMBLE",
        }
    ])
    rendered = _findings_table(frame, "all-findings-table", include_filters=True)
    assert 'id="all-findings-table"' in rendered
    assert 'class="filter-issue"' in rendered
    assert 'class="filter-strength"' in rendered
    assert 'class="filter-narrative"' in rendered
    assert 'Has yellow highlights' in rendered
    assert 'class="flag-review"' in rendered
    assert 'data-categories="Narrative Anomaly; Ensemble Anomaly"' in rendered
    assert 'aria-label="Add crash 123 to PDF"' in rendered
    assert "> Add to PDF</label>" in rendered
    assert 'class="filter-confidence-min"' in rendered
    assert 'all-findings-table-finding-detail-0' in rendered
    assert 'data-human-factors="[]"' in rendered
    assert 'data-factor-type="human"' in rendered
    assert 'data-factor-type="environmental"' in rendered
    assert 'data-factor-type="vehicle"' in rendered
    assert 'class="factor-filter-label factor-filter-human"' in rendered
    assert 'class="factor-filter-label factor-filter-environmental"' in rendered
    assert 'class="factor-filter-label factor-filter-vehicle"' in rendered
    assert rendered.count('class="factor-match-all"') == 3
    assert 'Any (OR)' in rendered
    assert 'All (AND)' in rendered
    assert 'background:#1d4ed8;border-color:#1d4ed8;color:white' in rendered
    assert 'background:#15803d;border-color:#15803d;color:white' in rendered
    assert 'background:#6b21a8;border-color:#6b21a8;color:white' in rendered
    assert "Structured factor data not loaded." in rendered
    assert 'type="checkbox" class="factor-option" value="01"' not in rendered
    assert "Structured coded factors" in rendered
    assert "These filters use only factor codes present in the configured structured data" in rendered
    assert "Potential Conflicts between Narrative and Structured Data" in rendered
    assert "deterministic narrative phrase checks disagree with a recognized structured value" in rendered
    assert "do not claim that either source is correct" in rendered
    assert "Deterministic Narrative/Structured Data Reference" in rendered
    assert "Human Factors" in rendered
    assert "Environmental Factors" in rendered
    assert "Vehicle Factors" in rendered
    assert "Crash Context" in rendered
    assert 'value="DUI Impairment Status"' in rendered
    assert 'value="Vehicle Maneuver"' in rendered
    assert 'value="Distraction / Phone Use"' in rendered
    assert 'class="factor-filter-label factor-filter-human narrative-conflict-card"' in rendered
    assert 'class="factor-filter-label factor-filter-environmental narrative-conflict-card"' in rendered
    assert 'class="factor-filter-label factor-filter-vehicle narrative-conflict-card"' in rendered
    assert 'class="factor-filter-label factor-filter-crash-context narrative-conflict-card"' in rendered
    assert 'class="factor-filter-title"' in rendered
    assert 'class="filter-search-row"' in rendered
    assert 'class="filter-options-grid"' in rendered
    assert 'class="factor-filter-row"' in rendered
    assert 'class="filter-footer"' in rendered
    assert 'grid-template-columns:repeat(3,minmax(0,1fr))' in rendered
    assert '@media(max-width:850px)' in rendered
    assert '@media(max-width:560px)' in rendered
    assert 'border:1px solid #d8dee5;border-radius:5px;background:white' in rendered
    assert 'border:1px solid #f0cdd4;border-radius:5px;background:#fff5f7' in rendered
    assert 'border:1px solid #b42318;border-radius:5px;background:#b42318;color:white' in rendered
    assert 'max-height:300px;overflow:auto' in rendered
    assert 'narrative-conflict-match-all' in rendered
    assert 'grid-template-columns:repeat(4,minmax(0,1fr))' in rendered
    assert 'background:#c2410c;border-color:#c2410c;color:white' in rendered
    assert 'class="filter-count loading-status"' in rendered
    assert "Loading findings…" in rendered


def test_reviewer_dashboard_is_separate_and_exports_reviewed_metadata_only():
    standard = (
        "<!doctype html><html><head><title>CDQAI 2.6.1</title><style>body{}</style>"
        "</head><body><h2>Evidence and Review Dashboard — Version 2.6.1</h2>"
        "<section><h2>About This Run</h2></section>"
        "<script>window.test=true;</script>"
        "</body></html>"
    )
    reviewer = _build_reviewer_dashboard_document(standard, "2.6.1", "run-123")

    assert '<body class="reviewer-dashboard">' in reviewer
    assert "<title>CDQAI 2.6.1 Reviewer Dashboard</title>" in reviewer
    assert "<h2>Reviewer Dashboard — Version 2.6.1</h2>" in reviewer
    assert 'href="dashboard.html"' not in reviewer
    assert 'href="reviewer_dashboard.html"' not in reviewer
    assert "Things to look for in CDQAI version 2.6.1" in reviewer
    assert "True disagreement" in reviewer
    assert "Reasonable match" in reviewer
    assert "Unresolved" in reviewer
    assert "window.CDQAIReviewerForm" in reviewer
    assert "CDQAIBuildFeedbackCsv" in reviewer
    assert "Feedback run ID:</strong> <code>run-123</code>" in reviewer
    assert '"run-123"' in reviewer
    assert "__CDQAI_RUN_ID__" not in reviewer
    assert "NarrativeFull" not in reviewer
    assert standard.startswith("<!doctype html><html><head><title>CDQAI 2.6.1</title>")


def test_factor_codes_are_rendered_and_bound_to_crash_year():
    from cdqai.reports.dashboard_report import _factor_lookup

    frame = pd.DataFrame([{
        "MFN": "123",
        "CrashYear": 2024,
        "PrimaryIssue": "Narrative Anomaly",
        "PriorityLevel": "High",
        "ConfidenceScore": 98.5,
        "EvidenceStrength": "Strong",
        "EvidenceCount": 3,
    }])
    records = pd.DataFrame([
        {"FactorType": "human", "MFN": 123.0, "Year": 2024, "Code": 2},
        {"FactorType": "human", "MFN": 123, "Year": 2023, "Code": "04"},
        {"FactorType": "environmental", "MFN": 123, "Year": 2024, "Code": "99"},
    ])
    rendered = _findings_table(
        frame,
        "all-findings-table",
        include_filters=True,
        factor_lookup=_factor_lookup(records),
        factor_data_loaded=True,
    )
    assert 'data-human-factors="[&quot;02&quot;]"' in rendered
    assert "Cell Phone" in rendered
    assert "None Detected" in rendered
    assert 'type="checkbox" class="factor-option" value="02"' in rendered
    assert 'type="checkbox" class="factor-option" value="04"' in rendered
    assert 'class="factor-match-all" disabled' not in rendered
    assert 'type="checkbox" class="factor-option" value="01"' not in rendered
    assert 'width:18px;min-width:18px;height:18px;padding:0' in rendered
    assert 'disabled' not in rendered


def test_paginated_all_findings_keeps_details_out_of_initial_table(tmp_path):
    frame = pd.DataFrame([{
        "MFN": str(index),
        "CrashYear": 2024,
        "PrimaryIssue": "Narrative Anomaly",
        "PriorityLevel": "High",
        "ConfidenceScore": 98.5,
        "EvidenceStrength": "Strong",
        "EvidenceCount": 3,
        "AnalystPriority": "Immediate Review",
        "NarrativeTabularConflictCategories": ["Human Factors"],
        "NarrativeTabularConflictTypes": ["DUI Impairment Status"],
        "IssueCategories": "Narrative Anomaly",
        "EvidenceAgreement": "Narrative Model",
        "RecommendedAction": "Review narrative",
    } for index in range(101)])
    narratives = {
        str(index): {
            "narrativeFull": f"Synthetic narrative {index}",
            "evidenceSpans": [],
        }
        for index in range(101)
    }

    index_name = _write_paginated_findings_assets(
        frame, tmp_path, {}, False, narratives, logging.getLogger(__name__)
    )
    index_text = (tmp_path / index_name).read_text(encoding="utf-8")
    index = json.loads(index_text.removeprefix("window.CDQAIAllFindings = ").strip().removesuffix(";"))
    assert index["pageSize"] == 100
    assert len(index["records"]) == 101
    assert index["records"][0][14] == ["Human Factors"]
    assert index["records"][0][15] == ["DUI Impairment Status"]
    assert index["detailPrefix"] == "dashboard_data/dashboard_finding_details_"
    assert "Synthetic narrative" not in index_text
    chunks = sorted((tmp_path / "dashboard_data").glob("dashboard_finding_details_*.js"))
    assert len(chunks) == 1
    assert index_name == "dashboard_data/dashboard_findings_index.js"
    chunk_text = chunks[0].read_text(encoding="utf-8")
    chunk = json.loads(chunk_text.split("] = ", 1)[1].strip().removesuffix(";"))
    assert "Synthetic narrative 100" in chunk["narratives"]["100"]["narrativeFull"]
    assert "Narrative Model" in chunk["details"]["100"]

    rendered = _findings_table(frame, "all-findings-table", include_filters=True, paginated=True)
    assert 'class="pagination-controls"' in rendered
    assert 'class="page-status loading-status"' in rendered
    assert 'data-paginated="true"' in rendered
    assert "Synthetic narrative 0" not in rendered
    assert "<tbody></tbody>" in rendered
