"""Local synthetic fixture integration: provenance, candidate scope, and staleness."""
from dataclasses import replace
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'backend'))
from knee_workflow import BASE, SyntheticKneeWorkflow


class KneeWorkflowTests(unittest.TestCase):
    def setUp(self):
        BASE.mkdir(parents=True, exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(prefix='test-', dir=BASE)
        self.addCleanup(self.temp.cleanup)
        self.workflow = SyntheticKneeWorkflow(self.temp.name)
        self.fixture = self.workflow.initialize()

    def test_real_original_pdf_and_versioned_source_bound_run(self):
        self.assertTrue(self.workflow.pdf.read_bytes().startswith(b'%PDF-'))
        self.assertEqual(len(self.fixture['pages']), 3)
        snapshot = self.workflow.run()
        self.assertEqual(snapshot['proposal_origin'], 'fixed-fixture-proposals')
        self.assertEqual(snapshot['model_execution'], 'not-run')
        self.assertEqual(len(snapshot['verification']), 3)
        self.assertTrue(all(v['mechanical_status']=='source-quote-verified' for v in snapshot['verification']))
        self.assertTrue(all(v['semantic_entailment']=='not-assessed' and v['legal_applicability']=='not-assessed' for v in snapshot['verification']))
        self.assertIn(snapshot['authority']['status'], ('candidate','unresolved'))
        self.assertEqual(snapshot['summary']['nexus'], 'unknown')
        self.assertEqual(snapshot['summary']['claim_history'], 'unknown')
        self.assertEqual(snapshot['summary']['filing_route'], 'unknown')
        self.assertIsNone(snapshot['summary']['approval_prediction'])
        self.assertEqual(self.workflow.get(snapshot['run_id'])['status'], 'fresh')
        self.assertEqual(self.workflow.get(snapshot['run_id'])['version'], 1)

    def test_bad_quote_and_misattribution_not_promoted(self):
        f = self.workflow.fixture_proposals()[1]
        bad = replace(f, assertion_kind='clinician_assessment', citation=replace(f.citation, quote='Clinician assessment: Left knee is service connected.'))
        result = self.workflow.run([bad])
        self.assertEqual(result['proposal_origin'], 'caller-proposals-untrusted')
        self.assertEqual(result['verification'][0]['mechanical_status'], 'rejected')
        self.assertIn('quote-not-found-on-page', result['verification'][0]['errors'])
        self.assertEqual(result['summary']['nexus'], 'unknown')

    def test_model_label_requires_explicit_proposals_and_remains_attested(self):
        with self.assertRaises(ValueError):
            self.workflow.run(model_execution='qwen3:8b-source-extraction')
        with self.assertRaises(ValueError):
            self.workflow.run([], model_execution='unsupported')
        result = self.workflow.run(self.workflow.fixture_proposals(), model_execution='qwen3:8b-source-extraction')
        restored = self.workflow.get(result['run_id'])
        self.assertEqual(restored['model_execution'], 'qwen3:8b-source-extraction')
        self.assertIn('not independently verified', restored['model_execution_provenance'])
        self.assertEqual(restored['verification'][0]['semantic_entailment'], 'not-assessed')

    def test_extraction_metadata_is_source_bound_and_reasoning_not_run(self):
        findings = self.workflow.fixture_proposals()
        f = findings[0]
        meta = [{'finding_id':f.id, 'model_quote':'Left knee osteoarthritis.', 'quote_context':f.citation.quote}]
        result = self.workflow.run(findings, model_execution='qwen3:8b-source-extraction', extraction_metadata=meta)
        restored = self.workflow.get(result['run_id'])
        self.assertEqual(restored['extraction_metadata'], meta)
        self.assertEqual(restored['reasoning_model_execution'], 'not-run')
        self.assertEqual(restored['reasoning_explanation'], 'not-run')
        self.assertEqual(restored['verification'][0]['semantic_entailment'], 'not-assessed')
        with self.assertRaises(ValueError):
            self.workflow.run(findings, extraction_metadata=[dict(meta[0],model_quote='fabricated')])
        with self.assertRaises(ValueError):
            self.workflow.run(findings, extraction_metadata=[dict(meta[0],quote_context='Left knee osteoarthritis.')])
        with self.assertRaises(ValueError):
            self.workflow.run(findings, extraction_metadata=meta+meta)
        with self.assertRaises(ValueError):
            self.workflow.run(findings, extraction_metadata=[dict(meta[0],unexpected='value')])

    def test_changed_original_marks_old_result_stale_and_rejects_new(self):
        result = self.workflow.run()
        with self.workflow.pdf.open('ab') as f:
            f.write(b'changed')
        self.assertEqual(self.workflow.get(result['run_id'])['status'], 'stale')
        with self.assertRaises(ValueError): self.workflow.run()

    def test_changed_authority_and_missing_authority_mark_stale(self):
        result = self.workflow.run()
        with patch('knee_workflow.candidate', return_value={'status':'unresolved','authority':None}):
            current = self.workflow.get(result['run_id'])
        self.assertEqual(current['status'], 'stale')
        self.assertIn('authority-changed-or-unavailable', current['stale_reasons'])

    def test_missing_authority_remains_unresolved_and_no_path_escape(self):
        with patch('knee_workflow.candidate', return_value={'status':'unresolved','authority':None,'missing':['authority']}):
            result = self.workflow.run()
        self.assertEqual(result['authority']['status'], 'unresolved')
        self.assertIsNone(result['dependencies']['authority']['source_sha256'])
        with self.assertRaises(ValueError): SyntheticKneeWorkflow(Path(self.temp.name).parent.parent / 'outside')
        with self.assertRaises(ValueError): self.workflow.get('../fixture-manifest')

if __name__ == '__main__': unittest.main()
