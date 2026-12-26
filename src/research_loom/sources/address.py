"""One key per work, whichever of its addresses was used."""
import re
from urllib.parse import parse_qsl, unquote, urlencode, urlsplit

from ..redact import clean_url

ARXIV = re.compile(r'/(abs|pdf|html)/([\w.-]+/\d{7}|\d{4}\.\d{4,5})(v\d+)?(?:\.pdf)?/?$')


def canonical(url):
    """Return (key, variant). One work's arXiv or DOI addresses share a key."""
    url = clean_url(url.rstrip('.,;:!?*_\'"'))  # the ledger holds cleaned addresses, so compare like with like
    try:
        parts = urlsplit(url)
        port = f':{parts.port}' if parts.port else ''
    except ValueError:  # malformed, for example a port that is not a number
        return url, 'page'
    host = (parts.hostname or '').lower()
    host = host[4:] if host.startswith('www.') else host
    path = unquote(parts.path)
    if host in ('arxiv.org', 'export.arxiv.org'):
        found = ARXIV.match(path)
        if found:
            return f'arxiv:{found[2]}', found[1]
    if host == 'pubmed.ncbi.nlm.nih.gov' and re.fullmatch(r'/\d+/?', path):
        return f'pmid:{path.strip("/")}', 'page'
    found = re.search(r'/articles/(PMC\d+)', path, re.I) if host in ('pmc.ncbi.nlm.nih.gov', 'ncbi.nlm.nih.gov') else None
    if found:
        return f'pmc:{found[1].lower()}', 'page'
    found = re.search(r'10\.\d{4,9}/[^\s?#]+', path)
    if found and not host.startswith('api.'):
        doi = re.sub(r'(?:/(?:full|pdf|abstract|epdf)|\.pdf)?/?$', '', found[0]).lower()
        return f'doi:{doi}', 'doi' if host in ('doi.org', 'dx.doi.org') else 'page'
    query = urlencode(sorted((k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True)
                             if not re.match(r'utm_|fbclid|gclid|ref$', k)))
    return f'{host}{port}{path.rstrip("/")}' + (f'?{query}' if query else ''), 'page'


def version(url):
    """The arXiv version an address names, or an empty string."""
    found = re.search(r'arxiv\.org/\w+/[^?#]*?\d(v\d+)(?:\.pdf)?/?(?:[?#]|$)', url)
    return found[1] if found else ''


def is_record_page(url):
    """Pages that describe a paper without holding it."""
    key, variant = canonical(url)
    return key.startswith('pmid:') or (key.startswith('arxiv:') and variant == 'abs')


def is_work(key):
    """A paper with an identity of its own, wherever it is hosted."""
    return key.startswith(('arxiv:', 'doi:', 'pmid:', 'pmc:'))
