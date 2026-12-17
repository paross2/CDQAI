# CDQAI file version: 2.6.2
from __future__ import annotations

import html
import json
import logging
from datetime import datetime
import re
import hashlib
import uuid

import pandas as pd

from cdqai.core.config import CDQAIConfig
from cdqai.core.build_info import (AI_ATTRIBUTION, REPOSITORY_URL, CONTRIBUTING_DEVELOPER, CONTRIBUTOR_TITLE, DISCLAIMER, DOCUMENTATION_LICENSE, FUNDING_ACKNOWLEDGMENT, INSTITUTION, LEAD_DEVELOPER, LEAD_TITLE, ORGANIZATION, RELEASE_NAME, SOFTWARE_LICENSE, collect_build_info)
from cdqai.data.dataset import CrashDataset
from cdqai.evidence.engine import EvidenceCollection
from cdqai.findings.finding import Finding
from cdqai.findings.severity_context import GROUPS, priority_settings
from cdqai.kentucky.factor_codes import FACTOR_CATALOGS, factor_description, normalize_factor_code
from cdqai.reports.review_selection import (
    REVIEW_CONTROLS,
    REVIEWER_CONTROLS,
    REVIEWER_SCRIPT,
    REVIEWER_STYLES,
    REVIEW_SCRIPT,
)
from cdqai.rules.narrative_factors import (
    DIRECT_NARRATIVE_FACTORS,
    DirectNarrativeFactor,
    NARRATIVE_CONFLICT_FILTER_TYPES,
)
from cdqai.reports.finding_report import _year_map


DASHBOARD_LOADING_STYLES = """
.dashboard-loading-status{display:grid;grid-template-columns:1fr;justify-items:center;gap:4px;margin:18px 0;padding:clamp(14px,2vw,20px);overflow:hidden;border:1px solid #264d69;border-radius:12px;background:linear-gradient(120deg,#0b1c2d,#123653 62%,#0d4b59);box-shadow:0 12px 30px #102a4330;color:#e8f4ff;text-align:center}
.dashboard-loading-status[hidden]{display:none}
.dashboard-loading-copy{position:relative;z-index:1}
.dashboard-loading-copy h2{margin:0;color:#fff;font-size:clamp(1.45rem,3vw,2.05rem);line-height:1.15}
.dashboard-loading-detail{position:absolute!important;width:1px;height:1px;padding:0!important;margin:-1px!important;overflow:hidden;clip:rect(0,0,0,0);white-space:nowrap;border:0}
.dashboard-loading-art{display:block;width:100%;max-width:560px;max-height:125px;margin:0 auto;overflow:visible}
.loading-map-outline{fill:#143a50;stroke:#38a3a0;stroke-width:2;opacity:.72}
.loading-flow-line{fill:none;stroke:#78d5ce;stroke-width:1.5;stroke-dasharray:4 7;opacity:.52}
.loading-source-label{fill:#b5d1df;font:700 10px Segoe UI,Arial,sans-serif;letter-spacing:1.4px}
.loading-text-line{fill:#a8c6d5;opacity:.7}
.loading-structured-cell{fill:#2c8290;stroke:#75d8cf;stroke-width:1;opacity:.85}
.loading-road-edge{fill:none;stroke:#7191a1;stroke-width:48;stroke-linecap:round;opacity:.75}
.loading-road{fill:none;stroke:#172a38;stroke-width:42;stroke-linecap:round}
.loading-road-mark{fill:none;stroke:#f4d58b;stroke-width:2;stroke-dasharray:13 16;stroke-linecap:round;animation:loading-road-flow 1.15s linear infinite}
.loading-vehicle{transform-box:view-box;animation:loading-vehicle-travel 9s linear infinite}
.loading-vehicle-two{animation-delay:-4.6s}
.loading-vehicle-body{fill:#64d5cb;stroke:#d9fff6;stroke-width:1}
.loading-vehicle-window{fill:#173a51}
.loading-data-dot{fill:#a7fff0;filter:drop-shadow(0 0 4px #80ffe8);transform-box:view-box;animation:loading-data-travel 4.4s linear infinite}
.loading-data-dot-two{animation-delay:-2.2s;fill:#ffd166}
.loading-road-dot{fill:#d7fbff;filter:drop-shadow(0 0 4px #81e9df);transform-box:view-box;animation:loading-road-travel 6s linear infinite}
.loading-road-dot-two{animation-delay:-3s;fill:#ffd166}
.loading-anomaly-ring{fill:none;stroke:#ffc857;stroke-width:2;transform-box:fill-box;transform-origin:center;animation:loading-anomaly-pulse 2.8s ease-out infinite}
.loading-anomaly-core{fill:#ffc857;filter:drop-shadow(0 0 5px #ffb938)}
.loading-scan-beam{fill:url(#loading-scan-gradient);transform-box:view-box;animation:loading-scan-sweep 5.2s ease-in-out infinite}
@keyframes loading-road-flow{to{stroke-dashoffset:-29}}
@keyframes loading-vehicle-travel{from{transform:translateX(-8%)}to{transform:translateX(108%)}}
@keyframes loading-data-travel{from{transform:translateX(4%)}to{transform:translateX(77%)}}
@keyframes loading-road-travel{from{transform:translateX(0)}to{transform:translateX(92%)}}
@keyframes loading-scan-sweep{0%,12%{transform:translateX(-15%);opacity:0}25%,72%{opacity:.72}90%,100%{transform:translateX(920%);opacity:0}}
@keyframes loading-anomaly-pulse{0%,58%,100%{transform:scale(.7);opacity:.28}72%{transform:scale(1.6);opacity:.9}85%{transform:scale(1);opacity:.5}}
@media(max-width:720px){.dashboard-loading-art{max-height:105px}}
@media(prefers-reduced-motion:reduce){.dashboard-loading-status *{animation:none!important;transition:none!important}}
"""

DASHBOARD_LOADING_MARKUP = '''<section id="dashboard-loading-status" class="dashboard-loading-status" role="status" aria-live="polite" aria-atomic="true">
<div class="dashboard-loading-copy">
<h2>Loading Findings</h2>
<p id="dashboard-loading-detail" class="dashboard-loading-detail">Loading the findings.</p>
</div>
<svg class="dashboard-loading-art" viewBox="0 0 840 190" aria-hidden="true" focusable="false">
<defs>
<linearGradient id="loading-scan-gradient" x1="0" x2="1">
<stop offset="0" stop-color="#6fffe0" stop-opacity="0"/>
<stop offset=".5" stop-color="#6fffe0" stop-opacity=".2"/>
<stop offset="1" stop-color="#6fffe0" stop-opacity="0"/>
</linearGradient>
<filter id="loading-glow" x="-80%" y="-80%" width="260%" height="260%">
<feGaussianBlur stdDeviation="3" result="blur"/>
<feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge>
</filter>
</defs>
<path class="loading-map-outline" d="M63 36 119 27 169 34 220 29 269 39 322 34 369 44 418 40 463 51 512 49 555 63 601 66 636 79 665 76 688 88 679 101 650 104 627 116 598 115 577 129 543 125 518 140 481 136 456 151 423 143 396 155 366 144 337 150 309 136 280 137 253 122 222 120 195 104 166 100 142 84 114 77 91 61Z"/>
<text class="loading-source-label" x="125" y="58">NARRATIVE</text>
<text class="loading-source-label" x="566" y="58">STRUCTURED CODES</text>
<rect class="loading-text-line" x="125" y="68" width="116" height="4" rx="2"/>
<rect class="loading-text-line" x="125" y="78" width="82" height="4" rx="2"/>
<rect class="loading-text-line" x="125" y="88" width="101" height="4" rx="2"/>
<rect class="loading-structured-cell" x="566" y="67" width="24" height="20" rx="3"/>
<rect class="loading-structured-cell" x="597" y="67" width="24" height="20" rx="3"/>
<rect class="loading-structured-cell" x="628" y="67" width="24" height="20" rx="3"/>
<path class="loading-flow-line" d="M245 78 C340 42 462 42 564 78"/>
<path class="loading-flow-line" d="M229 88 C347 117 458 117 566 84"/>
<circle class="loading-data-dot" cx="251" cy="76" r="3.5"/>
<circle class="loading-data-dot loading-data-dot-two" cx="251" cy="91" r="3"/>
<path class="loading-road-edge" d="M24 128 C185 119 296 137 426 128 S676 117 816 128"/>
<path class="loading-road" d="M24 128 C185 119 296 137 426 128 S676 117 816 128"/>
<path class="loading-road-mark" d="M24 128 C185 119 296 137 426 128 S676 117 816 128"/>
<g class="loading-vehicle">
<rect class="loading-vehicle-body" x="88" y="111" width="35" height="13" rx="5"/>
<path class="loading-vehicle-window" d="M96 112h12l5 5H94Z"/>
<circle cx="97" cy="125" r="2.5" fill="#122536"/><circle cx="115" cy="125" r="2.5" fill="#122536"/>
</g>
<g class="loading-vehicle loading-vehicle-two">
<rect class="loading-vehicle-body" x="155" y="129" width="35" height="13" rx="5" style="fill:#f4b860"/>
<path class="loading-vehicle-window" d="M163 130h12l5 5h-19Z"/>
<circle cx="164" cy="143" r="2.5" fill="#122536"/><circle cx="182" cy="143" r="2.5" fill="#122536"/>
</g>
<circle class="loading-road-dot" cx="45" cy="127" r="2.5"/>
<circle class="loading-road-dot loading-road-dot-two" cx="45" cy="131" r="2"/>
<circle class="loading-anomaly-ring" cx="704" cy="109" r="9"/>
<circle class="loading-anomaly-core" cx="704" cy="109" r="3.5"/>
<rect class="loading-scan-beam" x="0" y="20" width="96" height="145"/>
</svg>
</section>'''


def _table(df: pd.DataFrame) -> str:
    if df.empty:
        return '<p class="empty">No records in this section.</p>'
    return df.to_html(index=False, border=0, classes="data", escape=True)




def _canonical_mfn(value: object) -> str:
    """Normalize MFN values so integer, float, and string forms join reliably."""
    if value is None or pd.isna(value):
        return ""
    text = str(value).strip()
    if re.fullmatch(r"[+-]?\d+\.0+", text):
        text = text.split(".", 1)[0]
    return text


def _canonical_year(value: object) -> str:
    if value is None or pd.isna(value):
        return ""
    text = str(value).strip()
    if re.fullmatch(r"\d+\.0+", text):
        text = text.split(".", 1)[0]
    return text


def _factor_lookup(records: pd.DataFrame | None) -> dict[tuple[str, str, str], list[str]]:
    lookup: dict[tuple[str, str, str], set[str]] = {}
    if records is None or records.empty:
        return {}
    for row in records.itertuples(index=False):
        factor_type = str(getattr(row, "FactorType", "")).strip().lower()
        if factor_type not in FACTOR_CATALOGS:
            continue
        key = (
            factor_type,
            _canonical_mfn(getattr(row, "MFN", "")),
            _canonical_year(getattr(row, "Year", "")),
        )
        code = normalize_factor_code(getattr(row, "Code", ""))
        if all(key) and code:
            lookup.setdefault(key, set()).add(code)
    return {key: sorted(codes) for key, codes in lookup.items()}


def _factor_detail_html(
    mfn: str,
    year: str,
    factor_lookup: dict[tuple[str, str, str], list[str]],
    factor_data_loaded: bool,
) -> str:
    if not factor_data_loaded:
        coded = '<p class="loading-note">Structured coded-factor data was not loaded. Configure and enable factor review to show these records.</p>'
    elif not year:
        coded = '<p class="loading-note">The crash year is unavailable, so factor rows cannot be matched safely.</p>'
    else:
        groups = []
        found = False
        for factor_type, catalog in FACTOR_CATALOGS.items():
            codes = factor_lookup.get((factor_type, mfn, year), [])
            found = found or bool(codes)
            items = "".join(
                f'<li><strong>{html.escape(code)}</strong> — '
                f'{html.escape(factor_description(factor_type, code))}</li>'
                for code in codes
            )
            content = f'<ul>{items}</ul>' if items else '<p>No linked factor codes were returned.</p>'
            groups.append(f'<h5>{html.escape(catalog["label"])}</h5>{content}')
        coded = "".join(groups)
        if not found:
            coded = '<p class="loading-note">No factor codes matched this MFN and crash year.</p>' + coded
    return (
        f'<div class="detail-wide coded-factors"><h4>Structured coded factors</h4>{coded}</div>'
        '<div class="detail-wide narrative-derived-factors"><h4>Narrative-derived factors</h4>'
        '<p class="loading-note">Placeholder — narrative-derived factor detection is not implemented. '
        'This section is separate from the structured coded-factor filters.</p></div>'
    )


