"""Turn a response into text plus an honest account of how complete each part is."""
from dataclasses import asdict, dataclass, field
import json
import re
from urllib.parse import urljoin, urlsplit

from ..redact import redact
from . import html, pdf
from .address import canonical, is_record_page

CHECK = re.compile(r'(?i)checking your browser|enable (?:javascript|cookies)|captcha|just a moment|verify (?:that )?you are (?:a )?human')


OFFER = re.compile(r'(?i)\W*(?:(?:download|view|read|open|get)\b\W*)?(?:the\s+)?(?:full[ -]?text|pdf|paper|download|article)\b.{0,20}$')


@dataclass
class Part:
    n: int
    kind: str  # page | document
    label: str
    start: int
    end: int
    level: str = 'full'  # full | partial | none
    reason: str = ''


@dataclass
class Copy:
    """One text of one source."""
    address: str
    key: str
    text: str = ''
    parts: list = field(default_factory=list)
    markers: list = field(default_factory=list)
    title: str = ''
    route: str = 'cited'  # cited | same_work | linked_pdf
    origin: str = 'loom_fetch'  # loom_fetch | harness_event
    reason: str = ''  # why there is no text at all
    detail: str = ''
    fetch: dict = field(default_factory=dict)
    identity: dict = field(default_factory=dict)
    retraction: dict = field(default_factory=dict)  # what notices.look_up said

    @property
    def complete(self):
        return bool(self.parts) and all(p.level == 'full' for p in self.parts)

    def shortfall(self):
        """(reason, part label) of the first part that may be missing text."""
        for part in self.parts:
            if part.level != 'full':
                return part.reason, part.label
        return (self.reason, '') if self.reason else ('', '')

    def part_at(self, offset):
        return next((p for p in self.parts if p.start <= offset < p.end), None)


def from_response(reply, address=None, route='cited'):
    address = address or reply.address
    copy = Copy(address, canonical(address)[0], route=route, reason=reply.reason, detail=reply.detail, fetch={
        'status': reply.status, 'final': reply.final, 'content_type': reply.content_type, 'bytes': len(reply.body),
        'truncated': reply.truncated, 'redirects': reply.redirects, 'guard': reply.guard})
    if reply.reason:
        return copy
    body, kind = reply.body, reply.content_type.lower()
    if body[:1024].lstrip()[:5] == b'%PDF-':
        return from_pdf(copy, body, reply.truncated)
    if b'\0' in body[:2000] and not body.startswith((b'\xff\xfe', b'\xfe\xff')) or re.match(r'(image|audio|video|font)/|application/(zip|octet|msword|vnd)', kind):
        copy.reason = 'unsupported_type'
        return copy
    raw = decode(body, kind)
    start = raw[:3000].lower()
    if 'html' in kind or '<html' in start or '<!doctype html' in start or 'xml' in kind or start.lstrip().startswith('<?xml'):
        page = html.read(raw)
        level, reason = 'full', ''
        if len(page.text) < 6000 and CHECK.search(page.text[:3000]) and len(raw) > len(page.text) * 2:
            level, reason = 'none', 'bot_check'
        elif len(page.text) < 1500:
            level, reason = 'partial', 'short_page'
        elif len(page.text) < .03 * len(raw):
            level, reason = 'partial', 'script_built'
        elif is_record_page(address) or is_record_page(reply.final):
            level, reason = 'partial', 'abstract_only'
        elif len(page.text) < 20000 and (page.alternates or 'citation_pdf_url' in page.meta or 'citation_doi' in page.meta):
            level, reason = 'partial', 'landing'  # describes a paper whose full text is elsewhere
        elif len(page.text) < 20000 and points_to_pdf(page, reply.final):
            level, reason = 'partial', 'linked_document_not_read'
        copy.title = (page.meta.get('citation_title') or [page.title])[0]
        copy.identity = {k: page.meta[k][0] for k in ('citation_doi', 'citation_pdf_url') if k in page.meta}
        if level == 'partial':
            copy.identity['pdfs'] = linked_pdfs(page, reply.final)
        data = html.page_data(raw) if reason == 'script_built' else ''
        return finish(copy, [('document', '', page.text, level, reason), ('document', 'page data', data, 'partial', reason)],
                      reply.truncated, page.markers)
    if 'json' in kind or start.lstrip()[:1] in '{[' and _json(raw) is not None:
        found = _json(raw)
        raw = raw if found is None else '\n'.join(html.read(s).text if '<' in s else s for s in strings(found))
    elif 'markdown' in kind or re.search(r'\.(md|markdown)$', reply.final.split('?')[0], re.I) or raw.startswith('---\n'):
        raw = plain_markdown(raw)
    short = len(''.join(raw.split())) < 200  # an empty reply or a one-line refusal is not a source
    return finish(copy, [('document', '', raw, 'partial' if short else 'full', 'short_page' if short else '')], reply.truncated)


