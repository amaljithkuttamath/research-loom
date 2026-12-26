"""What the registries say about a cited paper: retracted, under a concern, or nothing recorded.

Crossref carries the publishers' own notices and Retraction Watch's. Europe PMC turns PubMed numbers into DOIs.
A failed lookup is never reported as "not retracted".
"""
import datetime
import json
import re
import threading
from urllib.parse import quote

CROSSREF = 'https://api.crossref.org/works/'
EUROPEPMC = 'https://www.ebi.ac.uk/europepmc/webservices/rest/search?format=json&resultType=core&query='
RETRACTED = {'retraction', 'withdrawal', 'removal'}
CONCERN = {'expression_of_concern', 'partial_retraction'}
FRESH = datetime.timedelta(days=30)
ONE = threading.Lock()  # Crossref answers one request at a time from callers it does not know


def doi_of(key, identity):
    """The paper's DOI, or '' for ordinary pages and arXiv's own numbers, which Crossref does not hold."""
    doi = key[4:] if key.startswith('doi:') else re.sub(r'(?i)^(?:https?://(?:dx\.)?doi\.org/|doi:\s*)', '', identity.get('citation_doi', '')).strip()
    return '' if not re.match(r'10\.\d{4,9}/\S', doi) or doi.lower().startswith('10.48550/') else doi


def look_up(key, identity, net):
    """{state, notices, reason, checked_at}. States: retracted, concern, none_recorded, could_not_check, not_applicable."""
    doi, notices, failed = doi_of(key, identity), [], ''
    scheme, _, name = key.partition(':')
    if scheme in ('pmid', 'pmc'):
        record, failed = _europepmc(f'EXT_ID:{name} AND SRC:MED' if scheme == 'pmid' else f'PMCID:{name.upper()}', net)
        if record:
            doi = doi or record.get('doi') or ''
            notices += _pubmed(record)
    if not doi and not notices and not failed:
        return _answer('not_applicable')
    known = False
    if doi:
        with ONE:
            reply = net.get(CROSSREF + quote(doi, safe='/'), robots=False)
        work = _json(reply.body).get('message') if not reply.reason else None
        if isinstance(work, dict):
            known = True
            notices += _crossref(work)
        else:
            failed = 'not_in_crossref' if reply.status == 404 else reply.reason or 'fetch_failed'
    return _answer(judge(notices) or ('none_recorded' if known else 'could_not_check'), notices, '' if known else failed)


def judge(notices):
    """A later reinstatement cancels a retraction. A correction alone changes nothing."""
    state = ''
    for notice in sorted(notices, key=lambda n: n['date'] or '0'):
        if notice['type'] in RETRACTED:
            state = 'retracted'
        elif notice['type'] == 'reinstatement':
            state = ''
        elif notice['type'] in CONCERN and state != 'retracted':
            state = 'concern'
    return state


def stale(found, today=None):
    if not found or found['state'] == 'could_not_check' and found.get('reason') != 'not_in_crossref':
        return True
    return (today or datetime.datetime.now(datetime.timezone.utc)) - datetime.datetime.fromisoformat(found['checked_at']) > FRESH


def _answer(state, notices=(), reason=''):
    return {'state': state, 'notices': list(notices), 'reason': reason if state == 'could_not_check' else '',
            'checked_at': datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds')}


def _crossref(work):
    out = []
    for update in work.get('updated-by') or []:
        parts = ((update.get('updated') or {}).get('date-parts') or [[]])[0]
        out.append({'type': str(update.get('type', '')).lower().replace(' ', '_').replace('-', '_'), 'date': '-'.join(f'{p:02d}' for p in parts if p),
                    'address': 'https://doi.org/' + update['DOI'] if update.get('DOI') else '', 'source': update.get('source', '')})
    title = (work.get('title') or [''])[0]
    if re.match(r'(?i)\W*(?:retracted|withdrawn)\b(?: article)?\s*[:\]]', title) and not any(n['type'] in RETRACTED | {'reinstatement'} for n in out):
        out.append({'type': 'retraction', 'date': '', 'address': '', 'source': 'title'})
    return out


def _pubmed(record):
    kinds = (record.get('pubTypeList') or {}).get('pubType') or []
    out = [{'type': 'retraction', 'date': '', 'address': '', 'source': 'pubmed'}] if 'Retracted Publication' in kinds else []
    for link in (record.get('commentCorrectionList') or {}).get('commentCorrection') or []:
        if link.get('type', '').lower() == 'expression of concern in':
            address = f"https://pubmed.ncbi.nlm.nih.gov/{link['id']}/" if link.get('id') else ''
            out.append({'type': 'expression_of_concern', 'date': '', 'address': address, 'source': 'pubmed'})
    return out


def _europepmc(query, net):
    reply = net.get(EUROPEPMC + quote(query), robots=False)
    if reply.reason:
        return None, reply.reason
    found = (_json(reply.body).get('resultList') or {}).get('result') or []
    return (found[0], '') if found else (None, 'no_record')


def _json(body):
    try:
        value = json.loads(body)
        return value if isinstance(value, dict) else {}
    except ValueError:
        return {}
