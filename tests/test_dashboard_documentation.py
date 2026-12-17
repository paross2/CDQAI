# CDQAI file version: 2.6.2
from copy import deepcopy

from cdqai.core.config import CDQAIConfig, load_config
from cdqai.reports.dashboard_report import (
    build_deterministic_phrase_reference_html,
    build_how_cdqai_works_html,
)
from cdqai.rules.narrative_factors import DIRECT_NARRATIVE_FACTORS


def _with_thresholds(**updates: float) -> CDQAIConfig:
    config = load_config()
    raw = deepcopy(config.raw)
    raw["model_evidence"].update(updates)
    return CDQAIConfig(raw=raw, project_root=config.project_root)


def test_dashboard_documentation_uses_active_thresholds():
    config = _with_thresholds(
        structured_percentile=98.25,
        narrative_percentile=98.5,
        ensemble_percentile=99.25,
        high_percentile=99.6,
        critical_percentile=99.95,
    )

    explanation = build_how_cdqai_works_html(config)

    assert "98.25th percentile" in explanation
    assert "98.5th percentile" in explanation
    assert "99.25th percentile" in explanation
    assert "99.6th percentile" in explanation
    assert "99.95th percentile" in explanation


def test_dashboard_documentation_discloses_deterministic_synthesis():
    explanation = build_how_cdqai_works_html(load_config())

    assert "deterministic Finding Engine" in explanation
    assert "Recorded triggers, fields worth checking, and priority rationales" in explanation
    assert "Unmapped crash severity" in explanation
    assert "unmapped factor codes are reported" in explanation
    assert "multiple rules alone do not increase source diversity" in explanation


def test_dashboard_documentation_discloses_all_structured_conflict_terms():
    reference = build_deterministic_phrase_reference_html(load_config())

    assert "<h3>Human Factors</h3>" in reference
    assert "<h3>Environmental Factors</h3>" in reference
    assert "<h3>Vehicle Factors</h3>" in reference
    assert "<h3>Crash Context</h3>" in reference
    assert "<h4>Distraction / Phone Use</h4>" in reference
    assert "<code>texting</code>" in reference
    assert "<code>looking down at</code>" in reference
    assert "<code>distracted</code>" in reference
    assert "<code>ruled out</code>" in reference
    assert "first negative phrase found takes priority" in reference
    assert "The first candidate column present" in reference
    assert "Any (OR)" in reference
    assert "All (AND)" in reference
    assert "the next 80 characters" in reference
    assert "tabular" not in reference.casefold()
    for spec in DIRECT_NARRATIVE_FACTORS:
        assert f'<h4>{spec["field"]}</h4>' in reference
        assert spec["field"] in reference
        for term in (*spec["positive"].terms, *spec["negative"].terms):
            assert f"<code>{term}</code>" in reference
