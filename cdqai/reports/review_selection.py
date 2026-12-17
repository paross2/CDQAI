# CDQAI file version: 2.6.2
"""Local PDF selection and reviewer feedback controls."""

REVIEW_CONTROLS = '''<section class="review-controls"><h2>PDF selection</h2>
<p>Choose <strong>Add to PDF</strong> beside a crash, then print only the selected crashes.
In the print dialog, choose Save as PDF or Microsoft Print to PDF.</p>
<p><strong id="review-count" role="status" aria-live="polite">0 crashes selected for PDF</strong></p>
<button id="print-flagged" type="button" disabled>Print selected crashes / Save as PDF</button>
<button id="clear-flagged" type="button" disabled>Clear PDF selection</button>
<p>Selections stay active while filtering and changing pages, and clear when you reload or close this dashboard.
The PDF contains available narratives and highlights; keep it in approved local storage.</p>
</section>'''

REVIEWER_CONTROLS = '''<section class="reviewer-feedback"><h2>Submit reviewer feedback</h2>
<p>Choose one response in each expanded finding. The CSV includes MFNs and finding labels only for findings you reviewed; it excludes narrative text and raw structured values. Nothing is uploaded, and no reviewer identity or free-text notes are collected.</p>
<p>Responses remain in this browser session only. Save the CSV before reloading or closing the page.</p>
<p>When the Save As dialog opens, choose this project's <code>outputs/review_feedback</code> folder so the CSV is available for follow-up analysis. The browser asks you to confirm the location; this dashboard cannot write silently to a fixed path.</p>
<p><strong>Feedback run ID:</strong> <code>__CDQAI_RUN_ID_TEXT__</code></p>
<p><strong id="reviewer-review-count" role="status" aria-live="polite">0 findings reviewed</strong></p>
<button id="submit-review-feedback" type="button" disabled>Submit feedback and save CSV</button>
<p id="reviewer-feedback-status" role="status" aria-live="polite"></p>
</section>'''

REVIEWER_STYLES = '''
.reviewer-guidance,.reviewer-feedback{margin:18px 0;padding:16px 20px;background:#f5f8fb;border:1px solid #cbd5e1;border-radius:8px}
.reviewer-guidance h2,.reviewer-feedback h2{margin-top:0;color:#17365d}
.reviewer-guidance h3{margin:16px 0 4px;color:#17365d;font-size:1.05rem}
.reviewer-guidance p,.reviewer-guidance ul,.reviewer-feedback p{margin:6px 0}
.analyst-review{grid-column:1/-1;margin:4px 0 10px;padding:14px;border:1px solid #b8c5d3;border-radius:7px;background:#f8fafc}
.analyst-review legend{padding:0 5px;font-weight:700;color:#17365d}
.analyst-review-options{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:8px}
.analyst-review-options label{display:flex;align-items:flex-start;gap:8px;padding:8px;border:1px solid #d8dee5;border-radius:5px;background:white;font-weight:400;cursor:pointer}
.analyst-review-options input{flex:0 0 auto;width:16px!important;height:16px;margin:2px 0 0;padding:0!important}
.analyst-review-options label:focus-within{outline:2px solid #2563eb;outline-offset:2px}
#reviewer-feedback-status{font-weight:600;color:#334155}
@media(max-width:560px){.reviewer-guidance,.reviewer-feedback{padding:12px}.analyst-review-options{grid-template-columns:1fr}}
'''