def _factor_filter_html(factor_type: str, lookup: dict[tuple[str, str, str], list[str]], loaded: bool) -> str:
    catalog = FACTOR_CATALOGS[factor_type]
    disabled = "" if loaded else " disabled"
    codes = {
        code
        for (category, _, _), values in lookup.items()
        if category == factor_type
        for code in values
    }
    options = "".join(
        f'<label style="display:flex;flex-direction:row;align-items:flex-start;gap:8px;'
        f'padding:6px 4px;font-size:14px;font-weight:400;color:#17202a;cursor:pointer">'
        f'<input type="checkbox" class="factor-option" value="{html.escape(code)}"{disabled} '
        f'style="width:18px;min-width:18px;height:18px;padding:0;margin:2px 0 0;flex:0 0 18px">'
        f'<span style="flex:1;overflow-wrap:anywhere">{html.escape(code)} — '
        f'{html.escape(factor_description(factor_type, code))}</span></label>'
        for code in sorted(codes)
    )
    state = "" if loaded else ' aria-disabled="true"'
    load_note = "" if loaded else '<p class="loading-note">Structured factor data not loaded. Configure and enable factor review.</p>'
    return (
        f'<details class="factor-filter" data-factor-type="{factor_type}" data-label="{html.escape(catalog["label"])}"{state}>'
        f'<summary>All {html.escape(catalog["label"])}</summary>'
        '<div class="factor-filter-menu" style="width:100%;min-width:100%;max-height:300px;overflow:auto;'
        'padding:8px;background:white;border:1px solid #aeb9c4;border-radius:5px">'
        '<div class="factor-filter-actions">'
        f'<button type="button" class="factor-select-all"{disabled}>Select all</button> '
        f'<button type="button" class="factor-clear"{disabled}>Clear</button> '
        f'<label class="factor-match-all-label"><span>Any (OR)</span>'
        f'<input type="checkbox" class="factor-match-all" aria-label="Require all selected codes"{disabled}> '
        '<span>All (AND)</span></label></div>'
        f'{options}{load_note}'
        '</div></details>'
    )


def _build_narrative_lookup(dataset: CrashDataset, mfn_field: str, narrative_field: str) -> dict[str, str]:
    """Return the longest nonblank narrative for each canonical MFN."""
    lookup: dict[str, str] = {}
    frames = [dataset.merged, dataset.narratives]
    for frame in frames:
        if frame is None or frame.empty or mfn_field not in frame.columns or narrative_field not in frame.columns:
            continue
        for mfn_value, narrative_value in zip(frame[mfn_field], frame[narrative_field]):
            key = _canonical_mfn(mfn_value)
            narrative = "" if pd.isna(narrative_value) else str(narrative_value)
            if key and narrative.strip() and len(narrative) > len(lookup.get(key, "")):
                lookup[key] = narrative
    return lookup


def _analysis_summary(analysis, narrative):
    if not analysis or analysis.get("narrative_sha256") != hashlib.sha256(narrative.encode("utf-8")).hexdigest():
        return "Full-text model coverage unavailable for this displayed narrative."
    if analysis.get("status") != "complete":
        return "Full-text model analysis not completed for this narrative."
    review = analysis.get("review", {})
    status = review.get("status", "unavailable")
    if status in {"complete", "limited"}:
        explanation = f"Sentence review: {review.get('sentences_tested', 0)} of {review.get('sentences_total', 0)} sentences tested ({status})."
    else:
        explanation = {"disabled": "Sentence review disabled.", "not_selected": "Sentence review not selected under the review limit or score threshold.",
                       "input_score_mismatch": "Sentence review unavailable: re-encoded score did not match.",
                       "insufficient_sentences": "Sentence review unavailable: fewer than two sentences."}.get(status, "Sentence review unavailable.")
    return f"Full narrative processed: {analysis.get('tokens', 0)} tokens across {analysis.get('chunks', 0)} chunks. " + explanation


def _narrative_payload(text: object, terms: object = "", recorded_spans=None, narrative_model=True, analysis=None) -> dict[str, object]:
    """Create a portable, non-HTML narrative evidence payload."""
    narrative = "" if pd.isna(text) else str(text)
    term_list = sorted({x.strip() for x in str(terms or "").split(";") if x.strip()}, key=str.lower)
    spans: list[dict[str, object]] = []
    for term in sorted(term_list, key=len, reverse=True):
        for match in re.finditer(r"(?<!\w)" + re.escape(term) + r"(?!\w)", narrative, flags=re.I):
            spans.append({"start": match.start(), "end": match.end(), "text": match.group(0), "reason": "Direct phrase evidence from a deterministic rule"})
    spans.sort(key=lambda x: (int(x["start"]), -int(x["end"])))
    if recorded_spans is not None:
        spans = []
        digest = hashlib.sha256(narrative.encode("utf-8")).hexdigest()
        for span in recorded_spans:
            start, end = span.get("start"), span.get("end")
            if (isinstance(start, int) and isinstance(end, int) and 0 <= start < end <= len(narrative)
                    and span.get("narrative_sha256") == digest and narrative[start:end] == span.get("text")):
                spans.append(dict(span))
        spans.sort(key=lambda x: (x["start"], -x["end"]))
    non_overlapping: list[dict[str, object]] = []
    cursor = -1
    for span in spans:
        if int(span["start"]) >= cursor:
            non_overlapping.append(span)
            cursor = int(span["end"])
    methods = {span.get("method", "direct_rule_phrase") for span in non_overlapping}
    method = ("mixed_rule_and_sensitivity" if len(methods) > 1 else next(iter(methods))) if methods else ("narrative_level_statistical" if narrative_model else "no_segment_evidence")
    explanation = ("Yellow highlights mark exact rule matches and/or sentences whose removal reduced the fitted narrative model score. Hover for the evidence method. Model sensitivity is not proof of error or causation."
                   if non_overlapping else "No supported segment highlight is available. Sentence review is bounded to selected high-scoring narratives; no individual passage is established as causal."
                   if narrative_model else "This finding has no recorded narrative-segment trigger. Review its structured or rule evidence.")
    if recorded_spans is None and not non_overlapping:
        explanation = "The narrative was statistically unusual as a whole. No individual word or sentence is presented as causal."
    if recorded_spans and not non_overlapping:
        explanation = "Recorded highlights do not match this complete narrative. Compare the source report and recorded evidence; no unsupported passages are highlighted."
    return {
        "narrativeFull": narrative,
        "narrativePreview": narrative[:500],
        "evidenceSpans": non_overlapping,
        "evidenceMethod": method,
        "analysisCoverage": _analysis_summary(analysis, narrative),
        "analysis": analysis or {},
        "evidenceExplanation": ("Yellow highlighting identifies language used by a deterministic rule." if method == "direct_rule_phrase" else explanation),
    }


def _highlight_narrative(text: object, terms: object) -> str:
    """Compatibility renderer used by tests and non-JavaScript consumers."""
    payload = _narrative_payload(text, terms)
    narrative = str(payload["narrativeFull"])
    if not narrative.strip():
        return '<p class="empty">No narrative is available for this record.</p>'
    pieces: list[str] = []
    cursor = 0
    for span in payload["evidenceSpans"]:
        start, end = int(span["start"]), int(span["end"])
        pieces.append(html.escape(narrative[cursor:start]))
        pieces.append(f'<mark>{html.escape(narrative[start:end])}</mark>')
        cursor = end
    pieces.append(html.escape(narrative[cursor:]))
    return f'<div class="narrative-evidence">{"".join(pieces)}</div><p class="attribution-note">{html.escape(str(payload["evidenceExplanation"]))}</p>'


def _review_context_html(row) -> str:
    facts = row.get("ReviewFacts", ())
    facts = facts if isinstance(facts, (list, tuple)) else ()
    items = "".join(f'<li><strong>{html.escape(str(fact["id"]))}</strong> '
                    f'{html.escape(str(fact["text"]))}<br><small>Fields: '
                    f'{html.escape(", ".join(fact["fields"]))}</small></li>' for fact in facts)
    breadcrumbs = f'<ol>{items}</ol>' if items else '<p>No additional field-level review context is available.</p>'
    return (f'<div class="detail-wide"><h4>Recorded triggers and fields worth checking</h4>{breadcrumbs}</div>'
            f'<div class="detail-wide"><h4>Why this priority?</h4><p>{html.escape(str(row.get("PriorityRationale", "")))}</p></div>')


def _finding_details_cell(
    row,
    mfn: str,
    year: str,
    factor_lookup: dict[tuple[str, str, str], list[str]],
    factor_data_loaded: bool,
) -> str:
    return (
        '<td colspan="8"><div class="detail-grid">'
        f'<div><h4>Evidence agreement</h4><p>{html.escape(str(row.get("EvidenceAgreement", "")))}</p></div>'
        f'<div><h4>Recommended action</h4><p>{html.escape(str(row.get("RecommendedAction", "")))}</p></div>'
        f'<div><h4>Issue categories</h4><p>{html.escape(str(row.get("IssueCategories", "")))}</p></div>'
        f'<div><h4>Quality characteristics</h4><p>{html.escape(str(row.get("QualityCharacteristics", "")))}</p></div>'
        f'<div class="detail-wide"><h4>Explanation</h4><p>{html.escape(str(row.get("Explanation", "")))}</p></div>'
        f'{_review_context_html(row)}'
        f'<div class="detail-wide"><h4>Evidence sources</h4><p>{html.escape(str(row.get("RuleIDs", "")))}</p></div>'
        f'{_factor_detail_html(mfn, year, factor_lookup, factor_data_loaded)}'
        f'<div class="detail-wide"><h4>Narrative evidence</h4><div class="narrative-slot" data-mfn="{html.escape(mfn)}"><p class="loading-note">Open this record to load the complete narrative and highlighted evidence.</p></div></div>'
        '</div></td>'
    )


def _finding_index_record(row, factor_lookup, row_index: int) -> list:
    mfn = _canonical_mfn(row.get("MFN", ""))
    issue = str(row.get("PrimaryIssue", "") or "")
    priority = str(row.get("PriorityLevel", "") or "")
    confidence = float(row.get("ConfidenceScore", 0) or 0)
    strength = str(row.get("EvidenceStrength", "") or "")
    count = int(row.get("EvidenceCount", 0) or 0)
    analyst_priority = str(row.get("AnalystPriority", "") or "")
    narrative_status = str(row.get("NarrativeStatus", "unknown") or "unknown")
    year = _canonical_year(row.get("CrashYear", ""))
    factor_codes = [
        factor_lookup.get((factor_type, mfn, year), [])
        for factor_type in FACTOR_CATALOGS
    ]
    categories = str(row.get("IssueCategories", "") or "")
    conflict_categories = row.get("NarrativeTabularConflictCategories", [])
    if not isinstance(conflict_categories, list):
        conflict_categories = []
    conflict_types = row.get("NarrativeTabularConflictTypes", [])
    if not isinstance(conflict_types, list):
        conflict_types = []
    search_text = " ".join(
        (mfn, issue, priority, f"{confidence:.1f}", strength, str(count), analyst_priority)
    ).lower()
    return [
        mfn, issue, priority, confidence, strength, count, analyst_priority,
        narrative_status, *factor_codes, categories, search_text, row_index,
        conflict_categories,
        conflict_types,
    ]


def _write_paginated_findings_assets(
    df: pd.DataFrame,
    output_dir,
    factor_lookup,
    factor_data_loaded: bool,
    narrative_payload: dict[str, dict[str, object]],
    logger: logging.Logger,
) -> str:
    page_size = 100
    chunk_size = 500
    detail_prefix = "dashboard_data/dashboard_finding_details_"
    asset_dir = output_dir / "dashboard_data"
    asset_dir.mkdir(parents=True, exist_ok=True)
    records = []
    details = {}
    narratives = {}
    chunk_index = 0

    def write_chunk():
        nonlocal details, narratives, chunk_index
        if not details:
            return
        payload = {"details": details, "narratives": narratives}
        path = output_dir / f"{detail_prefix}{chunk_index:04d}.js"
        path.write_text(
            "window.CDQAIAllFindingDetails = window.CDQAIAllFindingDetails || {}; "
            f"window.CDQAIAllFindingDetails[{chunk_index}] = "
            + json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
            + ";\n",
            encoding="utf-8",
        )
        details = {}
        narratives = {}
        chunk_index += 1

    for row_index, (_, row) in enumerate(df.iterrows()):
        record = _finding_index_record(row, factor_lookup, row_index)
        records.append(record)
        mfn = record[0]
        year = _canonical_year(row.get("CrashYear", ""))
        detail_cell = _finding_details_cell(
            row, mfn, year, factor_lookup, factor_data_loaded
        )
        details[str(row_index)] = detail_cell
        if mfn in narrative_payload:
            narratives[mfn] = narrative_payload[mfn]
        if len(details) >= chunk_size:
            write_chunk()
    write_chunk()

    index_name = "dashboard_data/dashboard_findings_index.js"
    index_path = output_dir / index_name
    index_path.write_text(
        "window.CDQAIAllFindings = "
        + json.dumps(
            {
                "pageSize": page_size,
                "detailChunkSize": chunk_size,
                "detailPrefix": detail_prefix,
                "records": records,
            },
            ensure_ascii=False,
            separators=(",", ":"),
        )
        + ";\n",
        encoding="utf-8",
    )
    logger.info(
        "Wrote paginated dashboard index and %s on-demand detail chunks.",
        chunk_index,
    )
    return index_name


