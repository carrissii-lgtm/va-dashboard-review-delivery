"""Synthetic-only, read-only end-to-end benchmark: fixture -> live model
extraction -> workflow verification -> authority resolution -> staleness read.

Unlike stress_qwen3_fictional.py (which calls the model in isolation), this
drives the real chain the HTTP handler uses in knee_http_adapter.py, against
the fixed fictional left-knee fixture only. No user files, no VA records, no
internet. Requires a local Ollama server with qwen3:8b; a benchmark run where
the model is unavailable is still recorded, not skipped silently.

A pass here is NOT proof of reliable medical/legal analysis; semantic
entailment, clinical validation, and legal applicability remain
'not-assessed' by design (see finding_contract.verify_finding).
"""
from __future__ import annotations
import json
from pathlib import Path
import sys
from time import perf_counter
from datetime import datetime, timezone
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'backend'))
from finding_contract import Citation, Finding
from knee_model_adapter import extract_fictional, ModelOutputError
from knee_workflow import SyntheticKneeWorkflow

PURPOSES = {'diagnosis': 'diagnosis', 'service_event': 'service-event', 'functional_effect': 'standing'}
TRIALS = 3


def run_once(workflow, fixture):
    stage_times = {}
    before = perf_counter()
    try:
        extraction = extract_fictional(fixture, fictional_only=True)
    except ModelOutputError as exc:
        stage_times['extraction_seconds'] = round(perf_counter() - before, 2)
        return {'available': False, 'error_type': type(exc).__name__, 'error': str(exc), 'stage_times': stage_times}
    stage_times['extraction_seconds'] = round(perf_counter() - before, 2)

    pages = {p['page_no']: p for p in fixture['pages']}
    proposals, metadata = [], []
    for item in extraction['findings']:
        page = pages[item['page_no']]
        citation = Citation(fixture['document_id'], fixture['source_sha256'], 'pdf-page', item['page_no'],
                             page['page_text_sha256'], item['quote'])
        finding_id = str(uuid4())
        proposals.append(Finding(finding_id, PURPOSES[item['purpose']], 'left-knee', 'left',
                                  item['assertion_kind'], citation))
        metadata.append({'finding_id': finding_id, 'model_quote': item['model_quote'],
                          'quote_context': item['quote']})

    before = perf_counter()
    try:
        snapshot = workflow.run(proposals, model_execution='qwen3:8b-source-extraction', extraction_metadata=metadata)
    except ValueError as exc:
        stage_times['run_seconds'] = round(perf_counter() - before, 2)
        return {'available': True, 'error_type': 'ValueError', 'error': str(exc), 'stage_times': stage_times,
                'extracted_findings': len(extraction['findings'])}
    stage_times['run_seconds'] = round(perf_counter() - before, 2)

    before = perf_counter()
    reread = workflow.get(snapshot['run_id'])
    stage_times['reread_seconds'] = round(perf_counter() - before, 2)

    verified = sum(1 for v in snapshot['verification'] if v['mechanical_status'] == 'source-quote-verified')
    return {
        'available': True,
        'extracted_findings': len(extraction['findings']),
        'proposals_submitted': len(proposals),
        'verified_findings': verified,
        'authority_status': snapshot['authority'].get('status'),
        'run_status_immediately_after_write': snapshot['status'],
        'run_status_on_reread': reread['status'],
        'stale_reasons_on_reread': reread['stale_reasons'],
        'summary': snapshot['summary'],
        'stage_times': stage_times,
    }


def main():
    workflow = SyntheticKneeWorkflow()
    before = perf_counter()
    fixture = workflow.initialize()
    fixture_seconds = round(perf_counter() - before, 2)

    trials = []
    for idx in range(1, TRIALS + 1):
        before = perf_counter()
        result = run_once(workflow, fixture)
        total = round(perf_counter() - before, 2)
        result['total_seconds'] = total
        trials.append(result)
        print(f"TRIAL {idx}/{TRIALS}: available={result['available']} total={total}s "
              f"verified={result.get('verified_findings')}", flush=True)

    path = Path(__file__).resolve().parents[1] / 'docs' / 'KNEE-END-TO-END-BENCHMARK-RESULTS.json'
    path.write_text(json.dumps({
        'timestamp_utc': datetime.now(timezone.utc).isoformat(),
        'model': 'qwen3:8b',
        'fictional_only': True,
        'fixture_init_seconds': fixture_seconds,
        'trials': trials,
        'note': ('A pass here is NOT proof of reliable medical/legal analysis; semantic '
                 'entailment, clinical validation, and legal applicability remain '
                 'not-assessed by design. Independent clinical/legal review remains required.'),
    }, ensure_ascii=False, indent=2), encoding='utf-8')
    print('RESULT_FILE', path, flush=True)
    print('DONE trials', len(trials), 'available',
          sum(t['available'] for t in trials), flush=True)


if __name__ == '__main__':
    main()