REVIEW_SCRIPT = r'''
const flaggedCrashes = new Set();
const printFlagged = document.getElementById('print-flagged');
const clearFlagged = document.getElementById('clear-flagged');
function syncReviewSelection() {
  for (const box of document.querySelectorAll('.flag-review')) box.checked = flaggedCrashes.has(box.dataset.mfn);
  document.getElementById('review-count').textContent = flaggedCrashes.size + ' crash' + (flaggedCrashes.size===1?'':'es') + ' selected for PDF';
  printFlagged.disabled = clearFlagged.disabled = flaggedCrashes.size === 0;
  if (window.CDQAIReviewerSync) window.CDQAIReviewerSync();
}
window.CDQAIReviewSync = syncReviewSelection;
document.addEventListener('change', event => {
  const box = event.target.closest('.flag-review');
  if (!box) return;
  if (box.checked) flaggedCrashes.add(box.dataset.mfn); else flaggedCrashes.delete(box.dataset.mfn);
  syncReviewSelection();
});
clearFlagged.addEventListener('click', () => {flaggedCrashes.clear(); syncReviewSelection();});
printFlagged.addEventListener('click', async () => {
  if (!flaggedCrashes.size) return;
  if (!window.CDQAIAllFindings) {
    alert('The findings index is missing. Keep the dashboard_data folder from the same run beside this dashboard.');
    return;
  }
  const table = document.getElementById('all-findings-table');
  const selected = new Map();
  const report = window.open('', '_blank');
  if (!report) {alert('Allow pop-ups for this local dashboard, then click Print flagged crashes again.'); return;}
  const doc = report.document;
  doc.open();
  doc.write('<!doctype html><html><head><meta charset="utf-8"><title>CDQAI selected crash report</title><style>body{font:12pt Arial,sans-serif;margin:24px;color:#111}h1{font-size:20pt}h2{font-size:16pt}h4{margin-bottom:4px}p{margin-top:4px}table{border-collapse:collapse;width:100%;font-size:10pt}td,th{padding:6px;border:1px solid #aaa;text-align:left;overflow-wrap:anywhere}.crash{break-before:page}.crash:first-of-type{break-before:auto}.narrative-evidence{white-space:pre-wrap;overflow-wrap:anywhere;max-height:none;overflow:visible}mark{background:#ffe58f;color:#111;border-bottom:1px solid #8a6900;print-color-adjust:exact;-webkit-print-color-adjust:exact}h2,h4{break-after:avoid}.attribution-note{font-size:10pt}.missing-narrative{border:1px solid #aaa;padding:10px}@page{margin:15mm}@media print{.print-toolbar{display:none}body{margin:0}}</style></head><body><div class="print-toolbar"><button id="report-print">Print / Save as PDF</button><p>Choose Save as PDF or Microsoft Print to PDF. Enable background graphics to retain yellow fills.</p></div><h1>Selected crash review report</h1><p id="report-meta"></p><p>Selected for analyst review; findings are not proof of an error. Contains protected local crash information.</p><main id="selected-crashes"></main></body></html>');
  doc.close();
  doc.getElementById('report-meta').textContent = document.title + ' | Loading selected crashes…';
  const container = doc.getElementById('selected-crashes');
  try {
    for (const mfn of flaggedCrashes) {
      const index = window.CDQAIAllFindings.records.findIndex(record => record[0] === mfn);
      if (index < 0) continue;
      const asset = await loadFindingChunk(index);
      const rows = document.createElement('table');
      rows.innerHTML = renderPagedFinding(index);
      const summary = rows.tBodies[0].rows[0], detail = rows.tBodies[0].rows[1];
      if (!asset.details[index]) throw new Error('Finding details are missing for MFN ' + mfn + '.');
      detail.innerHTML = asset.details[index];
      selected.set(mfn, [summary, detail, asset.narratives[mfn]]);
    }
    doc.getElementById('report-meta').textContent = document.title + ' | ' + selected.size + ' selected crashes | ' + new Date().toLocaleString();
    for (const [mfn, [summary, detail, narrative]] of selected) {
      const article = doc.createElement('article'); article.className = 'crash';
      const heading = doc.createElement('h2'); heading.textContent = 'Crash ' + mfn; article.appendChild(heading);
      const summaryTable = doc.createElement('table');
      const head = table.tHead.cloneNode(true); head.rows[0].deleteCell(0);
      const row = summary.cloneNode(true); row.hidden = false; row.deleteCell(0);
      summaryTable.appendChild(head); summaryTable.createTBody().appendChild(row); article.appendChild(summaryTable);
      const details = detail.querySelector('.detail-grid').cloneNode(true);
      const slot = details.querySelector('.narrative-slot');
      if (narrative) window.CDQAINarratives[mfn] = narrative;
      renderNarrative(mfn, slot);
      article.appendChild(details); container.appendChild(article);
    }
  } catch (error) {
    report.close();
    alert('Could not prepare the flagged-crash report: ' + error.message);
    return;
  }
  doc.getElementById('report-print').addEventListener('click', () => {report.focus(); report.print();});
  report.focus(); report.print();
});
syncReviewSelection();
'''