def _findings_table(
    df: pd.DataFrame,
    table_id: str = "findings-table",
    include_filters: bool = False,
    factor_lookup: dict[tuple[str, str, str], list[str]] | None = None,
    factor_data_loaded: bool = False,
    paginated: bool = False,
) -> str:
    if df.empty:
        return '<p class="empty">No records in this section.</p>'
    factor_lookup = factor_lookup or {}
    rows = []
    for index, row in (() if paginated else df.iterrows()):
        detail_id = f"{table_id}-finding-detail-{index}"
        mfn = _canonical_mfn(row.get("MFN", ""))
        year = _canonical_year(row.get("CrashYear", ""))
        factor_codes = {
            factor_type: factor_lookup.get((factor_type, mfn, year), [])
            for factor_type in FACTOR_CATALOGS
        }
        factor_attributes = " ".join(
            f'data-{factor_type}-factors="{html.escape(json.dumps(codes))}"'
            for factor_type, codes in factor_codes.items()
        )
        conflict_categories = row.get("NarrativeTabularConflictCategories", [])
        if not isinstance(conflict_categories, list):
            conflict_categories = []
        factor_attributes += (
            f' data-narrative-tabular-conflicts="{html.escape(json.dumps(conflict_categories))}"'
        )
        priority = html.escape(str(row.get("PriorityLevel", "")))
        confidence = float(row.get("ConfidenceScore", 0) or 0)
        count = int(row.get("EvidenceCount", 0) or 0)
        issue = html.escape(str(row.get("PrimaryIssue", "")))
        strength = html.escape(str(row.get("EvidenceStrength", "")))
        analyst_priority = html.escape(str(row.get("AnalystPriority", "")))
        narrative_status = html.escape(str(row.get("NarrativeStatus", "unknown")))
        categories = html.escape(str(row.get("IssueCategories", "")))
        raw_finding_index = row.get("FindingIndex")
        finding_index = (
            f' data-finding-index="{int(raw_finding_index)}"'
            if raw_finding_index is not None and not pd.isna(raw_finding_index)
            else ""
        )
        flag = (f'<label class="review-flag"><input type="checkbox" class="flag-review" '
                f'data-mfn="{html.escape(_canonical_mfn(mfn))}" aria-label="Add crash {html.escape(mfn)} to PDF"> Add to PDF</label>')
        summary = (f'<tr class="finding-summary" data-narrative-status="{narrative_status}" data-primary-issue="{issue}" data-categories="{categories}" data-confidence="{confidence:.1f}" data-evidence-strength="{strength}" data-analyst-priority="{analyst_priority}"{finding_index} {factor_attributes}><td><button class="expand-button" type="button" aria-expanded="false" aria-controls="{detail_id}" data-mfn="{html.escape(mfn)}"{finding_index}>+</button></td>'
                   f'<td>{html.escape(mfn)}</td><td>{issue}</td><td><span class="priority priority-{priority.lower()}">{priority}</span></td>'
                   f'<td data-sort-value="{confidence:.1f}">{confidence:.1f}</td><td>{strength}</td><td data-sort-value="{count}">{count}</td><td>{analyst_priority}</td></tr>')
        details = (
            f'<tr id="{detail_id}" class="finding-detail" hidden>'
            f'{_finding_details_cell(row, mfn, year, factor_lookup, factor_data_loaded)}</tr>'
        )
        summary = summary.replace('</button></td>', '</button>' + flag + '</td>', 1)
        rows.append(summary + details)
    issues = sorted({str(x) for x in df.get("PrimaryIssue", pd.Series(dtype="object")).dropna() if str(x)})
    strengths = sorted({str(x) for x in df.get("EvidenceStrength", pd.Series(dtype="object")).dropna() if str(x)})
    analyst_priorities = sorted({str(x) for x in df.get("AnalystPriority", pd.Series(dtype="object")).dropna() if str(x)})
    filters = ""
    if include_filters:
        issue_options = "".join(f'<option value="{html.escape(x)}">{html.escape(x)}</option>' for x in issues)
        strength_options = "".join(f'<option value="{html.escape(x)}">{html.escape(x)}</option>' for x in strengths)
        analyst_options = "".join(f'<option value="{html.escape(x)}">{html.escape(x)}</option>' for x in analyst_priorities)
        factor_filters = "".join(
            f'<div class="factor-filter-label factor-filter-{factor_type}">'
            f'<span class="factor-filter-title">'
            f'{html.escape(FACTOR_CATALOGS[factor_type]["label"])}</span>'
            f'{_factor_filter_html(factor_type, factor_lookup, factor_data_loaded)}</div>'
            for factor_type in FACTOR_CATALOGS
        )
        conflict_categories = (
            ("human", "Human Factors"),
            ("environmental", "Environmental Factors"),
            ("vehicle", "Vehicle Factors"),
            ("crash-context", "Crash Context"),
        )
        conflict_options = ""
        for category_type, category in conflict_categories:
            category_types = [
                conflict_type
                for domain, conflict_type in NARRATIVE_CONFLICT_FILTER_TYPES
                if domain == category
            ]
            checkboxes = "".join(
                f'<label class="narrative-conflict-option-label">'
                f'<input type="checkbox" class="narrative-conflict-option" value="{html.escape(conflict_type)}">'
                f'<span>{html.escape(conflict_type)}</span></label>'
                for conflict_type in category_types
            )
            conflict_options += (
                f'<div class="factor-filter-label factor-filter-{category_type} narrative-conflict-card">'
                f'<span class="factor-filter-title">{html.escape(category)}</span>'
                f'<div class="narrative-conflict-options">{checkboxes}</div></div>'
            )
        filters = f'''<style>
.finding-filters{{display:flex;flex-direction:column;align-items:stretch;gap:12px}}
.finding-filters .filter-search-row,.finding-filters .filter-footer{{display:flex;align-items:center;gap:12px;min-width:0}}
.finding-filters .filter-search-label{{width:100%;font-size:14px}}
.finding-filters .filter-options-grid{{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px}}
.finding-filters .filter-options-grid>label{{min-width:0}}
.finding-filters .factor-filter-row{{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px}}
.finding-filters .factor-filter-label{{display:flex;flex-direction:column;gap:4px;min-width:0;padding:8px;border:1px solid #d8dee5;border-radius:5px;background:white}}
.finding-filters .factor-filter-title{{display:block;padding:6px 8px;border-radius:5px;font-size:12px;font-weight:700;color:#34495e}}
.finding-filters .factor-filter{{min-width:0}}
.finding-filters .factor-filter>summary{{display:block;min-width:0;padding:8px;border:1px solid #aeb9c4;border-radius:5px;background:white;cursor:pointer;overflow-wrap:anywhere}}
.finding-filters .factor-filter-human .factor-filter-title,.finding-filters .factor-filter-human .factor-filter>summary{{background:#1d4ed8;border-color:#1d4ed8;color:white}}
.finding-filters .factor-filter-environmental .factor-filter-title,.finding-filters .factor-filter-environmental .factor-filter>summary{{background:#15803d;border-color:#15803d;color:white}}
.finding-filters .factor-filter-vehicle .factor-filter-title,.finding-filters .factor-filter-vehicle .factor-filter>summary{{background:#6b21a8;border-color:#6b21a8;color:white}}
.finding-filters .factor-filter-section h4{{margin:0;color:#17365d}}
.finding-filters .factor-filter-section>p{{margin:2px 0 8px;font-size:12px;color:#596673}}
.finding-filters .narrative-conflict-section{{padding:10px;border:1px solid #f0cdd4;border-radius:5px;background:#fff5f7}}
.finding-filters .narrative-conflict-section h4{{margin:0;color:#17365d}}
.finding-filters .narrative-conflict-section>p{{margin:2px 0 8px;font-size:12px;color:#596673}}
.finding-filters .narrative-conflict-row{{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px}}
.finding-filters .narrative-conflict-card{{min-height:96px}}
.finding-filters .narrative-conflict-options{{max-height:230px;overflow:auto}}
.finding-filters .factor-filter-crash-context .factor-filter-title{{background:#c2410c;border-color:#c2410c;color:white}}
.finding-filters .narrative-conflict-option-label{{display:flex;flex-direction:row;align-items:flex-start;gap:8px;padding:8px 4px;font-size:14px;font-weight:400;color:#17202a;cursor:pointer}}
.finding-filters .narrative-conflict-option-label input{{width:18px;min-width:18px;height:18px;padding:0;margin:2px 0 0;flex:0 0 18px}}
.finding-filters .narrative-conflict-option-label span{{flex:1;overflow-wrap:anywhere}}
.finding-filters .narrative-conflict-controls{{margin:0 0 8px}}
.finding-filters .loading-status,.pagination-controls .loading-status{{display:inline-flex;align-items:center;padding:5px 9px;border:1px solid #d97706;border-radius:5px;background:#fff3cd;color:#7c2d12;font-weight:700}}
.finding-filters .factor-filter-actions{{display:flex;align-items:center;gap:8px;flex-wrap:wrap;margin-bottom:6px}}
.finding-filters .factor-match-all-label{{display:inline-flex;flex-direction:row;align-items:center;gap:5px;font-size:12px;font-weight:600;color:#34495e}}
.finding-filters .factor-match-all{{width:16px!important;height:16px;margin:0;padding:0!important}}
.finding-filters .filter-footer{{justify-content:flex-start}}
.finding-filters .clear-filters{{flex:0 0 auto;padding:8px 12px;border:1px solid #b42318;border-radius:5px;background:#b42318;color:white;font:inherit;font-weight:600;cursor:pointer}}
.finding-filters .clear-filters:hover{{background:#912018;border-color:#912018}}
.finding-filters .clear-filters:focus-visible{{outline:3px solid #f3a6a0;outline-offset:2px}}
.finding-filters .filter-count{{min-width:0}}
@media(max-width:850px){{.finding-filters .filter-options-grid,.finding-filters .factor-filter-row,.finding-filters .narrative-conflict-row{{grid-template-columns:repeat(2,minmax(0,1fr))}}}}
@media(max-width:560px){{.finding-filters .filter-options-grid,.finding-filters .factor-filter-row,.finding-filters .narrative-conflict-row{{grid-template-columns:minmax(0,1fr)}}}}
</style>
<div class="finding-filters" data-table="{table_id}">
<div class="filter-search-row"><label class="filter-search-label">Search MFN or text<input type="search" class="filter-search" placeholder="Type to search"></label></div>
<div class="filter-options-grid">
<label>Primary issue<select class="filter-issue"><option value="">All</option>{issue_options}</select></label>
<label>Evidence strength<select class="filter-strength"><option value="">All</option>{strength_options}</select></label>
<label>Analyst priority<select class="filter-analyst"><option value="">All</option>{analyst_options}</select></label>
<label>Narrative review<select class="filter-narrative"><option value="">All</option><option value="highlighted">Has yellow highlights</option><option value="available">Text available, no highlights</option><option value="missing">Narrative unavailable</option></select></label>
<label>Minimum confidence<input type="number" class="filter-confidence-min" min="0" max="100" step="0.1" placeholder="0"></label>
<label>Maximum confidence<input type="number" class="filter-confidence-max" min="0" max="100" step="0.1" placeholder="100"></label>
</div>
<div class="factor-filter-section"><h4>Structured coded factors</h4><p>These filters use only factor codes present in the configured structured data; narrative text is not used.</p>
<div class="factor-filter-row">
{factor_filters}
</div>
</div>
<div class="narrative-conflict-section"><h4>Potential Conflicts between Narrative and Structured Data</h4><p>These filters surface records where deterministic narrative phrase checks disagree with a recognized structured value. They do not claim that either source is correct or that a factor caused the crash; they flag records for additional analyst review. See the <strong>Deterministic Narrative/Structured Data Reference</strong> above for phrase lists, value mappings, limitations, and filter behavior.</p>
<div class="factor-filter-actions narrative-conflict-controls">
<button type="button" class="narrative-conflict-select-all">Select all</button>
<button type="button" class="narrative-conflict-clear">Clear</button>
<label class="factor-match-all-label"><span>Any (OR)</span>
<input type="checkbox" class="narrative-conflict-match-all" aria-label="Require all selected conflict types">
<span>All (AND)</span></label></div>
<div class="narrative-conflict-row">{conflict_options}</div></div>
<div class="filter-footer"><button type="button" class="clear-filters">Clear filters</button><span class="filter-count loading-status" aria-live="polite">Loading findings…</span></div></div>'''
    pagination = ""
    if paginated:
        pagination = f'''<div class="pagination-controls" data-table="{table_id}">
<label>Rows per page<select class="page-size"><option>50</option><option selected>100</option><option>250</option></select></label>
<button type="button" class="page-previous" disabled>Previous</button>
<span class="page-status loading-status" aria-live="polite">Loading findings…</span>
<button type="button" class="page-next" disabled>Next</button></div>'''
    paginated_attr = ' data-paginated="true"' if paginated else ""
    return filters + pagination + f'<div class="table-container"><table id="{table_id}" class="data findings-table sortable"{paginated_attr}><thead><tr><th></th><th>MFN</th><th>Primary Issue</th><th>Priority</th><th>Confidence</th><th>Evidence Strength</th><th>Signals</th><th>Analyst Priority</th></tr></thead><tbody>' + ''.join(rows) + '</tbody></table></div>'

