"""Opt-in API for a fixed, synthetic left-knee fixture only."""
from uuid import uuid4
from finding_contract import Citation, Finding
from knee_model_adapter import extract_fictional, ModelOutputError
from knee_workflow import SyntheticKneeWorkflow

PURPOSES = {'diagnosis':'diagnosis','service_event':'service-event','functional_effect':'standing'}
EXPECTED_LINES = ('Clinician assessment: Left knee osteoarthritis.',
                  'Recorded history: Left knee injury in service in 2014.',
                  'Patient reports: Left knee pain limits standing in 2026.')


def handle_post(handler, path):
    if path != '/api/fictional-knee/assess': return False
    body = handler._body_json()
    if not isinstance(body,dict) or set(body) != {'fictional_only'} or body['fictional_only'] is not True:
        raise ValueError('Explicit fictional_only:true is required; source paths and personal records are not accepted.')
    workflow = SyntheticKneeWorkflow()
    fixture = workflow.initialize()
    pages = fixture.get('pages', [])
    if len(pages) != len(EXPECTED_LINES) or any(
        page.get('page_no') != n or page.get('text','').splitlines() != ['FICTIONAL TEST RECORD - SYNTHETIC ONLY', expected]
        for n, (page,expected) in enumerate(zip(pages,EXPECTED_LINES),1)):
        raise ValueError('Synthetic fixture text differs from the approved test packet; model request withheld.')
    try:
        extraction = extract_fictional(fixture, fictional_only=True)
    except ModelOutputError as exc:
        handler._error(str(exc),503)
        return True
    pages = {p['page_no']:p for p in fixture['pages']}
    proposals = []
    metadata = []
    for item in extraction['findings']:
        page = pages[item['page_no']]
        citation = Citation(fixture['document_id'],fixture['source_sha256'],'pdf-page',item['page_no'],
                            page['page_text_sha256'],item['quote'])
        finding_id = str(uuid4())
        proposals.append(Finding(finding_id,PURPOSES[item['purpose']],'left-knee','left',item['assertion_kind'],citation))
        metadata.append({'finding_id':finding_id,'model_quote':item['model_quote'],'quote_context':item['quote']})
    handler._json(workflow.run(proposals,model_execution='qwen3:8b-source-extraction',extraction_metadata=metadata),201)
    return True


def handle_get(handler, path, query):
    if path != '/api/fictional-knee/result': return False
    run_id = query.get('run_id', [''])[0]
    handler._json(SyntheticKneeWorkflow().get(run_id))
    return True
