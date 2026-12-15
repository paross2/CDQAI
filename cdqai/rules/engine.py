# CDQAI file version: 2.6.0
from __future__ import annotations

import logging
from dataclasses import dataclass, field

from cdqai.core.config import CDQAIConfig
from cdqai.data.dataset import CrashDataset
from cdqai.evidence.engine import EvidenceCollection
from cdqai.evidence.objects import Evidence
from cdqai.rules.base import BaseRule
from cdqai.rules.completeness import RequiredFieldCompletenessRule
from cdqai.rules.distraction import NarrativeDistractionFactorRule
from cdqai.rules.narrative_factors import NarrativeTabularFactorRule
from cdqai.rules.injury import NarrativeInjuryConflictRule
from cdqai.rules.narrative_quality import MissingNarrativeRule, SparseNarrativeRule
from cdqai.rules.validity import (
    CrashSeverityCodeValidityRule,
    CrashTemporalConsistencyRule,
    ConfiguredCodeDomainValidityRule,
    DuplicateCrashRecordRule,
    FactorCodeValidityRule,
    FactorNoneDetectedConflictRule,
)


DEFAULT_RULES: tuple[type[BaseRule], ...] = (
    MissingNarrativeRule,
    SparseNarrativeRule,
    RequiredFieldCompletenessRule,
    NarrativeInjuryConflictRule,
    CrashSeverityCodeValidityRule,
    CrashTemporalConsistencyRule,
    ConfiguredCodeDomainValidityRule,
)
DATASET_RULES = (
    FactorCodeValidityRule,
    FactorNoneDetectedConflictRule,
    NarrativeDistractionFactorRule,
    NarrativeTabularFactorRule,
    DuplicateCrashRecordRule,
)


@dataclass
class RuleEngine:
    config: CDQAIConfig
    logger: logging.Logger
    rule_classes: tuple[type[BaseRule], ...] = field(default_factory=lambda: DEFAULT_RULES)

    def run(self, dataset: CrashDataset) -> EvidenceCollection:
        from cdqai.data.person_severity import severity_evidence
        all_evidence: list[Evidence] = severity_evidence(getattr(dataset, "person_severity_review", None))

        total_rules = len(self.rule_classes) + len(DATASET_RULES)
        self.logger.info("Running Kentucky Rule Engine with %s rules.", total_rules)

        for rule_class in self.rule_classes:
            rule = rule_class()

            if not rule.is_enabled(self.config):
                self.logger.info("Skipping disabled rule: %s", rule.rule_id)
                continue

            missing_columns = [column for column in rule.required_columns(self.config)
                               if column not in dataset.merged.columns]
            if missing_columns:
                self.logger.warning(
                    "Skipping rule %s because configured column(s) are absent: %s",
                    rule.rule_id,
                    ", ".join(missing_columns),
                )
                continue

            self.logger.info("Evaluating rule: %s — %s", rule.rule_id, rule.name)
            result = rule.evaluate(dataset.merged, self.config)
            self.logger.info("Rule %s generated %s evidence item(s).", result.rule_id, f"{result.count:,}")
            all_evidence.extend(result.evidence)

        for rule_class in DATASET_RULES:
            rule = rule_class()
            if not rule.is_enabled(self.config):
                self.logger.info("Skipping disabled rule: %s", rule.rule_id)
                continue
            self.logger.info("Evaluating dataset rule: %s — %s", rule.rule_id, rule.name)
            result = rule.evaluate(dataset, self.config)
            self.logger.info("Rule %s generated %s evidence item(s).", result.rule_id, f"{result.count:,}")
            all_evidence.extend(result.evidence)

        self.logger.info("Kentucky Rule Engine generated %s total evidence item(s).", f"{len(all_evidence):,}")
        return EvidenceCollection(items=all_evidence)