def _pct(value: float) -> str:
    return f"{float(value):g}"


def build_deterministic_phrase_reference_html(config: CDQAIConfig) -> str:
    """Return the phrase and structured-value logic used by conflict filters."""
    rules = config.raw.get("rules", {})
    distraction_cfg = rules.get("narrative_distraction_factor", {})
    direct_conflict_enabled = bool(
        rules.get("narrative_tabular_factor_conflicts", {}).get("enabled", True)
    ) and config.raw.get("factor_review", {}).get("enabled") is True
    distraction_enabled = bool(distraction_cfg.get("enabled", True)) and (
        config.raw.get("factor_review", {}).get("enabled") is True
    )
    distraction_codes = ", ".join(
        str(code)
        for code in distraction_cfg.get("matching_human_factor_codes", ["02", "04"])
    )
    status = "Enabled in this run" if distraction_enabled else "Not active in this run"
    domains = ("Human Factors", "Environmental Factors", "Vehicle Factors", "Crash Context")

    def render_factor(spec: DirectNarrativeFactor) -> str:
        field = spec["field"]
        aliases = tuple(spec.get("aliases", ()))
        candidates = (field, *aliases)
        candidate_text = " → ".join(f"<code>{html.escape(name)}</code>" for name in candidates)

        def render_terms(terms: tuple[str, ...]) -> str:
            return ", ".join(f"<code>{html.escape(term)}</code>" for term in terms)

        positive = spec["positive"]
        negative = spec["negative"]
        return (
            '<article class="reference-factor">'
            f'<h4>{html.escape(field)}</h4>'
            f'<p>{html.escape(spec["description"])}</p>'
            f'<p><strong>Structured field lookup:</strong> {candidate_text}. '
            'The first candidate column present in the merged crash data is used.</p>'
            '<ul>'
            f'<li><strong>Narrative phrases treated as present:</strong> {render_terms(positive.terms)}.</li>'
            f'<li><strong>Narrative phrases treated as absent:</strong> {render_terms(negative.terms)}.</li>'
            '</ul></article>'
        )

    domain_sections = []
    for domain in domains:
        factors = [
            render_factor(spec)
            for spec in DIRECT_NARRATIVE_FACTORS
            if spec["category"] == domain
        ]
        if domain == "Human Factors":
            factors.append(f'''
<article class="reference-factor">
<h4>Distraction / Phone Use</h4>
<p><strong>{status}.</strong> Unlike the direct field comparisons, this check looks for an explicit, non-negated narrative mention and then checks whether any configured matching Human Factor code is present for the same crash and year. The configured codes for this run are <code>{html.escape(distraction_codes)}</code>; a mention without one of those codes becomes a review finding.</p>
<ul>
<li><strong>Texting phrases:</strong> <code>texting</code>, <code>texted</code>, <code>text message</code>, or <code>text messages</code>.</li>
<li><strong>Device actions:</strong> <code>using</code>, <code>talking on</code>, <code>looking at</code>, <code>looking down at</code>, <code>checking</code>, <code>reading</code>, or <code>typing on</code>, followed by an optional article (<code>a</code>, <code>the</code>, <code>his</code>, <code>her</code>, or <code>their</code>) and a device term: <code>cell phone</code>, <code>cellular phone</code>, <code>mobile phone</code>, <code>smartphone</code>, <code>phone</code>, or <code>device</code>. Spaces and hyphens are accepted between the cell/mobile phone words.</li>
<li><strong>Phone activity:</strong> a device term followed by <code>use</code>, <code>usage</code>, <code>conversation</code>, or <code>call</code>.</li>
<li><strong>Distraction terms:</strong> <code>distract</code>, <code>distracted</code>, <code>distracting</code>, or <code>distraction</code>.</li>
</ul>
<p><strong>Local negation guard:</strong> before a phrase, the rule checks the preceding 80 characters for <code>no</code>, <code>not</code>, <code>never</code>, <code>denied</code>, <code>denies</code>, <code>without</code>, <code>didn't</code>, <code>doesn't</code>, <code>wasn't</code>, or <code>weren't</code> within four words of the phrase. After a phrase, it checks the next 80 characters for <code>was not</code>, <code>were not</code>, <code>did not</code>, <code>does not</code>, <code>not</code>, <code>never</code>, <code>denied</code>, or <code>ruled out</code> immediately following it. This is a local pattern guard, not full sentence-level negation analysis.</p>
</article>''')
        domain_sections.append(
            f'<section class="reference-domain"><h3>{html.escape(domain)}</h3>'
            + "".join(factors)
            + "</section>"
        )

    return f'''
<h3>Narrative/Structured Data comparison logic</h3>
<p><strong>{"Enabled in this run" if direct_conflict_enabled else "Not active in this run"}.</strong> Each direct factor uses the exact narrative phrases listed below. Matching is case-insensitive and uses whole-word boundaries; terms are literal, not stemming, synonym expansion, or semantic model output. For each factor, the first negative phrase found takes priority over positive phrases anywhere else in the narrative; otherwise the first positive phrase is used. If a narrative contains both kinds of wording, this rule does not resolve the context and the listed negative phrase wins.</p>
<p>The structured column is selected from the ordered field names shown under each factor: the canonical field name is tried first, then its source-column aliases. The rule reads that column from the merged crash record; it does not apply a codebook or translate arbitrary category codes.</p>
<ul>
<li><strong>Structured present values:</strong> trimmed, case-insensitive exact values <code>y</code>, <code>yes</code>, <code>true</code>, <code>1</code>, <code>related</code>, <code>detected</code>, or <code>present</code>.</li>
<li><strong>Structured absent values:</strong> trimmed, case-insensitive exact values <code>n</code>, <code>no</code>, <code>false</code>, <code>0</code>, <code>not related</code>, <code>none</code>, <code>none detected</code>, <code>unrelated</code>, or <code>absent</code>.</li>
<li><strong>Speeding exception:</strong> any numeric value greater than zero is treated as present; the explicit absent values above, including <code>0</code>, are treated as absent.</li>
<li><strong>Conflict condition:</strong> a finding is created only when the narrative state and structured state are both recognized and opposite. A missing column, blank value, unknown code, or unrecognized structured value is unresolved and does not create this finding.</li>
</ul>
<p><strong>How the filter works:</strong> select specific factor types below. <em>Any (OR)</em> is the default and keeps findings containing at least one selected type. <em>All (AND)</em> keeps findings containing every selected type. Active selections in this filter are combined with other dashboard filters using AND. The filter uses the conflict types already attached to findings; it does not re-interpret narrative text in the browser.</p>
{"".join(domain_sections)}
<p class="attribution-note">These deterministic matches are transparent review leads, not proof that the narrative or structured value is correct or that a factor caused the crash. Review the full report and applicable source documentation.</p>
'''