def linked_pdfs(page, address):
    """Where the paper behind a cover page may be: (address, declared). Declared ones first, then links on the page."""
    out = {}
    for link in page.meta.get('citation_pdf_url', []) + page.alternates:
        try:
            out[urljoin(address, link).split('#')[0]] = True
        except ValueError:
            continue
    links = site_pdfs(page, address)
    if 0 < len(links) <= 10:
        for link in links:
            out.setdefault(link, False)
    return [[a, d] for a, d in out.items() if re.match(r'https?://', a)][:3]


def points_to_pdf(page, address):
    """A short page linking a few PDFs on its own site is often a cover page for one of them."""
    return 0 < len(site_pdfs(page, address)) <= 10


def site_pdfs(page, address):
    """Addresses of PDFs on the page's own site, or that the page offers as its download, in page order."""
    host = '.'.join((urlsplit(address).hostname or '').split('.')[-2:])
    links = {}
    for link, shown in page.links:
        if re.search(r'(?i)\.pdf(?:$|[?#])|/pdf/', link):
            try:
                link = urljoin(address, link).split('#')[0]
                if (urlsplit(link).hostname or '').endswith(host) or OFFER.match(shown):
                    links[link] = True
            except ValueError:  # a malformed link on someone's page
                continue
    return list(links)


def from_pdf(copy, body, truncated=False):
    pages, reason = pdf.read(body)
    if reason:
        copy.reason = 'truncated' if truncated else reason
        return copy
    return finish(copy, [('page', f'page {n}', text, level, why or '') for n, (text, level, why) in enumerate(pages, 1)], truncated)


def finish(copy, sections, truncated=False, markers=()):
    text, removed = '', 0
    for kind, label, body, level, reason in sections:
        if not body and label == 'page data':
            continue
        clean, n = redact(body)
        removed += n
        start = len(text)
        text += clean + '\n'
        copy.parts.append(Part(len(copy.parts) + 1, kind, label, start, len(text), level, reason))
    if truncated and copy.parts and copy.parts[-1].level == 'full':
        copy.parts[-1].level, copy.parts[-1].reason = 'partial', 'truncated'
    copy.text, copy.markers = text, None if removed or not markers else list(markers)
    return copy


def from_events(key, address, events, read):
    """What the agent's own tool returned for this source. It may be shortened, so a miss proves nothing."""
    out = []
    for event in events:
        if event['kind'] != 'fetch' or event.get('fidelity') in ('ai_summary', 'none', 'unreadable') or not event.get('text_sha256'):
            continue
        if canonical(event['locator'])[0] != key:
            continue
        text = plain_markdown(read(event['text_sha256']))
        if text:
            copy = Copy(address, key, origin='harness_event', fetch={'at': event['at'], 'tool': event['tool']})
            out.append(finish(copy, [('document', '', text, 'partial', 'harness_copy')]))
    return out


def decode(body, kind):
    names = re.findall(r'charset=["\']?([\w-]+)', kind) + \
        re.findall(r'(?i)charset=["\']?([\w-]+)|encoding=["\']([\w-]+)', body[:2048].decode('latin-1'))
    if body.startswith(b'\xef\xbb\xbf'):
        names = ['utf-8-sig']
    elif body.startswith((b'\xff\xfe', b'\xfe\xff')):
        names = ['utf-16']
    for name in names:
        name = name if isinstance(name, str) else name[0] or name[1]
        try:
            return body.decode('cp1252' if name.lower() in ('iso-8859-1', 'latin-1') else name, 'replace')
        except LookupError:
            continue
    return body.decode('utf-8', 'replace')


def _json(raw):
    try:
        return json.loads(raw)
    except (ValueError, RecursionError):
        return None


def strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for inner in value.values():
            yield from strings(inner)
    elif isinstance(value, list):
        for inner in value:
            yield from strings(inner)
    elif value is not None:
        yield str(value)


def plain_markdown(text):
    """Drop markdown's own symbols and link targets, but no words."""
    text = re.sub(r'!?\[((?:[^\[\]\\]|\\.|\[[^\[\]]{0,200}\]){0,500})\]\((?:[^()\s]|\([^()\s]*\))*(?:\s+"[^"]*")?\)', r'\1', text)
    text = re.sub(r'(?m)^\s{0,3}(?:#{1,6}\s+|>\s?|[-*+]\s+)', '', text)
    text = re.sub(r'\*{1,3}(?=\S)|(?<=\S)\*{1,3}|(?<!\w)_{1,3}(?=\w)|(?<=\w)_{1,3}(?!\w)|`+', '', text)
    return re.sub(r'\\([\\`*_{}\[\]()#+.!|>~-])', r'\1', text)


def as_record(copy):
    return {k: v for k, v in asdict(copy).items() if k not in ('text', 'markers')}
