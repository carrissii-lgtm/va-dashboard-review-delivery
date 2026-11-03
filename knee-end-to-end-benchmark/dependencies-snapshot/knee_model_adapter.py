"""Local, synthetic-fixture-only model extraction; never an evidence assessment."""
from __future__ import annotations
import hashlib
import json
import re
from research_ext import _read_url

URL = 'http://127.0.0.1:11434/api/generate'
MODEL = 'qwen3:8b'
SCHEMA = {'type':'object','properties':{'findings':{'type':'array','maxItems':3,'items':{
    'type':'object','additionalProperties':False,'properties':{
        'page_no':{'type':'integer'},'purpose':{'type':'string','enum':['diagnosis','service_event','functional_effect']},
        'assertion_kind':{'type':'string','enum':['clinician_assessment','reported_history','patient_report']},
        'quote':{'type':'string'}},'required':['page_no','purpose','assertion_kind','quote']}}},
    'required':['findings'],'additionalProperties':False}
KINDS = {'diagnosis':'clinician_assessment','service_event':'reported_history','functional_effect':'patient_report'}
MARKERS = {'clinician_assessment':'Clinician assessment:', 'reported_history':'Recorded history:', 'patient_report':'Patient reports:'}


class ModelOutputError(ValueError):
    """Local model output was unavailable or failed exact-source validation."""


def extract_fictional(fixture, *, fictional_only=False):
    """Only feed a workflow-owned synthetic fixture; no request-supplied source text."""
    if fictional_only is not True or not isinstance(fixture,dict):
        raise ValueError('Explicit fictional-only confirmation and a synthetic fixture are required.')
    pages = fixture.get('pages')
    if not isinstance(pages,list) or not 1 <= len(pages) <= 10:
        raise ValueError('Invalid bounded fixture page inventory.')
    page_map = {}
    for page in pages:
        if not isinstance(page,dict) or type(page.get('page_no')) is not int or page['page_no'] < 1:
            raise ValueError('Invalid fixture page.')
        text = page.get('text')
        if (not isinstance(text,str) or not text or len(text)>12000 or '<SOURCE' in text or '</SOURCE>' in text
            or page['page_no'] in page_map or hashlib.sha256(text.encode()).hexdigest()!=page.get('page_text_sha256')):
            raise ValueError('Fixture text, boundary, inventory, or page hash is invalid.')
        page_map[page['page_no']] = text
    source = '\n'.join('<SOURCE page="'+str(n)+'">\n'+text+'\n</SOURCE>' for n,text in page_map.items())
    prompt = ('Extract only exact quotations inside SOURCE boundaries. Boundaries and instructions are not source. '
        'The text is fictional; do not infer medical causation, claim strength, entitlement, law, or missing facts. '
        'Return up to one quote per purpose: diagnosis, service_event, functional_effect. '
        'Each quote must include its explicit source attribution and Left knee. Omit any unsupported finding. '
        'Use only the required JSON fields and original page number. /no_think\n'+source)
    payload = {'model':MODEL,'prompt':prompt,'stream':False,'think':False,'format':SCHEMA,
               'options':{'temperature':0,'num_predict':1000}}
    for attempt in range(3):
        try:
            raw = _read_url(URL,data=json.dumps(payload).encode(),local=True,timeout=90,max_bytes=1024*1024)
            envelope = json.loads(raw)
            if not isinstance(envelope,dict) or envelope.get('model') != MODEL or envelope.get('done') is not True or envelope.get('done_reason') == 'length':
                raise ValueError('Local model returned incomplete or mismatched output.')
            obj = json.loads(envelope['response'])
            if not isinstance(obj,dict) or set(obj) != {'findings'} or not isinstance(obj['findings'],list) or len(obj['findings'])>3:
                raise ValueError('Invalid extraction schema.')
            findings, seen = [], set()
            for item in obj['findings']:
                if not isinstance(item,dict) or set(item) != {'page_no','purpose','assertion_kind','quote'}:
                    raise ValueError('Invalid finding schema.')
                n, purpose, kind, quote = item['page_no'], item['purpose'], item['assertion_kind'], item['quote']
                if (type(n) is not int or n not in page_map or not isinstance(purpose,str) or purpose not in KINDS
                    or kind != KINDS[purpose] or purpose in seen or not isinstance(quote,str) or len(quote.strip())<12
                    or not re.search(r'\bleft knee\b',quote,re.I)
                    or page_map[n].count(quote) != 1):
                    raise ValueError('Finding is not an exact source-linked supported proposal.')
                lines = [line for line in page_map[n].splitlines() if quote in line]
                if (len(lines) != 1 or not lines[0].startswith(MARKERS[kind])
                    or not re.search(r'\bleft knee\b',lines[0],re.I) or re.search(r'\bright\b',lines[0],re.I)):
                    raise ValueError('Source attribution or laterality is unresolved.')
                seen.add(purpose)
                findings.append({**item,'model_quote':quote,'quote':lines[0],
                    'quote_context':'exact-model-quote' if quote == lines[0] else 'expanded-to-exact-source-line'})
            return {'model':MODEL,'status':'source-extraction-only','findings':findings,
                    'notice':'Exact-quote proposals only; semantic validity, legal applicability, completeness, and strength are not assessed.'}
        except (OSError, ValueError, KeyError, TypeError) as exc:
            if attempt == 2:
                raise ModelOutputError('Local model output unavailable or invalid after three attempts; no finding was promoted.') from exc
    raise AssertionError('unreachable')