def build_how_cdqai_works_html(config: CDQAIConfig) -> str:
    """Return the dashboard's technical explanation using active configuration values."""
    rules = config.raw.get("rules", {})
    sparse_length = int(rules.get("sparse_narrative", {}).get("minimum_length", 40))
    required = rules.get("required_fields", {}).get("crash", [])
    required_text = ", ".join(str(x) for x in required) if required else "none configured"
    injury_cfg = rules.get("injury_conflict", {})
    injury_fields = injury_cfg.get("injury_field_candidates", [])
    injury_fields_text = ", ".join(str(x) for x in injury_fields)
    no_injury_values = injury_cfg.get("no_injury_values", [])
    no_injury_text = ", ".join(str(x) for x in no_injury_values)
    severity_field = str(config.raw.get("review_priority", {}).get("severity_field", "KABCO"))
    severity_rule_enabled = rules.get("crash_severity_code_validity", {}).get("enabled", True)
    severity_rule_description = (
        "The enabled rule checks"
        if severity_rule_enabled else "When enabled, the rule checks"
    )
    person_review_enabled = config.raw.get("person_severity", {}).get("enabled") is True
    factor_review_enabled = config.raw.get("factor_review", {}).get("enabled") is True
    person_review_description = (
        "The enabled optional person-severity review checks"
        if person_review_enabled else "When enabled, optional person-severity review checks"
    )
    factor_review_description = (
        "The enabled optional factor review checks"
        if factor_review_enabled else "When enabled, optional factor review checks"
    )
    distraction_cfg = rules.get("narrative_distraction_factor", {})
    distraction_enabled = bool(distraction_cfg.get("enabled", True)) and factor_review_enabled
    distraction_codes = ", ".join(str(code) for code in distraction_cfg.get("matching_human_factor_codes", ["02", "04"]))
    person_cfg = config.raw.get("person_severity", {})
    injured_count_field = str(person_cfg.get("crash_injured_count_field", "NumberInjured"))
    killed_count_field = str(person_cfg.get("crash_killed_count_field", "NumberKilled"))
    temporal_cfg = rules.get("temporal_consistency", {})
    temporal_enabled = bool(temporal_cfg.get("enabled", True))
    temporal_date_field = str(temporal_cfg.get("date_field", "CollisionDate"))
    temporal_year_field = str(temporal_cfg.get("year_field", "YR"))
    weekday_configured = bool(temporal_cfg.get("day_of_week_codes", {}))
    code_domains_cfg = rules.get("additional_code_domains", {})
    code_domain_fields = list(code_domains_cfg.get("fields", {}))
    duplicate_cfg = rules.get("duplicate_crash_records", {})
    duplicate_enabled = bool(duplicate_cfg.get("enabled", True))

    models = config.raw.get("models", {})
    structured = models.get("structured", {})
    narrative = models.get("narrative", {})
    ensemble = models.get("ensemble", {})
    model_evidence = config.raw.get("model_evidence", {})

    s_contamination = float(structured.get("contamination", 0.02)) * 100
    n_contamination = float(narrative.get("contamination", 0.02)) * 100
    embedding_model = str(narrative.get("embedding_model", "sentence-transformers/all-MiniLM-L6-v2"))
    s_weight = float(ensemble.get("structured_weight", 0.5))
    n_weight = float(ensemble.get("narrative_weight", 0.5))
    s_threshold = float(model_evidence.get("structured_percentile", 99.0))
    n_threshold = float(model_evidence.get("narrative_percentile", 99.0))
    e_threshold = float(model_evidence.get("ensemble_percentile", 99.5))
    high_threshold = float(model_evidence.get("high_percentile", 99.75))
    critical_threshold = float(model_evidence.get("critical_percentile", 99.9))
    multi_min = int(model_evidence.get("multi_model_minimum", 2))
    priority_rows = ""
    for group in GROUPS:
        bonus, weight = priority_settings(config, group)
        priority_rows += f'<tr><td>{html.escape(group.replace("_", " "))}</td><td>{weight:g}</td><td>+{bonus:g}</td></tr>'
    return f'''
<div id="how-cdqai-works">
<p>CDQAI combines transparent data-quality rules with machine-learning anomaly detection. It does not declare that a crash record is wrong. It identifies observable evidence that may justify human review and organizes that evidence into a prioritized analyst queue.</p>

<h3>1. Load and validate the data</h3>
<p>CDQAI loads the configured crash-record and narrative tables from SQL Server, normalizes their crash identifiers into a common Master File Number (MFN), normalizes narrative text, validates required source fields, and merges the sources by MFN. The resulting analytical dataset is used by both the deterministic rules and the machine-learning models.</p>

<h3>2. Apply deterministic quality rules</h3>
<p>Deterministic rules are explicit checks. They do not depend on statistical similarity or learned patterns. Version {html.escape(config.version)} evaluates:</p>
<ul>
<li><strong>Missing narrative:</strong> the narrative is null, blank, or whitespace only.</li>
<li><strong>Sparse narrative:</strong> a nonblank narrative is shorter than the configured minimum of <strong>{sparse_length} characters</strong>. This is a review signal, not a conclusion that the narrative is incorrect.</li>
<li><strong>Missing required field:</strong> a configured required value is null or blank. Current crash-record required fields: <strong>{html.escape(required_text)}</strong>.</li>
<li><strong>Narrative injury conflict:</strong> positive injury-, EMS-, hospital-, fatality-, or death-related narrative language is compared with available coded injury fields. Candidate fields are <strong>{html.escape(injury_fields_text)}</strong>. Configured no-injury values include <strong>{html.escape(no_injury_text)}</strong>. Common local negations are excluded. This phrase check does not resolve which person a statement refers to or which source is correct.</li>
<li><strong>Unmapped crash severity:</strong> {severity_rule_description} nonblank values in configured field <code>{html.escape(severity_field)}</code> against the configured crash-severity code mapping, when the field is present. Unmapped values remain review signals; CDQAI does not infer a replacement.</li>
<li><strong>Person-record integrity and codes:</strong> {person_review_description} matched person rows for missing or duplicate unit/person keys and blank or currently unmapped injury-severity codes. Code <code>09</code> remains unresolved rather than invalid.</li>
<li><strong>Possible uncoded distraction:</strong> {"The enabled rule" if distraction_enabled else "When factor review and this rule are enabled, the rule"} checks explicit, locally non-negated phone-use or distraction phrases against Human Factor codes <code>{html.escape(distraction_codes)}</code>. It preserves the exact passage for review and does not establish driver identity or causation.</li>
<li><strong>Direct Narrative/Structured Data conflicts:</strong> {"The enabled rule" if factor_review_enabled else "When factor review and this rule are enabled, the rule"} compares explicit narrative phrases for aggressive driving, DUI impairment, lane departure, hit-and-run, speeding, vehicle maneuver and direction, crash manner, traffic control, construction, CMV status, collision object, and junction relationship with explicit opposing structured values. Unknown or blank values remain unresolved.</li>
<li><strong>Crash/person injury counts:</strong> {person_review_description} compares crash fields <code>{html.escape(injured_count_field)}</code> and <code>{html.escape(killed_count_field)}</code> with matched person severity counts only when person keys and severity values are complete.</li>
<li><strong>Date/year consistency:</strong> {"The enabled rule" if temporal_enabled else "When enabled, the rule"} validates <code>{html.escape(temporal_date_field)}</code> using format <code>{html.escape(str(temporal_cfg.get("date_format", "%Y%m%d")))}</code> and compares its year with <code>{html.escape(temporal_year_field)}</code>. {"Weekday consistency is checked using the configured code map." if weekday_configured else "Weekday checks require an explicitly configured source-code map and are not active in this run."}</li>
<li><strong>Repeated crash identifiers:</strong> {"The enabled rule" if duplicate_enabled else "When enabled, the rule"} checks repeated MFN/year groups in raw crash records. With merged-cache data, it flags only distinct configured crash attributes; exact duplicate source rows cannot be distinguished from join fan-out.</li>
<li><strong>Additional code domains:</strong> {"The enabled rule checks configured domains for " + html.escape(", ".join(code_domain_fields) if code_domain_fields else "no additional fields") + ". It does not infer allowed values." if code_domains_cfg.get("enabled", True) else "The rule is disabled. It validates only explicitly configured source-code domains and never infers allowed values."}</li>
<li><strong>Contributing-factor codes:</strong> {factor_review_description} validate loaded factor values against the current project catalogs when the corresponding deterministic rules are enabled; nonblank unmapped factor codes are reported. Code <code>99</code> (“None Detected”) appearing with another code for the same factor group/year is flagged as a possible inconsistency.</li>
</ul>
<p>Each rule-generated evidence item records the MFN, evidence category, severity, confidence, source rule, relevant fields, and supporting values. Unmapped codes may reflect a changed codebook or local mapping; they are not automatically deemed incorrect. Deterministic rules share one source family for priority and corroboration, so multiple rule IDs alone do not create an independent-signal bonus.</p>

<h3>3. Score structured crash variables</h3>
<p>The structured model uses an <strong>Isolation Forest</strong> to evaluate unusual combinations of approved numeric crash variables. Identifiers, geography, county, raw HHMM time, and context fields are excluded. Infinite values become missing and numeric missing values use median imputation. There is no schema-order feature limit or robust-scaling step. Observed field-tail comparisons are review context, not causal feature attribution.</p>
<p>Isolation Forest repeatedly partitions the data. Records isolated in fewer partitions are considered more unusual. CDQAI negates the model decision function so larger values represent greater unusualness, then percentile-ranks the scores as <code>StructuredScore_pct</code>. A 99th-percentile record is more unusual than approximately 99% of records in that run.</p>
<p>The configured structured-model contamination is <strong>{_pct(s_contamination)}%</strong>. Contamination sets the model decision threshold; it is not the final analyst-evidence threshold.</p>

<h3>4. Score crash narratives</h3>
<p>Available narratives are represented with semantic embeddings using <code>{html.escape(embedding_model)}</code>. Every nonblank narrative is split into overlapping chunks within the model token budget. All chunks are encoded; a token-weighted mean and elementwise maximum form the full-text feature vector. Coverage is reported separately from bounded sentence-removal review. Blank narratives are excluded from narrative Isolation Forest fitting, scoring, and percentile ranking. Fewer than two available narratives produces no narrative score.</p>
<p>A narrative may score highly because it describes a rare event, combines unusual concepts, uses atypical language or structure, or is otherwise distant from common narrative patterns. The model does not rely on a fixed suspicious-word list. Scores are percentile-ranked as <code>NarrativeScore_pct</code>. The configured narrative-model contamination is <strong>{_pct(n_contamination)}%</strong>.</p>

<h3>5. Convert model scores into evidence</h3>
<p>The structured and narrative percentiles are combined as:</p>
<p class="formula"><code>ModelEnsembleScore = weighted sum of available scores / sum of available weights</code></p>
<p>Configured weights: structured {_pct(s_weight)}, narrative {_pct(n_weight)}. A missing narrative receives no semantic anomaly score; available weights are renormalized. Ensemble evidence requires both positively weighted model scores. A single model is not counted again as ensemble corroboration.</p>
<p>The ensemble results are ranked again to produce <code>ModelConfidence</code>. Model scores become formal evidence only at or above these configured thresholds:</p>
<table class="data"><thead><tr><th>Evidence or severity</th><th>Threshold</th><th>Interpretation</th></tr></thead><tbody>
<tr><td>Structured Anomaly</td><td>{_pct(s_threshold)}th percentile</td><td>Approximately the most unusual {100-s_threshold:g}% of structured records</td></tr>
<tr><td>Narrative Anomaly</td><td>{_pct(n_threshold)}th percentile</td><td>Approximately the most unusual {100-n_threshold:g}% of narratives</td></tr>
<tr><td>Ensemble Anomaly</td><td>{_pct(e_threshold)}th percentile</td><td>Approximately the most unusual {100-e_threshold:g}% after combining the models</td></tr>
<tr><td>High severity</td><td>{_pct(high_threshold)}th percentile</td><td>Approximately the most unusual {100-high_threshold:g}%</td></tr>
<tr><td>Critical severity</td><td>{_pct(critical_threshold)}th percentile</td><td>Approximately the most unusual {100-critical_threshold:g}%</td></tr>
</tbody></table>
<p>A <strong>Multi-Model Anomaly</strong> requires at least <strong>{multi_min}</strong> qualifying base model types (structured and narrative). Ensemble and multi-model summaries are derived from these base signals; they do not add independent corroboration.</p>

<h3>6. Synthesize findings by MFN</h3>
<p>CDQAI groups all rule and model evidence by MFN. Version {html.escape(config.version)} uses a <strong>deterministic Finding Engine</strong> to synthesize evidence into findings. Records containing only missing- or sparse-narrative evidence remain completeness findings and are excluded from the actionable queue unless another signal exists.</p>
<p>The engine keeps substantive evidence separate from narrative completeness. Derived model summaries do not add source-diversity bonuses when base evidence is present. Crash severity is read from the explicitly configured field <code>{html.escape(severity_field)}</code>; unrecognized or missing codes remain unknown.</p>
<p class="formula"><code>Priority = substantive evidence score + bounded narrative-completeness adjustment</code></p>
<p>The substantive score uses twice the maximum severity and twice the maximum confidence, with the narrative-model components scaled by the multiplier below. Source diversity adds 0.75 per additional substantive source family (up to three) plus 2 when there are multiple independent families. Deterministic rule IDs remain visible but share one source family, so multiple rules alone do not increase source diversity. Completeness adds no confidence or agreement bonus. Completeness-only findings have a zero substantive score and stay outside the actionable queue. Scores map to Critical (13+), High (10–&lt;13), Medium (7–&lt;10), or Low (&lt;7).</p>
<table class="data"><thead><tr><th>Crash severity group</th><th>Narrative priority multiplier</th><th>Missing/sparse narrative adjustment</th></tr></thead><tbody>{priority_rows}</tbody></table>
<p>These are configurable review-policy weights, not calibrated error probabilities. Raw anomaly percentiles are retained. Unknown crash severity is not treated as a minor crash.</p>
<p>Analyst explanations are assembled transparently from the messages attached to the evidence items. Duplicate messages are removed and the remainder are combined; findings remain grounded in recorded evidence.</p>

<h3>7. Produce analyst and management reports</h3>
<p>Recorded triggers, fields worth checking, and priority rationales accompany the deterministic explanations.</p>
<p>CDQAI exports record-level evidence, synthesized findings, actionable and top-priority queues, annual findings summaries, model scores, run-level statistics, and this HTML dashboard. Annual summaries use the crash year associated with each MFN when a supported year field is available.</p>
<p><strong>Interpretation:</strong> the reports describe evidence observed during this run. Model percentiles measure relative unusualness within the analyzed dataset, not probability of error.</p></div>'''


