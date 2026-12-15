# CDQAI file version: 2.5.2
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass

import pandas as pd

from cdqai.core.config import CDQAIConfig
from cdqai.evidence.objects import Evidence
from cdqai.data.dataset import CrashDataset


@dataclass(frozen=True)
class RuleResult:
    rule_id: str
    evidence: list[Evidence]

    @property
    def count(self) -> int:
        return len(self.evidence)


class BaseRule(ABC):
    """Base class for deterministic Kentucky data quality rules."""

    rule_id: str = "base_rule"
    name: str = "Base Rule"
    description: str = ""

    def is_enabled(self, config: CDQAIConfig) -> bool:
        return True

    def required_columns(self, config: CDQAIConfig) -> list[str]:
        return []

    @abstractmethod
    def evaluate(self, df: pd.DataFrame, config: CDQAIConfig) -> RuleResult:
        """Evaluate the rule against a merged crash dataset."""
        raise NotImplementedError


class BaseDatasetRule(ABC):
    """Base class for deterministic rules that need optional related-record data."""

    rule_id: str = "base_dataset_rule"
    name: str = "Base Dataset Rule"
    description: str = ""
    config_key: str = ""

    def is_enabled(self, config: CDQAIConfig) -> bool:
        return bool(config.raw.get("rules", {}).get(self.config_key, {}).get("enabled", True))

    @abstractmethod
    def evaluate(self, dataset: CrashDataset, config: CDQAIConfig) -> RuleResult:
        raise NotImplementedError
