# CDQAI file version: 2.6.2
import pandas as pd

from cdqai.core.config import DEFAULT_CONFIG, CDQAIConfig
from cdqai.rules.engine import RuleEngine
from cdqai.rules.validity import CrashSeverityCodeValidityRule


class DummyLogger:
    def info(self, *args, **kwargs):
        pass

    def warning(self, *args, **kwargs):
        pass


class DummyDataset:
    def __init__(self, merged):
        self.merged = merged


def test_rule_engine_missing_narrative(tmp_path):
    raw = DEFAULT_CONFIG.copy()
    raw["fields"] = {
        "normalized_mfn_field": "MFN",
        "narrative_text_field": "NarrativeTxt",
    }

    config = CDQAIConfig(raw=raw, project_root=tmp_path)
    df = pd.DataFrame(
        {
            "MFN": ["1", "2"],
            "NarrativeTxt": ["", "Vehicle struck another vehicle."],
            "KABCO": ["O", "unmapped"],
        }
    )

    evidence = RuleEngine(config=config, logger=DummyLogger()).run(DummyDataset(df))
    assert len(evidence.items) >= 1
    assert evidence.items[0].mfn == "1"
    assert any(item.category == "Unmapped Crash Severity Code" for item in evidence.items)


def test_crash_severity_validity_ignores_blank_and_accepts_normalized_codes(tmp_path):
    raw = DEFAULT_CONFIG.copy()
    raw["fields"] = {"normalized_mfn_field": "MFN", "narrative_text_field": "NarrativeTxt"}
    config = CDQAIConfig(raw=raw, project_root=tmp_path)
    frame = pd.DataFrame({"MFN": ["1", "2", "3"], "KABCO": [" k ", None, "X"]})

    evidence = CrashSeverityCodeValidityRule().evaluate(frame, config).evidence

    assert [item.mfn for item in evidence] == ["3"]
    assert evidence[0].supporting_values["KABCO"] == "X"
    assert evidence[0].source_family == "Rule"