def write_dashboard(dataset: CrashDataset, evidence: EvidenceCollection, findings: list[Finding], config: CDQAIConfig, logger: logging.Logger) -> None:
    outputs = config.raw.get("outputs", {})
    path = config.outputs_dir / outputs.get("dashboard_file", "dashboard.html")
    cats = pd.Series([x.category for x in evidence.items], dtype="object")
    actionable = [x for x in findings if x.actionable]
    metrics = {
        "Records Processed": dataset.metadata.merged_records,
        "Evidence Generated": len(evidence.items),
        "Actionable Findings": len(actionable),
        "High Priority": sum(x.priority_level == "High" for x in actionable),
        "Critical Priority": sum(x.priority_level == "Critical" for x in actionable),
        "Structured Anomalies": int((cats == "Structured Anomaly").sum()),
        "Narrative Anomalies": int((cats == "Narrative Anomaly").sum()),
        "Ensemble Anomalies": int((cats == "Ensemble Anomaly").sum()),
        "Multi-Model Anomalies": int((cats == "Multi-Model Anomaly").sum()),
        "Missing Narratives": int((cats == "Missing Narrative").sum()),
        "Sparse Narratives": int((cats == "Sparse Narrative").sum()),
        "Findings with unknown crash severity": sum(f.crash_severity == "unknown" for f in findings),
    }
    pd.DataFrame([{"Metric": k, "Value": v, "Interpretation": "Observed evidence; not a conclusion of error"} for k, v in metrics.items()]).to_csv(
        config.evidence_path(outputs.get("dashboard_summary_file", "dashboard_summary.csv")), index=False
    )
    cards = "".join(f'<div class="card"><strong>{v:,}</strong><span>{html.escape(k)}</span></div>' for k, v in metrics.items())
    top = pd.DataFrame([x.to_dict() for x in actionable[:50]])
    all_findings = pd.DataFrame([x.to_dict() for x in findings])
    year_frame = _year_map(dataset, config)
    mfn_field_for_year = config.raw["fields"]["normalized_mfn_field"]
    year_lookup = {
        _canonical_mfn(mfn): _canonical_year(year)
        for mfn, year in zip(year_frame[mfn_field_for_year], year_frame["CrashYear"])
    }
    for frame in (top, all_findings):
        if not frame.empty:
            frame["CrashYear"] = frame["MFN"].map(
                lambda value: year_lookup.get(_canonical_mfn(value), "")
            )
    factor_data_loaded = dataset.factor_records is not None
    factor_lookup = _factor_lookup(dataset.factor_records)
    mfn_field = config.raw["fields"]["normalized_mfn_field"]
    narrative_field = config.raw["fields"]["narrative_text_field"]
    narrative_lookup = _build_narrative_lookup(dataset, mfn_field, narrative_field)
    spans_by_mfn = {}
    analysis_by_mfn = {}
    model_mfns = set()
    for item in evidence.items:
        key = _canonical_mfn(item.mfn)
        spans_by_mfn.setdefault(key, []).extend(item.supporting_values.get("narrative_spans", []))
        if item.source == "MODEL_NARRATIVE":
            model_mfns.add(key)
            analysis_by_mfn.setdefault(key, []).append(item.supporting_values.get("narrative_analysis", {}))
    analysis_frame = getattr(dataset, "narrative_analysis", None)
    if analysis_frame is not None:
        for mfn, value in zip(analysis_frame[mfn_field], analysis_frame["NarrativeAnalysis"]):
            analysis_by_mfn.setdefault(_canonical_mfn(mfn), []).append(json.loads(value))
    def matching_analysis(mfn):
        digest = hashlib.sha256(narrative_lookup.get(mfn, "").encode("utf-8")).hexdigest()
        return next((a for a in analysis_by_mfn.get(mfn, []) if a.get("narrative_sha256") == digest), None)
    finding_mfns = {_canonical_mfn(x.mfn) for x in findings if _canonical_mfn(x.mfn)}
    narrative_payload = {
        mfn: _narrative_payload(narrative_lookup.get(mfn, ""),
            recorded_spans=spans_by_mfn.get(mfn, []), narrative_model=mfn in model_mfns, analysis=matching_analysis(mfn))
        for mfn in sorted(finding_mfns)
    }
    missing_flagged = [mfn for mfn, value in narrative_payload.items() if not str(value["narrativeFull"]).strip()]
    statuses = {mfn: ("missing" if not str(value["narrativeFull"]).strip() else
                     "highlighted" if value["evidenceSpans"] else "available")
                for mfn, value in narrative_payload.items()}
    for frame in (top, all_findings):
        if not frame.empty:
            frame["NarrativeStatus"] = frame["MFN"].map(lambda x: statuses.get(_canonical_mfn(x), "unknown"))
    finding_indices = {
        _canonical_mfn(row.get("MFN", "")): index
        for index, (_, row) in enumerate(all_findings.iterrows())
    }
    if not top.empty:
        top["FindingIndex"] = top["MFN"].map(
            lambda value: finding_indices.get(_canonical_mfn(value))
        )
    for status, label in (("highlighted", "Finding MFNs with yellow narrative highlights"),
                          ("available", "Finding MFNs with text but no highlights"),
                          ("missing", "Finding MFNs with no narrative text")):
        count = sum(value == status for value in statuses.values())
        cards += f'<div class="card"><strong>{count:,}</strong><span>{label}</span></div>'
    if missing_flagged:
        logger.warning("%s finding records have no narrative text available in the joined dataset; check source-year coverage and identifier matching locally.", len(missing_flagged))
    finding_index_name = _write_paginated_findings_assets(
        all_findings,
        config.outputs_dir,
        factor_lookup,
        factor_data_loaded,
        narrative_payload,
        logger,
    )

    evidence_rows = []
    for mfn, value in narrative_payload.items():
        evidence_rows.append({
            "MFN": mfn,
            "NarrativeFull": value["narrativeFull"],
            "NarrativePreview": value["narrativePreview"],
            "NarrativeEvidenceSpans": json.dumps(value["evidenceSpans"], ensure_ascii=False),
            "NarrativeEvidenceMethod": value["evidenceMethod"],
            "NarrativeEvidenceExplanation": value["evidenceExplanation"],
            "NarrativeAnalysisCoverage": value["analysisCoverage"],
            "NarrativeAnalysis": json.dumps(value["analysis"]),
        })
    evidence_frame = pd.DataFrame(evidence_rows)
    evidence_path = config.evidence_path(outputs.get("finding_evidence_file", "finding_evidence.parquet"))
    try:
        evidence_frame.to_parquet(evidence_path, index=False)
    except (ImportError, ModuleNotFoundError, ValueError) as exc:
        fallback = evidence_path.with_suffix(".csv")
        logger.warning("Could not write Parquet finding evidence (%s); writing %s instead.", exc, fallback)
        evidence_frame.to_csv(fallback, index=False)
    generated = datetime.now().strftime("%B %d, %Y %I:%M %p")
    explanation = build_how_cdqai_works_html(config)
    build = collect_build_info(config.project_root)
    packages = "".join(f"<li><code>{html.escape(name)}</code> {html.escape(version)}</li>" for name, version in build["packages"].items())
    random_seed = config.raw.get("models", {}).get("random_state", config.raw.get("random_seed", "not configured"))
    ai_models = (
        "<ul><li><strong>Structured anomaly detection:</strong> Isolation Forest</li>"
        "<li><strong>Narrative embeddings:</strong> sentence-transformers/all-MiniLM-L6-v2</li>"
        "<li><strong>Embedding ecosystem:</strong> Sentence Transformers and Hugging Face</li>"
        "<li><strong>Narrative anomaly detection:</strong> Isolation Forest over semantic embeddings</li>"
        "<li><strong>Finding engine:</strong> Deterministic</li></ul>"
    )
    provenance = f'''<div id="about-cdqai"><div class="detail-grid">
<div><h3>Project</h3><p><strong>{html.escape(config.project_name)} ({html.escape(config.short_name)})</strong><br>Version {html.escape(config.version)}<br>{html.escape(RELEASE_NAME)}</p></div>
<div><h3>Development</h3><p><strong>Lead Developer:</strong> {html.escape(LEAD_DEVELOPER)}, {html.escape(LEAD_TITLE)}<br><strong>Contributing Developer:</strong> {html.escape(CONTRIBUTING_DEVELOPER)}, {html.escape(CONTRIBUTOR_TITLE)}<br>{html.escape(ORGANIZATION)}<br>{html.escape(INSTITUTION)}</p></div>
<div><h3>Runtime</h3><p><strong>Python:</strong> {html.escape(str(build["python"]))}<br><strong>Operating system:</strong> {html.escape(str(build["operating_system"]))}<br><strong>Architecture:</strong> {html.escape(str(build["architecture"]))}<br><strong>GPU:</strong> {html.escape(str(build["gpu"]))}</p></div>
<div><h3>Source Control</h3><p><strong>Repository:</strong> <a href="{html.escape(REPOSITORY_URL)}">{html.escape(REPOSITORY_URL)}</a><br><strong>Git branch:</strong> {html.escape(str(build["git_branch"]))}<br><strong>Git commit:</strong> {html.escape(str(build["git_commit"]))}<br><strong>Git tag:</strong> {html.escape(str(build["git_tag"]))}<br><strong>Working tree modified:</strong> {html.escape(str(build["git_dirty"]))}</p></div>
<div><h3>Core Libraries and AI Stack</h3><ul>{packages}</ul></div>
<div><h3>AI Models Used</h3>{ai_models}</div>
<div class="detail-wide"><h3>System Provenance</h3><p><strong>Run timestamp (UTC):</strong> {html.escape(str(build["generated_utc"]))}<br><strong>Random seed:</strong> {html.escape(str(random_seed))}<br><strong>CDQAI release:</strong> {html.escape(config.version)} — {html.escape(RELEASE_NAME)}</p></div>
<div class="detail-wide"><h3>AI-Assisted Development</h3><p>{html.escape(AI_ATTRIBUTION)}</p></div><div class="detail-wide"><h3>Funding</h3><p>{html.escape(FUNDING_ACKNOWLEDGMENT)}</p></div><div><h3>Licensing</h3><p>Software: {html.escape(SOFTWARE_LICENSE)}<br>Documentation: {html.escape(DOCUMENTATION_LICENSE)}</p></div><div class="detail-wide"><h3>Disclaimer</h3><p>{html.escape(DISCLAIMER)}</p></div></div></div>'''

    document = f'''<!doctype html><html><head><meta charset="utf-8"><title>CDQAI {config.version}</title>
<style>{DASHBOARD_LOADING_STYLES}</style>
<style>*{{box-sizing:border-box}}html,body{{max-width:100%;overflow-x:hidden}}body{{font-family:Segoe UI,Arial,sans-serif;margin:0;background:#f4f6f8;color:#17202a;line-height:1.5}}header{{background:#17365d;color:white;padding:clamp(24px,4vw,48px) 4vw}}main{{width:94%;max-width:1800px;margin:auto;padding:clamp(16px,2.5vw,36px) 0}}.cards{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(220px,100%),1fr));gap:14px}}.card,section,.accordion{{min-width:0;background:white;border-radius:10px;padding:clamp(16px,2vw,24px);box-shadow:0 1px 5px #ccd2d8}}.card strong{{display:block;font-size:30px}}.card span{{color:#4d5966}}section{{margin-top:22px}}section h3{{margin-top:28px;color:#17365d}}.table-container{{width:100%;max-width:100%;overflow-x:auto;border:1px solid #d8dee5;border-radius:8px}}table.data{{border-collapse:collapse;width:100%;font-size:13px}}.data th,.data td{{border-bottom:1px solid #ddd;padding:9px;text-align:left;vertical-align:top;overflow-wrap:anywhere}}.data th{{background:#e9eef4;position:sticky;top:0;z-index:2;white-space:nowrap;cursor:pointer}}.findings-table{{min-width:980px}}.accordion{{min-width:0;background:white;border-radius:10px;box-shadow:0 1px 5px #ccd2d8}}.accordion>summary{{list-style:none;cursor:pointer;padding:clamp(16px,2vw,24px);font-size:1.5rem;font-weight:700;color:#17365d;display:flex;align-items:center;justify-content:space-between}}.accordion>summary::-webkit-details-marker{{display:none}}.accordion>summary::after{{content:"+";font-size:1.6rem}}.accordion[open]>summary::after{{content:"−"}}.accordion-content{{padding:0 clamp(16px,2vw,24px) clamp(16px,2vw,24px)}}.finding-filters{{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:12px;align-items:end;margin:0 0 14px;padding:14px;background:#f5f8fb;border:1px solid #d8dee5;border-radius:8px}}.finding-filters label{{display:flex;flex-direction:column;font-size:12px;font-weight:600;color:#34495e;gap:4px}}.finding-filters input,.finding-filters select{{width:100%;padding:8px;border:1px solid #aeb9c4;border-radius:5px;background:white}}.clear-filters{{padding:9px 14px;border:1px solid #7890aa;border-radius:5px;background:white;cursor:pointer}}.filter-count{{font-weight:600;color:#4d5966;align-self:center}}.pagination-controls{{display:flex;align-items:center;justify-content:flex-end;gap:10px;flex-wrap:wrap;margin:0 0 10px}}.pagination-controls .page-status{{font-weight:600;color:#4d5966}}.pagination-controls button,.pagination-controls select{{padding:8px 12px;border:1px solid #7890aa;border-radius:5px;background:white}}.pagination-controls label{{display:flex;align-items:center;gap:6px;font-size:13px;font-weight:600}}.pagination-controls button:disabled{{opacity:.55;cursor:not-allowed}}.expand-button{{width:28px;height:28px;border:1px solid #7890aa;background:white;border-radius:5px;font-size:18px;cursor:pointer}}.finding-detail td{{background:#f5f8fb;padding:16px}}.detail-grid{{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px 24px}}.detail-wide{{grid-column:1/-1}}.detail-grid h4{{margin:0 0 4px;color:#17365d}}.detail-grid p{{margin:0}}.priority{{display:inline-block;padding:3px 8px;border-radius:999px;font-weight:600}}.priority-critical{{background:#fde7e7;color:#8a1c1c}}.priority-high{{background:#fff0d9;color:#744600}}.priority-medium{{background:#e8f0fb;color:#244d7d}}.priority-low{{background:#edf1f4;color:#43515e}}.note{{border-left:5px solid #17365d;padding:12px;background:#eef4fa}}.dashboard-navigation{{margin:12px 0}}.dashboard-navigation a{{display:inline-block;padding:8px 12px;border-radius:5px;background:#1d4ed8;color:white;text-decoration:none;font-weight:600}}.formula{{border-left:4px solid #66788a;background:#f6f8fa;padding:10px 12px;overflow-wrap:anywhere}}.narrative-evidence{{position:relative;white-space:pre-wrap;background:#fff;border:1px solid #d8dee5;border-radius:7px;padding:14px;max-height:300px;overflow:auto}}mark{{background:#ffeb3b;color:#17202a;padding:1px 2px;border-radius:2px}}.attribution-note{{margin-top:8px!important;font-size:12px;color:#596673}}.evidence-label{{display:inline-block;margin-bottom:8px;padding:4px 8px;border-radius:999px;background:#e8f0fb;color:#244d7d;font-weight:700;font-size:12px}}.review-instruction{{margin-top:10px!important;padding:10px 12px;background:#eef4fa;border-left:4px solid #17365d}}.missing-narrative{{padding:12px;background:#fff3cd;border-left:4px solid #9a6700}}.loading-note{{color:#596673;font-style:italic}}footer{{padding:30px 4vw;background:#17365d;color:white;margin-top:30px}}code{{background:#eef1f4;padding:2px 5px}}@media(max-width:720px){{.detail-grid{{grid-template-columns:1fr}}.detail-wide{{grid-column:auto}}}}@media print{{.table-container{{overflow:visible}}.finding-detail[hidden]{{display:table-row}}}}</style></head><body>
<header><h1>Crash Data Quality Artificial Intelligence (CDQAI)</h1><h2>Evidence and Review Dashboard — Version {html.escape(config.version)}</h2><p>CDQAI combines deterministic rules and machine-learning anomaly detection to prioritize Kentucky crash records for human review.</p></header>
<main><div class="note"><strong>Interpretation:</strong> CDQAI reports observable evidence and statistical unusualness. A finding is not a determination that a record is wrong. Analysts must review the underlying record and applicable business rules.</div>
{DASHBOARD_LOADING_MARKUP}
<section><h2>About This Run</h2><div class="cards">{cards}</div></section>
<details class="accordion"><summary>How CDQAI Works</summary><div class="accordion-content">{explanation}</div></details>
<details class="accordion"><summary>Deterministic Narrative/Structured Data Reference</summary><div class="accordion-content">{build_deterministic_phrase_reference_html(config)}</div></details>
<details class="accordion"><summary>About CDQAI</summary><div class="accordion-content">{provenance}</div></details>
<details class="accordion" open><summary>Top Actionable Findings</summary><div class="accordion-content"><div class="block-expansion-controls" data-table="top-findings-table"><button type="button" class="clear-filters expand-block" data-open="true">Expand all</button> <button type="button" class="clear-filters expand-block" data-open="false">Collapse all</button><span> Applies only to this block.</span></div><p>Expand a row for evidence agreement, recommended action, explanation, and sources. Click a column heading to sort.</p>{_findings_table(top, "top-findings-table", factor_lookup=factor_lookup, factor_data_loaded=factor_data_loaded)}{REVIEW_CONTROLS}</div></details>
<details class="accordion"><summary>All Findings</summary><div class="accordion-content"><div class="block-expansion-controls" data-table="all-findings-table"><button type="button" class="clear-filters expand-block" data-open="true">Expand page</button> <button type="button" class="clear-filters expand-block" data-open="false">Collapse page</button><span> Applies only to the current page.</span></div><p>Search and filter the complete findings set. Navigate pages to review all matching records. Click a column heading to sort the complete result set.</p>{_findings_table(all_findings, "all-findings-table", include_filters=True, factor_lookup=factor_lookup, factor_data_loaded=factor_data_loaded, paginated=True)}</div></details>
<details class="accordion"><summary>Narrative-Derived Classifications</summary><div class="accordion-content"><div class="note"><strong>No field-level narrative classifications are available in this run.</strong><p>CDQAI does not yet produce extracted field values from narratives. Narrative anomaly scores and scooter coding-review alerts remain in All Findings; they are different kinds of output.</p></div></div></details>
<section><h2>Important Limitations</h2><p>Crash data alone cannot fully measure accessibility, timeliness, or integration across systems. Model percentiles describe relative unusualness within the analyzed dataset, not probability of error. Missing and sparse narratives are reported as completeness evidence and are excluded from the actionable queue unless another signal exists.</p></section></main>
<footer><strong>Crash Data Quality Artificial Intelligence (CDQAI)</strong><br>Version {html.escape(config.version)} · Kentucky Transportation Center · University of Kentucky<br>Generated: {generated}</footer><script src="{html.escape(str(finding_index_name))}"></script><script>
const dashboardLoadingStatus=document.getElementById('dashboard-loading-status');
const dashboardLoadingMessage=document.getElementById('dashboard-loading-detail');
const activeDashboardLoaders=new Map();
let nextDashboardLoaderId=0;
function beginDashboardLoading(message){{
 const token=++nextDashboardLoaderId;
 activeDashboardLoaders.set(token,message);
 dashboardLoadingMessage.textContent=message;
 dashboardLoadingStatus.hidden=false;
 return token;
}}
function endDashboardLoading(token){{
 activeDashboardLoaders.delete(token);
 const messages=[...activeDashboardLoaders.values()];
 if(messages.length)dashboardLoadingMessage.textContent=messages[messages.length-1];
 else dashboardLoadingStatus.hidden=true;
}}
function findingGroups(table){{const groups=[],rows=table.tBodies[0].rows;for(let index=0;index<rows.length;index++){{const row=rows[index];if(row.classList.contains('finding-summary'))groups.push([row,row.nextElementSibling]);}}return groups;}}
function escapeHtml(value){{return String(value??'').replace(/[&<>"']/g,c=>({{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}}[c]));}}
window.CDQAINarratives=window.CDQAINarratives||{{}};
const findingChunkPromises=new Map();
const loadedFindingChunks=[];
function rememberFindingChunk(chunk){{
 const previous=loadedFindingChunks.indexOf(chunk);
 if(previous>=0)loadedFindingChunks.splice(previous,1);
 loadedFindingChunks.push(chunk);
 while(loadedFindingChunks.length>2){{
  const expired=loadedFindingChunks.shift();
  for(const mfn of Object.keys(window.CDQAIAllFindingDetails[expired]?.narratives||{{}}))delete window.CDQAINarratives[mfn];
  delete window.CDQAIAllFindingDetails[expired];
  findingChunkPromises.delete(expired);
 }}
}}
function loadFindingChunk(index){{
 const metadata=window.CDQAIAllFindings;
 if(!metadata) return Promise.reject(new Error('The findings index is missing.'));
 const chunk=Math.floor(index/metadata.detailChunkSize),cached=window.CDQAIAllFindingDetails?.[chunk];
 if(cached){{rememberFindingChunk(chunk);return Promise.resolve(cached);}}
 if(findingChunkPromises.has(chunk))return findingChunkPromises.get(chunk);
 const filename=metadata.detailPrefix+String(chunk).padStart(4,'0')+'.js';
 const promise=new Promise((resolve,reject)=>{{
  const script=document.createElement('script');script.src=filename;
  script.onload=()=>{{const asset=window.CDQAIAllFindingDetails?.[chunk];if(asset){{rememberFindingChunk(chunk);resolve(asset);}}else reject(new Error(filename+' loaded without its detail data.'));}};
  script.onerror=()=>reject(new Error('Could not load '+filename+'. Keep the dashboard_data folder from the same run beside this dashboard.'));
  document.head.appendChild(script);
 }});
 findingChunkPromises.set(chunk,promise);
 promise.catch(()=>findingChunkPromises.delete(chunk));
 return promise;
}}
function renderPagedFinding(index){{
 const record=window.CDQAIAllFindings.records[index],detailId='all-findings-table-finding-detail-'+index;
 const factors=record.slice(8,11).map(value=>escapeHtml(JSON.stringify(value)));
 const conflicts=escapeHtml(JSON.stringify(record[14]||[]));
 const conflictTypes=escapeHtml(JSON.stringify(record[15]||[]));
 return `<tr class="finding-summary" data-finding-index="${{index}}" data-narrative-status="${{escapeHtml(record[7])}}" data-primary-issue="${{escapeHtml(record[1])}}" data-categories="${{escapeHtml(record[11])}}" data-confidence="${{Number(record[3]).toFixed(1)}}" data-evidence-strength="${{escapeHtml(record[4])}}" data-analyst-priority="${{escapeHtml(record[6])}}" data-human-factors="${{factors[0]}}" data-environmental-factors="${{factors[1]}}" data-vehicle-factors="${{factors[2]}}" data-narrative-tabular-conflicts="${{conflicts}}" data-narrative-tabular-conflict-types="${{conflictTypes}}"><td><button class="expand-button" type="button" aria-expanded="false" aria-controls="${{detailId}}" data-mfn="${{escapeHtml(record[0])}}" data-finding-index="${{index}}">+</button><label class="review-flag"><input type="checkbox" class="flag-review" data-mfn="${{escapeHtml(record[0])}}" aria-label="Add crash ${{escapeHtml(record[0])}} to PDF"> Add to PDF</label></td><td>${{escapeHtml(record[0])}}</td><td>${{escapeHtml(record[1])}}</td><td><span class="priority priority-${{escapeHtml(record[2].toLowerCase())}}">${{escapeHtml(record[2])}}</span></td><td data-sort-value="${{Number(record[3]).toFixed(1)}}">${{Number(record[3]).toFixed(1)}}</td><td>${{escapeHtml(record[4])}}</td><td data-sort-value="${{record[5]}}">${{record[5]}}</td><td>${{escapeHtml(record[6])}}</td></tr><tr id="${{detailId}}" class="finding-detail" data-paged="true" hidden><td colspan="8"><p class="loading-note">Expand to load finding details.</p></td></tr>`;
}}
function focusNarrativeEvidence(slot) {{
 const panel=slot.querySelector('.narrative-evidence'), mark=panel?.querySelector('mark');
 if(mark) panel.scrollTop=Math.max(0,mark.offsetTop-24);
}}
function renderNarrative(mfn,slot) {{
 if(!window.CDQAINarratives) {{slot.innerHTML='<p class="missing-narrative"><strong>Narrative companion unavailable.</strong> Keep the dashboard_data folder from the same run beside this dashboard, then reload this page.</p>';return;}}
 const item=window.CDQAINarratives[mfn];
 if(!item||!String(item.narrativeFull||'').trim()) {{slot.innerHTML='<p class="missing-narrative"><strong>Narrative unavailable.</strong> Restore or rejoin the source narrative before spot-checking this record.</p>';return;}}
 const text=Array.from(String(item.narrativeFull)),spans=[...(item.evidenceSpans||[])].filter(s=>Number.isInteger(s.start)&&Number.isInteger(s.end)&&s.start>=0&&s.end>s.start&&s.end<=text.length&&text.slice(s.start,s.end).join('')===s.text).sort((a,b)=>a.start-b.start);
 let cursor=0,body='',count=0;
 for(const span of spans) {{if(span.start<cursor)continue;body+=escapeHtml(text.slice(cursor,span.start).join(''));body+='<mark title="'+escapeHtml(span.reason||'Highlighted evidence')+'">'+escapeHtml(text.slice(span.start,span.end).join(''))+'</mark>';cursor=span.end;count++;}}
 body+=escapeHtml(text.slice(cursor).join(''));
 const label=count?count+' yellow highlight'+(count===1?'':'s'):'No supported text highlight';
 const method=({{'direct_rule_phrase':'Rule-triggered language','sentence_removal_sensitivity':'Model sentence sensitivity','mixed_rule_and_sensitivity':'Rule and model sensitivity'}})[item.evidenceMethod]||'';
 const instruction=count?'Compare the highlighted passages with the coded fields and original report. Model sensitivity is a review aid, not proof of an error.':'Review the recorded triggers, coded fields, and complete narrative against the original report. No specific passage has been identified for highlighting in this finding.';
 slot.innerHTML='<div class="evidence-label">'+escapeHtml(label+(count&&method?' - '+method:''))+'</div><p class="analysis-coverage">'+escapeHtml(item.analysisCoverage||'Full-text model coverage unavailable for this displayed narrative.')+'</p><div class="narrative-evidence">'+body+'</div><p class="attribution-note">'+escapeHtml(item.evidenceExplanation||'')+'</p><p class="review-instruction"><strong>What to check:</strong> '+instruction+'</p>';
 focusNarrativeEvidence(slot);
}}
async function setFindingExpanded(button,opening) {{
 const row=document.getElementById(button.getAttribute('aria-controls'));
 row.hidden=!opening;button.textContent=opening?'-':'+';button.setAttribute('aria-expanded',String(opening));
 if(!opening)return;
 const loadingToken=beginDashboardLoading('Loading finding details…');
 try {{
  const index=Number(button.dataset.findingIndex),asset=await loadFindingChunk(index),mfn=button.dataset.mfn;
  if(button.getAttribute('aria-expanded')!=='true')return;
  if(row.dataset.paged==='true')row.innerHTML=asset.details[index]||'<td colspan="8"><p class="missing-narrative">Finding details are missing from the companion file.</p></td>';
  if(document.body.classList.contains('reviewer-dashboard')){{
   const detailGrid=row.querySelector('.detail-grid');
   if(detailGrid&&!detailGrid.querySelector('.analyst-review')&&window.CDQAIReviewerForm)
    detailGrid.insertAdjacentHTML('beforeend',window.CDQAIReviewerForm(index));
   if(window.CDQAIReviewerSync)window.CDQAIReviewerSync();
  }}
  if(asset.narratives[mfn])window.CDQAINarratives[mfn]=asset.narratives[mfn];
  const slot=row.querySelector('.narrative-slot');
  if(slot&&!slot.dataset.loaded){{renderNarrative(mfn,slot);slot.dataset.loaded='true';}}
  if(slot)focusNarrativeEvidence(slot);
 }} catch(error) {{
  if(row.dataset.paged==='true')row.innerHTML='<td colspan="8"><p class="missing-narrative">'+escapeHtml(error.message)+'</p></td>';
  else{{const slot=row.querySelector('.narrative-slot');if(slot)slot.innerHTML='<p class="missing-narrative">'+escapeHtml(error.message)+'</p>';}}
 }} finally {{
  endDashboardLoading(loadingToken);
 }}
}}
document.addEventListener('click',event=>{{const button=event.target.closest('.expand-button');if(button)setFindingExpanded(button,button.getAttribute('aria-expanded')!=='true');}});
for(const controls of document.querySelectorAll('.block-expansion-controls')){{
 const table=document.getElementById(controls.dataset.table);if(!table)continue;
 for(const button of controls.querySelectorAll('.expand-block'))button.addEventListener('click',()=>{{
  const opening=button.dataset.open==='true',section=table.closest('details');
  if(opening&&section)section.open=true;
  for(const [summary] of findingGroups(table)){{if(opening&&summary.hidden)continue;const rowButton=summary.querySelector('.expand-button');if(rowButton)setFindingExpanded(rowButton,opening);}}
 }});
}}
for(const table of document.querySelectorAll('table.sortable')){{if(table.dataset.paginated==='true')continue;[...table.querySelectorAll('thead th')].forEach((heading,index)=>{{if(!index)return;heading.addEventListener('click',()=>{{const groups=findingGroups(table);const ascending=heading.dataset.direction!=='asc';table.querySelectorAll('th').forEach(x=>delete x.dataset.direction);heading.dataset.direction=ascending?'asc':'desc';groups.sort((x,y)=>{{const A=x[0].cells[index],B=y[0].cells[index],av=A.dataset.sortValue??A.textContent.trim(),bv=B.dataset.sortValue??B.textContent.trim(),an=Number(av),bn=Number(bv);const comparison=!Number.isNaN(an)&&!Number.isNaN(bn)?an-bn:av.localeCompare(bv,undefined,{{numeric:true}});return ascending?comparison:-comparison;}});for(const group of groups)for(const row of group)table.tBodies[0].appendChild(row);}});}});}}
for(const controls of document.querySelectorAll('.finding-filters')){{
 const table=document.getElementById(controls.dataset.table),pagination=document.querySelector(`.pagination-controls[data-table="${{controls.dataset.table}}"]`),metadata=window.CDQAIAllFindings;
 const search=controls.querySelector('.filter-search'),issue=controls.querySelector('.filter-issue'),strength=controls.querySelector('.filter-strength'),analyst=controls.querySelector('.filter-analyst'),narrative=controls.querySelector('.filter-narrative'),minimum=controls.querySelector('.filter-confidence-min'),maximum=controls.querySelector('.filter-confidence-max'),count=controls.querySelector('.filter-count'),factorFilters=[...controls.querySelectorAll('.factor-filter')],conflictSection=controls.querySelector('.narrative-conflict-section');
 const pageStatus=pagination?.querySelector('.page-status');
 if(!metadata||!table||!pagination){{count.classList.remove('loading-status');count.textContent='Findings index unavailable. Keep the dashboard_data folder from the same run beside this dashboard.';if(pageStatus){{pageStatus.classList.remove('loading-status');pageStatus.textContent='Findings index unavailable';}}dashboardLoadingStatus.hidden=true;continue;}}
 const records=metadata.records,previous=pagination.querySelector('.page-previous'),next=pagination.querySelector('.page-next'),pageSizeInput=pagination.querySelector('.page-size');
 let generation=0,searchTimer,pageSize=Number(pageSizeInput.value)||metadata.pageSize,page=1,filteredIndices=[],sortColumn=0,sortAscending=true;
 const renderPage=()=>{{
  const pageCount=Math.max(1,Math.ceil(filteredIndices.length/pageSize));page=Math.min(page,pageCount);
  const start=(page-1)*pageSize;table.tBodies[0].innerHTML=filteredIndices.slice(start,start+pageSize).map(renderPagedFinding).join('');
   if(window.CDQAIReviewSync)window.CDQAIReviewSync();
  pageStatus.classList.remove('loading-status');
  pageStatus.textContent=`Page ${{page.toLocaleString()}} of ${{pageCount.toLocaleString()}} · ${{filteredIndices.length.toLocaleString()}} findings`;
  previous.disabled=page<=1;next.disabled=page>=pageCount;
 }};
 const sortResults=()=>{{
  if(sortColumn===0)return;
  const recordColumn=sortColumn-1;
  filteredIndices.sort((a,b)=>{{
   const av=records[a][recordColumn],bv=records[b][recordColumn],an=Number(av),bn=Number(bv);
   const comparison=av!==''&&bv!==''&&!Number.isNaN(an)&&!Number.isNaN(bn)?an-bn:String(av).localeCompare(String(bv),undefined,{{numeric:true}});
   return comparison===0?a-b:sortAscending?comparison:-comparison;
  }});
 }};
 const apply=()=>{{
  const current=++generation,loadingToken=beginDashboardLoading('Filtering findings…'),query=search.value.trim().toLowerCase(),minValue=minimum.value?Number(minimum.value):null,maxValue=maximum.value?Number(maximum.value):null;
  const matches=[];
  const selectedFactors=Object.fromEntries(factorFilters.map(filter=>[filter.dataset.factorType,new Set([...filter.querySelectorAll('.factor-option:checked')].map(input=>input.value))]));
  const selectedCodes=Object.fromEntries(Object.entries(selectedFactors).map(([type,codes])=>[type,[...codes]]));
  const matchAllCodes=Object.fromEntries(factorFilters.map(filter=>[filter.dataset.factorType,filter.querySelector('.factor-match-all').checked]));
  const selectedConflicts=new Set(conflictSection?[...conflictSection.querySelectorAll('.narrative-conflict-option:checked')].map(input=>input.value):[]);
  const matchAllConflicts=conflictSection?.querySelector('.narrative-conflict-match-all')?.checked===true;
  const matchesFactorCodes=(type,recordCodes)=>{{
   const selected=selectedCodes[type];
   if(!selected.length)return true;
   return matchAllCodes[type]?selected.every(code=>recordCodes.includes(code)):selected.some(code=>recordCodes.includes(code));
  }};
  for(const filter of factorFilters){{const selected=selectedFactors[filter.dataset.factorType],summary=filter.querySelector('summary');summary.textContent=selected.size?`${{selected.size}} selected`:`All ${{filter.dataset.label}}`;}}
  count.classList.add('loading-status');
  count.textContent='Filtering findings…';
  const processBatch=start=>{{
   if(current!==generation){{endDashboardLoading(loadingToken);return;}}
   const end=Math.min(start+5000,records.length);
   for(let index=start;index<end;index++){{
    const record=records[index],factorsMatch=matchesFactorCodes('human',record[8])&&matchesFactorCodes('environmental',record[9])&&matchesFactorCodes('vehicle',record[10]);
    const conflicts=record[15]||[],selected=[...selectedConflicts];
    const conflictsMatch=!selected.length||(matchAllConflicts?selected.every(category=>conflicts.includes(category)):selected.some(category=>conflicts.includes(category)));
    if(factorsMatch&&conflictsMatch&&(!query||record[12].includes(query))&&(!issue.value||record[1]===issue.value)&&(!strength.value||record[4]===strength.value)&&(!analyst.value||record[6]===analyst.value)&&(!narrative.value||record[7]===narrative.value)&&(minValue===null||record[3]>=minValue)&&(maxValue===null||record[3]<=maxValue))matches.push(index);
   }}
   if(end<records.length){{requestAnimationFrame(()=>processBatch(end));return;}}
   filteredIndices=matches;page=1;sortResults();renderPage();
   count.classList.remove('loading-status');
   count.textContent=`${{matches.length.toLocaleString()}} finding${{matches.length===1?'':'s'}} match`;
   endDashboardLoading(loadingToken);
  }};
  processBatch(0);
 }};
 const scheduleApply=event=>{{if(event.target===search){{clearTimeout(searchTimer);searchTimer=setTimeout(apply,150);}}else{{clearTimeout(searchTimer);apply();}}}};
 for(const input of controls.querySelectorAll('input,select'))input.addEventListener(input.type==='checkbox'?'change':'input',scheduleApply);
 for(const heading of table.querySelectorAll('thead th'))heading.addEventListener('click',()=>{{const column=[...table.querySelectorAll('thead th')].indexOf(heading);if(!column)return;sortAscending=sortColumn===column?!sortAscending:true;sortColumn=column;table.querySelectorAll('th').forEach(item=>delete item.dataset.direction);heading.dataset.direction=sortAscending?'asc':'desc';sortResults();page=1;renderPage();}});
 previous.addEventListener('click',()=>{{if(page>1){{page--;renderPage();}}}});
 next.addEventListener('click',()=>{{if(page<Math.ceil(filteredIndices.length/pageSize)){{page++;renderPage();}}}});
 pageSizeInput.addEventListener('change',()=>{{pageSize=Number(pageSizeInput.value)||metadata.pageSize;page=1;renderPage();}});
 for(const filter of factorFilters){{
  filter.querySelector('.factor-select-all').addEventListener('click',()=>{{for(const input of filter.querySelectorAll('.factor-option'))input.checked=true;apply();}});
  filter.querySelector('.factor-clear').addEventListener('click',()=>{{for(const input of filter.querySelectorAll('.factor-option'))input.checked=false;apply();}});
 }}
 if(conflictSection){{
  conflictSection.querySelector('.narrative-conflict-select-all').addEventListener('click',()=>{{for(const input of conflictSection.querySelectorAll('.narrative-conflict-option'))input.checked=true;apply();}});
  conflictSection.querySelector('.narrative-conflict-clear').addEventListener('click',()=>{{for(const input of conflictSection.querySelectorAll('.narrative-conflict-option'))input.checked=false;apply();}});
 }}
 controls.querySelector('.clear-filters').addEventListener('click',()=>{{clearTimeout(searchTimer);for(const input of controls.querySelectorAll('input,select')){{if(input.type==='checkbox')input.checked=false;else input.value='';}}apply();}});
 apply();
}}
if(!document.querySelector('.finding-filters'))dashboardLoadingStatus.hidden=true;
{REVIEW_SCRIPT}
</script></body></html>'''
    path.write_text(document, encoding="utf-8")
    logger.info("Dashboard written: %s", path)
    reviewer_path = config.outputs_dir / "reviewer_dashboard.html"
    if reviewer_path.resolve() == path.resolve():
        raise ValueError("The standard dashboard and reviewer dashboard must use different file paths.")
    reviewer_document = _build_reviewer_dashboard_document(
        document, config.version, uuid.uuid4().hex
    )
    reviewer_path.write_text(reviewer_document, encoding="utf-8")
    logger.info("Reviewer dashboard written: %s", reviewer_path)


