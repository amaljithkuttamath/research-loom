"""Best-effort secret removal, applied before anything is hashed or written."""
import re
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

MASK = '[redacted]'
PATTERNS = [re.compile(p, f) for p, f in (
    (r'-----BEGIN [A-Z ]*PRIVATE KEY-----.*?(?:-----END [A-Z ]*PRIVATE KEY-----|\Z)', re.S),
    (r'\b(?:sk|rk|pk)[-_][A-Za-z0-9_-]{16,}', 0),
    (r'\bgh[pousr]_[A-Za-z0-9]{20,}|\bgithub_pat_[A-Za-z0-9_]{20,}', 0),
    (r'\b(?:AKIA|ASIA)[A-Z0-9]{16}\b|\bAIza[A-Za-z0-9_-]{30,}|\bhf_[A-Za-z0-9]{20,}|\bxox[a-z]-[A-Za-z0-9-]{10,}', 0),
    (r'\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}', 0),
    (r'(?i)\bbearer\s+[A-Za-z0-9._~+/=-]{12,}', 0),
)]
ASSIGNED = re.compile(r'''(?i)(?<![\w-])([\w-]{0,40}(?:api[_-]?key|secret|token|passw(?:or)?d)["']?\s*[:=]\s*["']?)([^\s"'&,;]{8,})''')
# Whole words only: author=, keyword= and design= identify a page and must stay distinct.
PARAM = re.compile(r'(?i)(?:^|[-_.])(?:\w*(?:api|access|private|secret|auth)key|key|\w*token|\w*secret|\w*passw(?:or)?d|pwd|'
                   r'auth|sig|\w*signature|credentials?|session|(?:php)?sess(?:ion)?_?id|sid)$|^code$')


def redact(text):
    """Return (clean text, number of replacements)."""
    count = 0
    for pattern in PATTERNS:
        text, n = pattern.subn(MASK, text)
        count += n
    text, n = ASSIGNED.subn(lambda m: m[1] + MASK, text)
    return text, count + n


def clean_url(url):
    """Drop user info and sensitive query values from a URL."""
    try:
        parts = urlsplit(url)
        host = parts.netloc.rpartition('@')[2]
        query = parts.query
        if query:
            query = urlencode([(k, 'redacted' if PARAM.search(k) else v)
                               for k, v in parse_qsl(query, keep_blank_values=True)])
        return redact(urlunsplit((parts.scheme, host, parts.path, query, '')))[0]
    except ValueError:
        return redact(url)[0]
