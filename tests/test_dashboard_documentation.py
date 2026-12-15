# CDQAI file version: 2.6.0
from copy import deepcopy

from cdqai.core.config import CDQAIConfig, load_config
from cdqai.reports.dashboard_report import (
    build_deterministic_phrase_reference_html,
    build_how_cdqai_works_html,
)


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


def test_dashboard_documentation_lists_deterministic_human_factor_phrases():
    reference = build_deterministic_phrase_reference_html(load_config())

    assert "Distraction and phone use" in reference
    assert "<code>texting</code>" in reference
    assert "<code>looking down at</code>" in reference
    assert "<code>distracted</code>" in reference
    assert "<code>ruled out</code>" in reference
    assert "approximately 80 characters" in reference
    assert "Direct narrative/tabular factor comparisons" in reference
    assert "Human Factors" in reference
    assert "Crash Context" in reference