def _build_reviewer_dashboard_document(document: str, version: str, run_id: str) -> str:
    escaped_version = html.escape(version)
    reviewer_controls = REVIEWER_CONTROLS.replace(
        "__CDQAI_RUN_ID_TEXT__", html.escape(run_id)
    )
    title = f"<title>CDQAI {escaped_version}</title>"
    header = (
        f"<h2>Evidence and Review Dashboard — Version {escaped_version}</h2>"
    )
    about_section = "<section><h2>About This Run</h2>"
    for marker, replacement in (
        ("<body>", '<body class="reviewer-dashboard">'),
        (title, f"<title>CDQAI {escaped_version} Reviewer Dashboard</title>"),
        (
            header,
            f"<h2>Reviewer Dashboard — Version {escaped_version}</h2>",
        ),
        (
            about_section,
            _reviewer_guidance_html(version) + reviewer_controls + about_section,
        ),
    ):
        if marker not in document:
            raise RuntimeError(f"Could not prepare reviewer dashboard: missing {marker!r}.")
        document = document.replace(marker, replacement, 1)

    if "</style>" not in document:
        raise RuntimeError("Could not prepare reviewer dashboard: dashboard styles are missing.")
    document = document.replace("</style>", REVIEWER_STYLES + "</style>", 1)

    script_marker = "</script></body></html>"
    if script_marker not in document:
        raise RuntimeError("Could not prepare reviewer dashboard: dashboard script is missing.")
    reviewer_script = (
        REVIEWER_SCRIPT
        .replace("__CDQAI_VERSION__", json.dumps(version))
        .replace("__CDQAI_RUN_ID__", json.dumps(run_id))
    )
    document = document.replace(
        script_marker, reviewer_script + script_marker, 1
    )
    return document


