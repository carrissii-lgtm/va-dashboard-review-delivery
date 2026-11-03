"""Bounded, synthetic-only source finding verification; no models or adjudication.

Caller provides original PDF bytes and the expected source-bound finding. This
module verifies mechanical provenance, not clinical truth or legal applicability.
"""
from __future__ import annotations
from dataclasses import dataclass
import hashlib
import re
from typing import Literal

import fitz

SHA256 = re.compile(r'^[0-9a-f]{64}$')
SIDE = re.compile(r'\b(left|right)\b', re.I)


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


@dataclass(frozen=True)
class Proposition:
    id: str
    question: str
    condition_id: str
    laterality: Literal['left', 'right']
    purpose: Literal['diagnosis', 'service_event', 'functional_effect', 'nexus']


@dataclass(frozen=True)
class Citation:
    document_id: str
    source_sha256: str
    locator_type: Literal['pdf-page']
    page_no: int
    page_text_sha256: str
    quote: str


@dataclass(frozen=True)
class Finding:
    id: str
    proposition_id: str
    condition_id: str
    laterality: Literal['left', 'right']
    assertion_kind: Literal['clinician_assessment', 'reported_history', 'patient_report']
    citation: Citation


@dataclass(frozen=True)
class SourceDocument:
    id: str
    original_pdf: bytes


@dataclass(frozen=True)
class Verification:
    finding_id: str
    mechanical_status: Literal['source-quote-verified', 'rejected']
    errors: tuple[str, ...]
    # Quote verification never establishes these substantive judgments.
    semantic_entailment: str = 'not-assessed'
    clinical_validation: str = 'not-assessed'
    legal_applicability: str = 'not-assessed'
    credibility: str = 'not-assessed'
    probative_strength: str = 'not-assessed'


def pdf_page_text(original_pdf: bytes, page_no: int) -> str:
    if type(page_no) is not int or page_no < 1:
        raise ValueError('Physical PDF page number must be a positive integer.')
    with fitz.open(stream=original_pdf, filetype='pdf') as pdf:
        if page_no > len(pdf):
            raise ValueError('Physical PDF page is outside the original.')
        return pdf[page_no - 1].get_text('text')


def verify_finding(finding: Finding, proposition: Proposition, source: SourceDocument) -> Verification:
    """Fail closed on mismatches; only mechanically verified source is labeled so."""
    c = finding.citation
    errors = []
    if not finding.id or not proposition.id or finding.proposition_id != proposition.id:
        errors.append('proposition-mismatch')
    if finding.condition_id != proposition.condition_id or finding.laterality != proposition.laterality:
        errors.append('condition-or-laterality-mismatch')
    if c.document_id != source.id or not source.id:
        errors.append('document-id-mismatch')
    if not SHA256.fullmatch(c.source_sha256) or sha256(source.original_pdf) != c.source_sha256:
        errors.append('source-hash-mismatch')
    if c.locator_type != 'pdf-page':
        errors.append('unsupported-locator')
    try:
        text = pdf_page_text(source.original_pdf, c.page_no)
    except (ValueError, RuntimeError, TypeError):
        text = ''
        errors.append('invalid-original-page')
    if not SHA256.fullmatch(c.page_text_sha256) or sha256(text.encode('utf-8')) != c.page_text_sha256:
        errors.append('page-text-hash-mismatch')
    if not c.quote or c.quote not in text:
        errors.append('quote-not-found-on-page')
    # This bounded guard only recognizes explicit side mentions. It does not
    # attempt to resolve laterality from a surrounding note or infer semantics.
    sides = {side.lower() for side in SIDE.findall(c.quote)}
    if proposition.laterality not in sides or len(sides) != 1:
        errors.append('quote-laterality-unresolved-or-mismatched')
    # Attribution relies on an explicit quote marker; unknown is not promoted.
    markers = {
        'clinician_assessment': r'^Clinician assessment:',
        'reported_history': r'^Recorded history:',
        'patient_report': r'^Patient reports:',
    }
    pattern = markers.get(finding.assertion_kind)
    if not pattern or not re.search(pattern, c.quote.strip(), re.I):
        errors.append('attribution-unverified')
    return Verification(finding.id, 'rejected' if errors else 'source-quote-verified', tuple(errors))


def evaluate_authority_reference(reference: dict | None) -> dict:
    """Safe placeholder until the separate applicability contract is integrated."""
    return {'status': 'unresolved', 'reason': 'Authority applicability and independent legal verification are not integrated.'}


def summarize_packet(verifications: list[Verification]) -> dict:
    """Report scope only: no negative nexus inference or route selection."""
    return {
        'source_quote_verified_ids': [v.finding_id for v in verifications if v.mechanical_status == 'source-quote-verified'],
        'rejected_ids': [v.finding_id for v in verifications if v.mechanical_status == 'rejected'],
        'nexus': 'unknown',
        'claim_history': 'unknown',
        'filing_route': 'unknown',
        'probative_strength': 'not-assessed',
        'approval_prediction': None,
        'coverage': 'supplied-synthetic-packet-only',
    }

