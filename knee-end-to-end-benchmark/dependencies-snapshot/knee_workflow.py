"""Isolated fictional left-knee workflow; never accepts user PDF paths or real records.

No model is invoked. Mechanically checked quotes remain clinically and legally
unverified. This is a bounded callable scaffold, not an adjudication engine.
"""
from __future__ import annotations
from dataclasses import asdict
from datetime import datetime, timezone
import json
from pathlib import Path
import re
from threading import RLock
from uuid import uuid4

import fitz
from finding_contract import (Citation, Finding, Proposition, SourceDocument,
                              pdf_page_text, sha256, summarize_packet, verify_finding)
from rule_applicability import candidate, load_reference_library

BASE = Path(__file__).resolve().parents[2] / 'knee-workflow-data'
LOCK = RLock()
DOCUMENT_ID = 'fictional-left-knee-original'
LINES = (
    'Clinician assessment: Left knee osteoarthritis.',
    'Recorded history: Left knee injury in service in 2014.',
    'Patient reports: Left knee pain limits standing in 2026.',
)
PROPOSITIONS = (
    Proposition('diagnosis', 'What left knee diagnosis is recorded?', 'left-knee', 'left', 'diagnosis'),
    Proposition('service-event', 'What 2014 left knee injury is reported?', 'left-knee', 'left', 'service_event'),
    Proposition('standing', 'What left knee standing limit was reported in 2026?', 'left-knee', 'left', 'functional_effect'),
)
KINDS = ('clinician_assessment', 'reported_history', 'patient_report')
SCOPE = {'condition':'left knee', 'theory':None, 'proposition':'service-event',
         'claim_history':None, 'effective_date':None}


def _policy_files():
    folder = Path(__file__).resolve().parent
    names = ('knee_workflow.py','finding_contract.py','rule_applicability.py',
             'knee_model_adapter.py','knee_http_adapter.py')
    return {name:sha256((folder/name).read_bytes()) for name in names}


# Record policy files loaded for this process. A file changed while this server is
# running makes both previously saved and newly created results stale on read.
LOADED_POLICY_FILES = _policy_files()