def _reviewer_guidance_html(version: str) -> str:
    return f'''<section class="reviewer-guidance">
<h2>Things to look for in CDQAI version {html.escape(version)}</h2>
<p>These are review prompts, not conclusions. Compare each alert with the original crash record, narrative, and applicable codebook.</p>
<h3>Narrative and Structured Data</h3>
<ul>
<li>Check for direct disagreement on aggressive driving, DUI impairment, lane departure, hit-and-run, speeding, vehicle maneuver or direction, crash manner, traffic control, construction, commercial motor vehicle status, collision object, and junction relationship.</li>
<li>Check explicit phone-use or distraction language against Human Factor codes. Locally negated phrases are excluded; the phrase check does not establish driver identity or causation.</li>
<li>Check narrative injury language against coded injury fields. Narrative context may not identify which person the statement describes.</li>
<li>Confirm that a disagreement is not explained by ambiguity, timing, differing definitions, unavailable values, or a codebook change. The Deterministic Narrative/Structured Data Reference explains the exact phrases and mappings.</li>
</ul>
<h3>Completeness, coding, and consistency</h3>
<ul>
<li>Review missing or sparse narratives, missing required values, unmapped crash-severity, person-injury, contributing-factor, and configured code-domain values.</li>
<li>Check person/unit key integrity and crash-level injured/killed counts against matched person records when those data are available.</li>
<li>Check date/year and any configured weekday consistency, plus repeated crash identifiers and distinct crash attributes.</li>
</ul>
<h3>Model-based alerts</h3>
<p>Structured and narrative anomaly scores identify unusual records relative to this run; they are not probabilities of error. A rare or unusual record may be correctly coded.</p>
<p>Optional checks depend on run configuration, source fields, code maps, and available person/factor data. If a check did not run, its absence is not evidence that the record passed that check.</p>
</section>'''
