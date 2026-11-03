"""HTTP extension routing uses only the private synthetic fixture."""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'backend'))
import knee_http_adapter as api
from knee_model_adapter import ModelOutputError


class Handler:
    def __init__(self, body): self.body=body; self.response=None; self.code=None
    def _body_json(self): return self.body
    def _json(self, data, code=200): self.response=data; self.code=code
    def _error(self, text, code=400): self.response={'error':text}; self.code=code


class Workflow:
    def initialize(self): return {'document_id':'fictional','source_sha256':'a'*64,'pages':[
        {'page_no':i,'page_text_sha256':'b'*64,'text':'FICTIONAL TEST RECORD - SYNTHETIC ONLY\n'+line+'\n'}
        for i,line in enumerate(api.EXPECTED_LINES,1)]}
    def run(self, proposals, **kwargs): return {'findings':proposals,'model_execution':kwargs['model_execution'], 'extraction_metadata':kwargs['extraction_metadata']}
    def get(self, run_id): return {'run_id':run_id,'status':'fresh'}


class KneeHTTPTests(unittest.TestCase):
    def test_no_input_paths_and_explicit_fictional_confirmation(self):
        for body in ({}, {'fictional_only':False}, {'fictional_only':True,'path':'C:/real.pdf'}):
            h=Handler(body)
            with self.assertRaises(ValueError): api.handle_post(h,'/api/fictional-knee/assess')

    def test_model_proposals_are_bound_to_workflow_fixture_hashes(self):
        h=Handler({'fictional_only':True})
        result={'findings':[{'page_no':1,'purpose':'diagnosis','assertion_kind':'clinician_assessment',
                             'quote':'Clinician assessment: Left knee osteoarthritis.',
                             'model_quote':'Left knee osteoarthritis.','quote_context':'expanded-to-exact-source-line'}]}
        with patch.object(api,'SyntheticKneeWorkflow',return_value=Workflow()), patch.object(api,'extract_fictional',return_value=result):
            self.assertTrue(api.handle_post(h,'/api/fictional-knee/assess'))
        finding=h.response['findings'][0]
        self.assertEqual(finding.citation.source_sha256,'a'*64)
        self.assertEqual(finding.citation.page_text_sha256,'b'*64)
        self.assertEqual(h.response['model_execution'],'qwen3:8b-source-extraction')
        self.assertEqual(h.response['extraction_metadata'][0]['model_quote'],'Left knee osteoarthritis.')
        self.assertEqual(h.response['extraction_metadata'][0]['finding_id'],finding.id)
        self.assertEqual(h.response['extraction_metadata'][0]['quote_context'],finding.citation.quote)

    def test_model_failure_does_not_run_fixture_fallback(self):
        h=Handler({'fictional_only':True})
        workflow=Workflow()
        with patch.object(api,'SyntheticKneeWorkflow',return_value=workflow), patch.object(api,'extract_fictional',side_effect=ModelOutputError('invalid')), patch.object(workflow,'run') as run:
            api.handle_post(h,'/api/fictional-knee/assess')
        run.assert_not_called()
        self.assertEqual(h.code,503)

    def test_tampered_fixture_never_reaches_model(self):
        h=Handler({'fictional_only':True})
        workflow=Workflow()
        fixture=workflow.initialize()
        fixture['pages'][0]['text'] += 'extra untrusted text'
        with patch.object(api,'SyntheticKneeWorkflow',return_value=workflow), patch.object(workflow,'initialize',return_value=fixture), patch.object(api,'extract_fictional') as model:
            with self.assertRaises(ValueError): api.handle_post(h,'/api/fictional-knee/assess')
        model.assert_not_called()

    def test_result_uses_run_id_only(self):
        h=Handler(None)
        with patch.object(api,'SyntheticKneeWorkflow',return_value=Workflow()):
            self.assertTrue(api.handle_get(h,'/api/fictional-knee/result',{'run_id':['test-id']}))
        self.assertEqual(h.response['run_id'],'test-id')


if __name__ == '__main__': unittest.main()
