"""Source-bound applicability contract, isolated from the running application.

This module does not determine entitlement, select a filing route, authenticate a
reviewer, or establish legal applicability by keyword. ``applicable-verified``
is reserved for future independent verification and is never emitted here.
Only pass the integrity-filtered library returned by load_reference_library().
"""
from __future__ import annotations

from datetime import date
import re
from research_ext import _library

SCOPE_FIELDS = ('condition', 'theory', 'proposition', 'claim_history', 'effective_date')


def load_reference_library(directory=None):
    """Use the existing cache integrity checks; never fetch law from the network."""
    return _library(directory)


def _nonempty(value):
    return isinstance(value, str) and bool(value.strip())


def _entry(library, section_id):
    items = [x for x in library.get('sections', []) if x.get('id') == section_id]
    if len(items) != 1:
        return None
    item = items[0]
    source = next((x for x in library.get('sources', []) if x.get('id') == item.get('source_id') and x.get('status') == 'loaded'), None)
    return (item, source) if source else None


def candidate(library, section_id, scope):
    """A retrieved source is a candidate only, regardless of keyword similarity."""
    scope = {k:scope.get(k) for k in SCOPE_FIELDS} if isinstance(scope, dict) else {k:None for k in SCOPE_FIELDS}
    found = _entry(library, section_id)
    authority = None
    if found:
        item, source = found
        authority = {'section_id':item['id'], 'source_id':item['source_id'],
                     'section':item.get('section'), 'title':item.get('title'),
                     'edition':item.get('edition'), 'snapshot_url':item.get('snapshot_url'),
                     'source_sha256':source.get('sha256'), 'text_sha256':item.get('text_sha256'),
                     'source_kind':item.get('kind'), 'version_status':'not assessed'}
    return {'status':'candidate' if found else 'unresolved', 'scope':scope,
            'authority':authority, 'missing':[] if found else ['authority'],
            'verification':'retrieved only; applicability and governing version not checked',
            'entitlement':None, 'filing_route':None}


def assess(library, proposed, review):
    """Record a source-checked comparison attested by a reviewer, not an adjudication.

    Required scope fields are a completeness policy of this contract, not a list
    of statutory entitlement elements. Source locators and reviewer identity are
    supplied assertions; callers must independently authenticate and verify them.
    """
    scope = proposed.get('scope', {}) if isinstance(proposed, dict) else {}
    if not isinstance(scope, dict):
        scope = {}
    authority = proposed.get('authority') if isinstance(proposed, dict) else None
    base = candidate(library, authority.get('section_id') if isinstance(authority, dict) else '', scope)
    missing = list(base['missing'])
    for key in SCOPE_FIELDS:
        if not _nonempty(scope.get(key)):
            missing.append(key)
    if _nonempty(scope.get('effective_date')):
        try:
            date.fromisoformat(scope['effective_date'])
        except ValueError:
            missing.append('effective_date')
    found = _entry(library, authority.get('section_id')) if isinstance(authority, dict) else None
    review = review if isinstance(review, dict) else {}
    if not review:
        missing.append('review')
    if found:
        item, source = found
        if authority != base['authority']:
            missing.append('authority_provenance')
        if review:
            if review.get('source_id') != item['source_id'] or review.get('section_id') != item['id']:
                missing.append('authority')
            pinpoint = review.get('pinpoint','')
            match = re.fullmatch(re.escape(str(item.get('section') or '')) + r'\(([a-z0-9]+)\)', pinpoint) if isinstance(pinpoint,str) else None
            paragraph = next((p for p in item.get('paragraphs',[]) if match and p.startswith('('+match.group(1)+')')), None)
            if not paragraph or not _nonempty(review.get('excerpt')) or review['excerpt'] not in paragraph:
                missing.append('exact_passage')
            if (not _nonempty(item.get('edition')) or review.get('version') != item['edition']
                or review.get('governing_version_checked') is not True or not _nonempty(review.get('version_basis'))):
                missing.append('governing_version')
            sources = review.get('scope_sources')
            if (not isinstance(sources,dict) or any(not isinstance(sources.get(k),list) or not sources[k]
                or any(not _nonempty(ref) for ref in sources[k]) for k in SCOPE_FIELDS)):
                missing.append('scope_provenance')
            if review.get('scope_compared') is not True or not _nonempty(review.get('reviewer')) or not _nonempty(review.get('explanation')):
                missing.append('review')
    missing = list(dict.fromkeys(missing))
    if missing:
        base.update(status='unresolved',missing=missing,verification='not verified; missing facts, authority, version, or review')
        return base
    base.update(status='unresolved',missing=['independent_review'],
                verification='comparison attested; independent verification not implemented',
                review={k:review[k] for k in ('reviewer','source_id','section_id','pinpoint','excerpt','version',
                    'version_basis','governing_version_checked','scope_compared','scope_sources','explanation')})
    base['authority']['version_status'] = 'reviewer-attested; not independently checked'
    return base