REVIEWER_SCRIPT = r'''
const reviewerResponses = new Map();
const feedbackButton = document.getElementById('submit-review-feedback');
const feedbackCount = document.getElementById('reviewer-review-count');
const feedbackStatus = document.getElementById('reviewer-feedback-status');
const feedbackVersion = __CDQAI_VERSION__;
const feedbackRunId = __CDQAI_RUN_ID__;

window.CDQAIReviewerForm = function(index) {
  const statuses = ['Not reviewed', 'True disagreement', 'Reasonable match', 'Unresolved'];
  const options = statuses.map((status, optionIndex) =>
    `<label><input class="analyst-review-input" type="radio" name="review-response-${index}" value="${status}" data-finding-index="${index}" ${optionIndex === 0 ? 'checked' : ''}><span>${status}</span></label>`
  ).join('');
  return `<fieldset class="analyst-review"><legend>Analyst review</legend><p>Choose the best assessment of this finding. The selection is local to this browser session.</p><div class="analyst-review-options">${options}</div></fieldset>`;
};

window.CDQAIReviewerSync = function() {
  for (const input of document.querySelectorAll('.analyst-review-input')) {
    const response = reviewerResponses.get(Number(input.dataset.findingIndex));
    input.checked = input.value === (response ? response.status : 'Not reviewed');
  }
  const reviewed = reviewerResponses.size;
  const total = window.CDQAIAllFindings?.records?.length || 0;
  feedbackCount.textContent = `${reviewed} of ${total} findings reviewed in this session`;
  feedbackButton.disabled = reviewed === 0;
};

document.addEventListener('change', event => {
  const input = event.target.closest('.analyst-review-input');
  if (!input) return;
  const index = Number(input.dataset.findingIndex);
  if (input.value === 'Not reviewed') reviewerResponses.delete(index);
  else reviewerResponses.set(index, {status: input.value, reviewedAtUtc: new Date().toISOString()});
  window.CDQAIReviewerSync();
});

function csvCell(value) {
  return '"' + String(value ?? '').replace(/"/g, '""') + '"';
}

window.CDQAIBuildFeedbackCsv = function() {
  const records = window.CDQAIAllFindings?.records;
  if (!Array.isArray(records)) throw new Error('The findings index is unavailable.');
  const headers = [
    'CDQAI_Version', 'Run_ID', 'MFN', 'Finding_Index', 'Primary_Issue',
    'Priority', 'Confidence_Score', 'Evidence_Strength', 'Evidence_Count',
    'Analyst_Priority', 'Issue_Categories', 'Narrative_Structured_Conflict_Domains',
    'Narrative_Structured_Conflict_Types', 'Review_Status', 'Reviewed_At_UTC'
  ];
  const rows = records.flatMap((record, index) => {
    const response = reviewerResponses.get(index);
    if (!response) return [];
    return [[
      feedbackVersion, feedbackRunId, record[0], index, record[1], record[2],
      record[3], record[4], record[5], record[6], record[11],
      JSON.stringify(record[14] || []), JSON.stringify(record[15] || []),
      response.status, response.reviewedAtUtc
    ]];
  });
  return [headers, ...rows].map(row => row.map(csvCell).join(',')).join('\r\n');
};

feedbackButton.addEventListener('click', async () => {
  try {
    if (!reviewerResponses.size) throw new Error('Review at least one finding before exporting.');
    if (typeof window.showSaveFilePicker !== 'function') {
      throw new Error('This browser does not support the Save As dialog. Use a current version of Microsoft Edge.');
    }
    const csv = '\ufeff' + window.CDQAIBuildFeedbackCsv();
    const timestamp = new Date().toISOString().replace(/[:.]/g, '-');
    const handle = await window.showSaveFilePicker({
      suggestedName: `CDQAI-review-feedback-${feedbackVersion}-${timestamp}.csv`,
      types: [{description: 'CSV files', accept: {'text/csv': ['.csv']}}]
    });
    const writable = await handle.createWritable();
    await writable.write(csv);
    await writable.close();
    feedbackStatus.textContent = `CSV saved for ${reviewerResponses.size} reviewed findings. Choose this project's outputs/review_feedback folder to make it available for follow-up analysis.`;
  } catch (error) {
    if (error.name === 'AbortError') {
      feedbackStatus.textContent = 'Save canceled; no feedback CSV was written.';
      return;
    }
    feedbackStatus.textContent = 'Could not save feedback CSV: ' + error.message;
  }
});

window.CDQAIReviewerSync();
'''