def _policy_dependency(files):
    payload = {'scope':SCOPE, 'propositions':[asdict(p) for p in PROPOSITIONS],
               'lines':LINES, 'assertion_kinds':KINDS, 'document_id':DOCUMENT_ID,
               'files':files}
    return sha256(json.dumps(payload,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode('utf-8'))


def _atomic_json(path: Path, data: dict) -> None:
    temp = path.with_name(path.name + '.' + uuid4().hex + '.tmp')
    temp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')
    temp.replace(path)


def _authority_dependency(result: dict) -> dict:
    a = result.get('authority') or {}
    return {'section_id':'cfr-3.303', 'source_sha256':a.get('source_sha256'),
            'text_sha256':a.get('text_sha256'), 'edition':a.get('edition')}


class SyntheticKneeWorkflow:
    def __init__(self, data_dir=None):
        base = BASE.resolve()
        target = Path(data_dir).resolve() if data_dir is not None else base
        if target != base and base not in target.parents:
            raise ValueError('Synthetic workflow data must remain inside the isolated work directory.')
        self.root = target
        self.pdf = target / 'fictional-left-knee.pdf'
        self.manifest = target / 'fixture-manifest.json'
        self.runs = target / 'runs'

    def initialize(self):
        """Create the known fictional PDF once; never overwrite an existing fixture."""
        with LOCK:
            self.runs.mkdir(parents=True, exist_ok=True)
            if self.pdf.exists() != self.manifest.exists():
                raise ValueError('Incomplete fixture; refusing to replace existing files.')
            if not self.pdf.exists():
                doc = fitz.open()
                for line in LINES:
                    p = doc.new_page()
                    p.insert_text((50, 48), 'FICTIONAL TEST RECORD - SYNTHETIC ONLY')
                    p.insert_text((50, 75), line)
                data = doc.tobytes()
                doc.close()
                self.pdf.write_bytes(data)
                _atomic_json(self.manifest, {'document_id':DOCUMENT_ID, 'source_sha256':sha256(data)})
            return self.fixture()

    def fixture(self):
        """Return only the predefined synthetic fixture and its source-bound text."""
        meta = json.loads(self.manifest.read_text(encoding='utf-8'))
        raw = self.pdf.read_bytes()
        if meta.get('document_id') != DOCUMENT_ID or sha256(raw) != meta.get('source_sha256'):
            raise ValueError('Synthetic original differs from the pinned fixture; source is stale.')
        pages = []
        for i, expected in enumerate(LINES, 1):
            text = pdf_page_text(raw, i)
            if 'FICTIONAL TEST RECORD - SYNTHETIC ONLY' not in text or expected not in text:
                raise ValueError('The source is not the expected synthetic fixture.')
            pages.append({'page_no':i, 'text':text, 'page_text_sha256':sha256(text.encode('utf-8'))})
        return {'document_id':DOCUMENT_ID, 'source_sha256':sha256(raw), 'pages':pages}

    def fixture_proposals(self):
        """Fixed test inputs only; never label these as model-produced or validated reasoning."""
        fixture = self.fixture()
        findings = []
        for i, (line, prop, kind) in enumerate(zip(LINES, PROPOSITIONS, KINDS), 1):
            p = fixture['pages'][i-1]
            c = Citation(DOCUMENT_ID, fixture['source_sha256'], 'pdf-page', i, p['page_text_sha256'], line)
            findings.append(Finding('fixture-finding-'+str(i), prop.id, 'left-knee', 'left', kind, c))
        return findings

    def run(self, proposals=None, *, model_execution='not-run', extraction_metadata=None):
        """Validate Finding proposals and candidate authority; no model calls or adjudication."""
        if model_execution not in ('not-run', 'qwen3:8b-source-extraction'):
            raise ValueError('Unsupported model execution label.')
        if model_execution != 'not-run' and proposals is None:
            raise ValueError('Model execution label requires explicit proposals.')
        with LOCK:
            self.initialize()
            source_bytes = self.pdf.read_bytes()
            source = SourceDocument(DOCUMENT_ID, source_bytes)
            mode = 'fixed-fixture-proposals' if proposals is None else 'caller-proposals-untrusted'
            proposals = self.fixture_proposals() if proposals is None else proposals
            if not isinstance(proposals, (list, tuple)) or len(proposals)>100 or any(not isinstance(f, Finding) for f in proposals):
                raise ValueError('Expected at most 100 typed Finding proposals.')
            if len({f.id for f in proposals}) != len(proposals):
                raise ValueError('Finding IDs must be unique.')
            props = {p.id:p for p in PROPOSITIONS}
            verification = []
            for f in proposals:
                prop = props.get(f.proposition_id)
                if prop is None:
                    verification.append({'finding_id':f.id,'mechanical_status':'rejected','errors':['unknown-proposition'],
                        'semantic_entailment':'not-assessed','clinical_validation':'not-assessed',
                        'legal_applicability':'not-assessed','credibility':'not-assessed','probative_strength':'not-assessed'})
                else:
                    verification.append(asdict(verify_finding(f, prop, source)))
            # Preserve exact model quote separately from source-expanded context.
            # These are caller-attested extraction traces, not proof of model execution.
            metadata = [] if extraction_metadata is None else extraction_metadata
            if not isinstance(metadata, list) or len(metadata) > len(proposals):
                raise ValueError('Invalid extraction metadata collection.')
            finding_by_id = {f.id:f for f in proposals}
            verified_by_id = {v['finding_id']:v for v in verification}
            seen_metadata = set()
            for m in metadata:
                if not isinstance(m, dict) or set(m) != {'finding_id','model_quote','quote_context'}:
                    raise ValueError('Extraction metadata must contain finding_id, model_quote and quote_context only.')
                ident, quote, context = m['finding_id'], m['model_quote'], m['quote_context']
                if (not isinstance(ident, str) or ident in seen_metadata or ident not in finding_by_id
                    or not isinstance(quote, str) or not quote.strip() or len(quote)>500
                    or not isinstance(context, str) or len(context)>1000):
                    raise ValueError('Invalid or duplicate extraction metadata.')
                f = finding_by_id[ident]
                if verified_by_id[ident]['mechanical_status'] != 'source-quote-verified':
                    raise ValueError('Extraction metadata must refer to a source-verified finding.')
                text = pdf_page_text(source_bytes, f.citation.page_no)
                lines = [line.strip() for line in text.splitlines() if quote in line]
                if (context != f.citation.quote or len(lines) != 1 or lines[0] != context
                    or text.count(quote) != 1 or quote not in context):
                    raise ValueError('Model quote must uniquely match its exact source line and finding context.')
                seen_metadata.add(ident)
            result = candidate(load_reference_library(), 'cfr-3.303', SCOPE)
            # Summaries use only actual verification results, not any model assertion.
            from finding_contract import Verification
            vs = [Verification(**{**v, 'errors':tuple(v['errors'])}) for v in verification]
            run_id = str(uuid4())
            snapshot = {'run_id':run_id,'version':1,'status':'fresh','created_at':datetime.now(timezone.utc).isoformat(),
                'fictional_only':True,'proposal_origin':mode,'model_execution':model_execution,
                'model_execution_provenance':'caller-attested; model invocation is not independently verified' if model_execution!='not-run' else 'no model invocation claimed',
                'reasoning_model_execution':'not-run', 'reasoning_explanation':'not-run',
                'extraction_metadata':metadata, 'extraction_metadata_provenance':'caller-attested; checked against original source text',
                'propositions':[asdict(p) for p in PROPOSITIONS], 'findings':[asdict(f) for f in proposals],
                'verification':verification,'authority':result,'summary':summarize_packet(vs),
                'dependencies':{'document_id':DOCUMENT_ID,'source_sha256':sha256(source_bytes),
                    'authority':_authority_dependency(result), 'policy_sha256':_policy_dependency(LOADED_POLICY_FILES)}}
            _atomic_json(self.runs / (run_id+'.json'), snapshot)
            return self.get(run_id)

    def get(self, run_id):
        """Recompute dependency state on read; never silently serve a stale result as fresh."""
        if not isinstance(run_id, str) or not re.fullmatch(r'[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}', run_id):
            raise ValueError('Invalid run ID.')
        snapshot = json.loads((self.runs / (run_id+'.json')).read_text(encoding='utf-8'))
        reasons = []
        try:
            current = self.fixture()
            if current['source_sha256'] != snapshot['dependencies']['source_sha256']:
                reasons.append('source-changed')
        except (OSError, ValueError, KeyError):
            reasons.append('source-changed-or-unavailable')
        try:
            now = candidate(load_reference_library(), 'cfr-3.303', SCOPE)
            authority_changed = _authority_dependency(now) != snapshot['dependencies']['authority']
        except (OSError, ValueError, KeyError, TypeError):
            authority_changed = True
        if authority_changed:
            reasons.append('authority-changed-or-unavailable')
        try:
            policy_changed = _policy_dependency(_policy_files()) != snapshot.get('dependencies',{}).get('policy_sha256')
        except (OSError, ValueError, TypeError):
            policy_changed = True
        if policy_changed:
            reasons.append('policy-changed-or-unavailable')
        snapshot['status'] = 'stale' if reasons else 'fresh'
        snapshot['stale_reasons'] = reasons
        return snapshot
