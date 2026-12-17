# CDQAI file version: 2.6.2
import pandas as pd
import json
import pytest

from cdqai import main
from cdqai.smoke import run_smoke_test
from cdqai.core.build_info import VERSION


def test_smoke_is_isolated_from_private_config_and_data(tmp_path, monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("Synthetic smoke run tried to load private configuration or data")

    monkeypatch.setattr(main, "load_config", forbidden)
    monkeypatch.setattr(main, "load_dataset", forbidden)
    assert run_smoke_test(tmp_path) == 0
    output = tmp_path / "outputs/smoke"
    evidence = output / "evidence"
    dashboard_data = output / "dashboard_data"
    scores = pd.read_csv(evidence / "model_scores.csv")
    findings = pd.read_csv(evidence / "findings.csv")
    assert len(scores) == 128
    assert scores["MFN"].str.startswith("SYNTHETIC-").all()
    assert findings["CrashYear"].eq(2024).all()
    assert findings["IssueCategories"].str.contains("Narrative Injury Conflict").any()
    assert findings["IssueCategories"].str.contains("Structured Anomaly").any()
    assert findings["CrashSeverityGroup"].ne("unknown").all()
    assert "ReviewFacts" in findings.columns
    assert findings["ReviewFacts"].map(bool).any()
    for name in ("dashboard.html", "reviewer_dashboard.html"):
        assert (output / name).is_file()
    assert (dashboard_data / "dashboard_findings_index.js").is_file()
    assert (evidence / "run_manifest.json").is_file()
    assert sorted(path.name for path in output.iterdir() if path.is_file()) == [
        "dashboard.html",
        "reviewer_dashboard.html",
    ]
    index_text = (dashboard_data / "dashboard_findings_index.js").read_text(encoding="utf-8")
    index = json.loads(index_text.removeprefix("window.CDQAIAllFindings = ").strip().removesuffix(";"))
    assert len(index["records"]) == len(findings)
    detail_files = sorted(dashboard_data.glob("dashboard_finding_details_*.js"))
    assert detail_files
    payload = {}
    for detail_file in detail_files:
        detail_text = detail_file.read_text(encoding="utf-8")
        chunk_text = detail_text.split("] = ", 1)[1].strip().removesuffix(";")
        payload.update(json.loads(chunk_text)["narratives"])
    assert any(row["evidenceSpans"] for row in payload.values())
    dashboard = (output / "dashboard.html").read_text(encoding="utf-8")
    reviewer_dashboard = (output / "reviewer_dashboard.html").read_text(encoding="utf-8")
    assert "Recorded triggers and fields worth checking" in dashboard
    assert "review draft" not in dashboard
    assert json.loads((evidence / "run_manifest.json").read_text())["version"] == VERSION
    assert f"<title>CDQAI {VERSION}</title>" in dashboard
    assert f"Evidence and Review Dashboard \u2014 Version {VERSION}" in dashboard
    assert f"Version {VERSION} \u00b7 Kentucky Transportation Center" in dashboard
    assert 'data-narrative-status="highlighted"' in dashboard
    assert 'Finding MFNs with yellow narrative highlights' in dashboard
    assert '<h2>Loading Findings</h2>' in dashboard
    assert 'Kentucky data corridor' not in dashboard
    assert 'Live analysis' not in dashboard
    assert 'Narrative signals · structured codes · human review' not in dashboard
    assert 'text-align:center' in dashboard
    assert 'class="loading-anomaly-core"' in dashboard
    assert '@media(prefers-reduced-motion:reduce)' in dashboard
    assert 'href="reviewer_dashboard.html"' not in dashboard
    assert 'id="print-flagged"' in dashboard
    assert 'const flaggedCrashes = new Set()' in dashboard
    assert 'id="submit-review-feedback"' not in dashboard
    assert 'id="submit-review-feedback"' in reviewer_dashboard
    assert f"<title>CDQAI {VERSION} Reviewer Dashboard</title>" in reviewer_dashboard
    assert f"Things to look for in CDQAI version {VERSION}" in reviewer_dashboard
    assert "True disagreement" in reviewer_dashboard
    assert "Reasonable match" in reviewer_dashboard
    assert "Unresolved" in reviewer_dashboard
    assert "Nothing is uploaded" in reviewer_dashboard
    assert "NarrativeFull" not in reviewer_dashboard
    assert 'href="dashboard.html"' not in reviewer_dashboard
    assert 'class="pagination-controls"' in dashboard
    for row in payload.values():
        for span in row["evidenceSpans"]:
            assert row["narrativeFull"][span["start"]:span["end"]] == span["text"]


def test_smoke_cannot_be_combined_with_a_real_run():
    with pytest.raises(SystemExit) as error:
        main.main(["--smoke-test", "--run-all"])
    assert error.value.code == 2
