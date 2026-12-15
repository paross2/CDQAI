# CDQAI file version: 2.5.2
from cdqai.evidence.objects import Evidence
from cdqai.evidence.severity import Severity
from cdqai.findings.review_facts import build_review_facts
from cdqai.kentucky.quality import QualityCharacteristic
from cdqai.kentucky.records import RecordType
from cdqai.kentucky.systems import TrafficRecordSystem


def make_evidence(source, supporting_values=None):
    return Evidence(
        "SYNTHETIC-001",
        RecordType.CRASH,
        TrafficRecordSystem.CRASH,
        QualityCharacteristic.ACCURACY,
        "Synthetic Anomaly",
        Severity.HIGH,
        0.99,
        "Fabricated evidence for review-fact tests.",
        source,
        supporting_fields=["StructuredScore_pct"],
        supporting_values=supporting_values or {},
    )


def test_structured_review_facts_report_recorded_percentile():
    evidence = make_evidence("MODEL_STRUCTURED", {"percentile": 99.5})

    fact, = build_review_facts((evidence,))

    assert fact["id"] == "E1"
    assert fact["fields"] == ["StructuredScore_pct"]
    assert "Recorded percentile: 99.5" in fact["text"]
    assert "No individual tail-value field was identified" in fact["text"]


def test_narrative_review_facts_bound_sensitivity_excerpt():
    evidence = make_evidence("MODEL_NARRATIVE", {
        "narrative_spans": [{
            "method": "sentence_removal_sensitivity",
            "text": "FABRICATED " * 100,
        }],
    })

    fact, = build_review_facts((evidence,))

    assert "Recorded sentence-sensitivity excerpt" in fact["text"]
    assert "does not establish why it is unusual" in fact["text"]
    excerpt = fact["text"].split("Recorded sentence-sensitivity excerpt: ", 1)[1]
    excerpt = excerpt.split(". Removing its sentence", 1)[0]
    assert len(excerpt) <= 242
    assert "FABRICATED " * 100 not in fact["text"]
