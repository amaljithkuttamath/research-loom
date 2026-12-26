"""Open copies of the same work: the other arXiv format, and Europe PMC."""
import json
import re
from urllib.parse import quote, unquote, urlsplit

from . import html
from .address import ARXIV
from .load import Copy, finish, from_response

BASE = 'https://www.ebi.ac.uk/europepmc/webservices/rest/'


def copies(address, key, net):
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
