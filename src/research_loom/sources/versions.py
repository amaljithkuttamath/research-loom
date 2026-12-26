"""Open copies of the same work: the other arXiv format, Europe PMC, and the open PDFs OpenAlex knows of."""
import json
import re
from urllib.parse import quote, unquote, urlsplit

from . import html
from .address import ARXIV
from .load import Copy, finish, from_response

OPENALEX = 'https://api.openalex.org/works/doi:'
BASE = 'https://www.ebi.ac.uk/europepmc/webservices/rest/'


def linked(cited, net):
    """PDFs a cover page points to: one hop, nearest first. A declared one is the paper itself; another may be anything."""
    for address, declared in cited.identity.get('pdfs', []):
        copy = from_response(net.get(address), route='linked_pdf')
        if copy.parts and copy.parts[0].kind == 'page':  # anything but a PDF ends the hop
            copy.address, copy.fetch['declared'] = address, declared
            yield copy


def copies(address, key, net):
    whole = False
    for copy in _known(address, key, net):
        whole = whole or copy.complete
        yield copy
    if key.startswith('doi:') and not whole:
        yield from _open(key[4:], address, net)


def _open(doi, address, net):
    """Open PDFs of one paper elsewhere, three at most. No key and no contact address is sent."""
    try:
        places = json.loads(net.get(OPENALEX + quote(doi, safe='/'), robots=False).body).get('locations') or []
    except (ValueError, AttributeError):
        return
    links = [p['pdf_url'] for p in places if p.get('is_oa') and p.get('pdf_url') and p['pdf_url'] != address]
    for link in list(dict.fromkeys(links))[:3]:
        copy = from_response(net.get(link), route='same_work')
        if copy.parts and copy.parts[0].kind == 'page':
            yield copy
            if copy.complete:
                return


def _known(address, key, net):
    """Yield further copies, nearest first. Each is labelled as a copy of the same work, not as the cited page."""
    parts = urlsplit(address)
    if key.startswith('arxiv:'):
        found = ARXIV.match(unquote(parts.path))
        for form in ('pdf', 'abs'):
            if found and form != found[1]:
                yield from_response(net.get(f'https://arxiv.org/{form}/{found[2]}{found[3] or ""}'), route='same_work')
        return
    scheme, _, name = key.partition(':')
    query = {'doi': f'DOI:"{name}"', 'pmc': f'PMCID:{name.upper()}', 'pmid': f'EXT_ID:{name} AND SRC:MED'}.get(scheme)
    if not query:
        return
    reply = net.get(f'{BASE}search?format=json&resultType=core&query={quote(query)}', robots=False)
    try:
        record = json.loads(reply.body)['resultList']['result'][0]
    except (ValueError, KeyError, IndexError, TypeError):
        return
    if record.get('pmcid') and record.get('isOpenAccess') == 'Y':
        reply = net.get(f'{BASE}{record["pmcid"]}/fullTextXML', robots=False)
        full = from_response(reply, route='same_work')
        for part in full.parts:
            if not re.search(rb'<body[\s>]', reply.body):  # scanned papers have only a title and an abstract here
                part.level, part.reason = 'partial', 'abstract_only'
            elif part.reason in ('script_built', 'landing', 'linked_document_not_read'):
                part.level, part.reason = 'full', ''
        full.title = re.sub('<[^>]+>', '', record.get('title', ''))
        yield full
    if record.get('abstractText'):
        text = html.read(f"<p>{record.get('title', '')}</p><p>{record['abstractText']}</p>").text
        copy = Copy(f'https://europepmc.org/article/{record.get("source", "MED")}/{record.get("id", "")}', key, route='same_work')
        copy.title = re.sub('<[^>]+>', '', record.get('title', ''))
        yield finish(copy, [('document', '', text, 'partial', 'abstract_only')])
