"""Compare a finished report with the ledger. String and address checks only; no model."""
from pathlib import Path
import re

from research_loom.proof.match import Stream, locate
from research_loom.sources.address import canonical
from research_loom.sources.html import read as read_html
from research_loom.sources.load import plain_markdown
from .record import Ledger
from research_loom.redact import redact

MIN_WORDS = 5
# label: (short text, what it means). Nothing here claims that a source supports a statement.
LABELS = {
    'quote_shown': ('Quote found', 'These exact words were in source text shown to the agent.'),
    'quote_other': ('Different source', 'These words were shown to the agent, but by a different source than the one cited here.'),
    'quote_copy': ('Found in a related page', 'These words were on another page that names the source cited here. It may be a copy, or may only refer to it.'),
    'quote_unknown': ('Could not check', 'These words are not in the recorded text, but the agent also used files or tools whose text was not recorded.'),
    'quote_ai': ('Only in an AI summary', 'These words appear only in a summary written by a model, not in page text shown to the agent.'),
    'quote_missing': ('Not in the record', 'These words are not in any text Loom recorded. That does not show the quote is invented.'),
    'opened': ('Opened', 'The source returned text to the agent. This does not show that it was read or used.'),
    'opened_part': ('Partly shown', 'The agent was shown only part of this source word for word.'),
    'abstract_only': ('Abstract only', 'Only the arXiv abstract page was opened, not the paper itself.'),
    'opened_ai': ('AI summary only', 'The agent was shown a model-written description, not the source text.'),
    'unconfirmed': ('Requested', 'The address was requested, but Loom could not confirm what came back.'),
    'mentioned': ('Named elsewhere', 'Loom has no text from this address, but a page the agent opened names the same paper. That page may be a copy or a record of it, or may only cite it.'),
    'unreadable': ('File not captured', 'The address returned a file, such as a PDF, whose text Loom could not record. The agent may have read it.'),
    'blocked': ('Blocked', 'The site returned a browser check instead of the source.'),
    'failed': ('Failed to open', 'Every recorded attempt to open this address failed.'),
    'search_only': ('Search result only', 'The address appeared in search results. No attempt to open it was recorded.'),
    'not_recorded': ('No record', 'Loom has no record of this address.'),
}
GOOD = {'quote_shown', 'opened'}
BAD = {'quote_other', 'quote_ai', 'blocked', 'failed', 'search_only', 'not_recorded', 'opened_ai'}

CHECK = re.compile(r'(?i)checking your browser|enable (?:javascript|cookies)|captcha|just a moment|verify (?:that )?you are (?:a )?human')
LINK = re.compile(r'\[((?:[^\[\]\\]|\\.|\[[^\[\]]{0,200}\]){0,500})\]\(<?(https?://(?:[^\s()<>]|\([^\s()<>]*\))+)>?(?:\s+"[^"]*")?\)')
BARE = re.compile(r'https?://(?:[^\s()<>\[\]"“”`|]|\([^\s()<>]*\))+')
IDS = re.compile(r'\barXiv:\s?(\d{4}\.\d{4,5})(?:v\d+)?|\bdoi:\s?(10\.\d{4,9}/[^\s"<>)\]]+)', re.I)
QUOTE = re.compile(r'“([^“”]+)”|(?<![\w"])"([^"\s](?:[^"]*[^"\s])?)"(?!\w)')
REF = re.compile(r'^\s*(?:[-*]\s+)?\[?\^?(\d{1,3})(?:\]:?|[.):])\s+')


def plain(text):
    """Page text without markup. Keeps every word, sign and superscript."""
    if re.search(r'(?i)<!doctype html|<html|<body|<p[ >]|<div', text[:5000]):
        text = read_html(text).text
    return plain_markdown(text)


def words(text):
    return re.findall(r"\w+(?:['-]\w+)*", text)


def blocks(markdown):
    """Split into headings, paragraphs, list items, table rows, references and block quotes."""
    out, current, kind, fenced = [], [], None, False

    def flush():
        nonlocal current, kind
        if current:
            out.append({'type': kind, 'text': '\n'.join(current)})
        current, kind = [], None
    for line in markdown.splitlines():
        if re.match(r'\s*(```|~~~)', line):
            flush()
            fenced = not fenced
            continue
        if fenced:
            continue
        if not line.strip():
            flush()
        elif re.match(r'#{1,6}\s', line):
            flush()
            out.append({'type': 'heading', 'text': line.lstrip('#').strip()})
        elif re.match(r'\s*>', line):
            if kind != 'quote':
                flush()
            kind = 'quote'
            current.append(re.sub(r'^\s*>\s?', '', line))
        elif REF.match(line) and re.search(r'https?://|arXiv:|doi:', line, re.I):
            flush()
            kind = 'reference'
            current.append(line.strip())
        elif re.match(r'\s*(?:[-*+]|\d+[.)])\s', line):
            flush()
            kind = 'item'
            current.append(re.sub(r'^\s*(?:[-*+]|\d+[.)])\s+', '', line))
        elif line.lstrip().startswith('|'):
            flush()
            if not re.fullmatch(r'[\s|:-]+', line):
                out.append({'type': 'row', 'text': line.strip().strip('|').strip()})
        else:
            if kind == 'quote':
                flush()
            kind = kind or 'text'
            current.append(line.strip())
    flush()
    return out


def addresses(text):
    """Return [(start, end, shown text, url)] for links, bare addresses, arXiv IDs and DOIs."""
    found = [(m.start(), m.end(), m[1], m[2]) for m in LINK.finditer(text)]

    def free(m):
        return all(m.end() <= a or m.start() >= b for a, b, *_ in found)
    for m in BARE.finditer(text):
        if free(m):
            url = m[0].rstrip('.,;:!?*_\'')
            found.append((m.start(), m.start() + len(url), url, url))
    for m in IDS.finditer(text):
        if free(m):
            url = f'https://arxiv.org/abs/{m[1]}' if m[1] else 'https://doi.org/' + m[2].rstrip('.,;')
            found.append((m.start(), m.end(), m[0], url))
    return sorted(found)


def quotes(block):
    text = block['text']
    if block['type'] == 'quote':
        body = re.split(r'\n\s*(?:[-–—]{1,3}\s|\(?\[)', text)[0].strip()
        start = text.find(body)
        return [(start, start + len(body), body.strip('"“”'))] if body else []
    return [(m.start(), m.end(), m[1] or m[2]) for m in QUOTE.finditer(text)]


class Record:
    """Ledger events indexed for lookup."""
    RANK = {'opened': 6, 'opened_part': 5, 'opened_ai': 4, 'unconfirmed': 3, 'unreadable': 2, 'blocked': 2, 'failed': 1}

    def __init__(self, ledger, session=None):
        self.events, self.bad_lines = ledger.events(session)
        self.opened, self.searched, self.texts, self.raw, self.missing_text = {}, {}, [], [], 0
        cache = {}

        def load(digest):
            if digest not in cache:
                body = plain(ledger.read(digest))
                cache[digest] = (body, Stream(body), ledger.read(digest).lower())  # links live only in the raw text
            return cache[digest]
        # Text may have reached the agent without being recorded, so a missing quote proves nothing.
        self.gaps = any(e['kind'] == 'other' or (e['kind'] in ('file_read', 'fetch') and e['status'] != 'failed'
                                                 and not e.get('text_sha256')) for e in self.events)
        for event in self.events:
            if event['kind'] == 'fetch':
                key, variant = canonical(event['locator'])
                label = self.label(event)
                if label == 'opened' and event['shown_chars'] < 1500 and CHECK.search(ledger.read(event['text_sha256'])):
                    label = 'blocked'
                self.opened.setdefault(key, []).append((label, variant, event))
            for link in event.get('links') or []:
                self.searched.setdefault(canonical(link)[0], event)
            for field, verbatim in (('text_sha256', True), ('summary_sha256', False)):
                if event.get(field):
                    body, stream, raw = load(event[field])
                    if not body:
                        self.missing_text += 1  # deleted, or no longer matches its fingerprint
                    self.texts.append((event, verbatim and event['fidelity'] != 'ai_summary', body, stream))
                    self.raw.append((event, self.texts[-1][1], raw))

    @staticmethod
    def label(event):
        if event['status'] == 'failed':
            return 'failed'
        if event['fidelity'] == 'unreadable':
            return 'unreadable'
        if event['fidelity'] == 'ai_summary':
            return 'opened_ai'
        if event['status'] == 'unknown' or not event.get('text_sha256'):
            return 'unconfirmed'
        return 'opened_part' if event['fidelity'] == 'partial' else 'opened'

    def naming(self, key):
        """Opened pages whose text contains this paper's DOI, arXiv, PubMed or PMC number."""
        scheme, _, name = key.partition(':')
        if scheme not in ('doi', 'arxiv', 'pmid', 'pmc'):
            return []
        end = r'(?!\w|[./-]\w)' if scheme == 'doi' else r'(?:v\d+)?(?!\w)'
        start = r'(?:pmid|pubmed|ext_id)\W{1,6}(?:ncbi\.nlm\.nih\.gov/)?' if scheme == 'pmid' else r'(?<![\w.])'  # a bare number proves nothing
        end = r'(?!\w)' if scheme in ('pmid', 'pmc') else end
        pattern = re.compile(start + re.escape(name.lower()) + end)
        return [event for event, verbatim, raw in self.raw if verbatim and pattern.search(raw)]

    def source(self, url):
        key, _ = canonical(url)
        tries = self.opened.get(key)
        if tries:
            useful = [t for t in tries if self.RANK[t[0]] >= 3]
            pages = [] if useful or any(t[0] == 'unreadable' for t in tries) else self.naming(key)
            if pages:  # blocked or failed here, but seen elsewhere
                return 'mentioned', pages[0]
            paper = [t for t in useful if t[1] != 'abs']  # an abstract page must not vouch for the paper
            label, variant, event = max(paper or useful or tries, key=lambda t: self.RANK[t[0]])
            return 'abstract_only' if variant == 'abs' and label == 'opened' else label, event
        pages = self.naming(key)
        if pages:
            return 'mentioned', pages[0]
        return ('search_only', self.searched[key]) if key in self.searched else ('not_recorded', None)

    def quote(self, quote, cited):
        hits, wanted = [], plain(redact(quote)[0])  # stored text is redacted, so compare like with like
        for event, verbatim, body, stream in self.texts:
            hit = locate(wanted, stream)
            if hit:
                here = event['kind'] == 'fetch' and canonical(event['locator'])[0] in cited
                hits.append(((verbatim, here or not cited), event, body, (hit.start, hit.end)))
        if not hits:
            return 'quote_unknown' if self.gaps else 'quote_missing', None, None
        # Prefer page text from the cited source, then page text elsewhere, then a summary.
        (verbatim, right), event, body, (a, b) = max(hits, key=lambda h: h[0])
        label = 'quote_ai' if not verbatim else 'quote_shown' if right else 'quote_other'
        if label == 'quote_other':
            named = [page['id'] for key in cited for page in self.naming(key)]
            copies = [h for h in hits if h[0][0] and h[1]['id'] in named]
            if copies:
                label, (_, event, body, (a, b)) = 'quote_copy', copies[0]
        return label, event, {'before': body[max(0, a - 220):a], 'match': body[a:b], 'after': body[b:b + 220]}


def public(event):
    fields = ('at', 'harness', 'tool', 'kind', 'locator', 'status', 'http_code', 'fidelity', 'shown_chars',
              'source_chars', 'text_sha256', 'summary_sha256', 'agent_id')
    if not event:
        return None
    shown = {k: event.get(k) for k in fields}
    if event['kind'] == 'file_read':  # audits get shared; keep local folder names out of them
        shown['locator'] = Path(event['locator']).name
    return shown


def headline(result):
    """The most important finding, in words the record can back."""
    total, counts = result['sources'], result['counts']

    def of(n):
        return f'{n} of {total} cited links' if total != 1 else 'The cited link'

    def verb(n, many, one):
        return one if n == 1 or total == 1 else many
    if not result['coverage']['events']:
        return 'Nothing was recorded for this project'
    never = counts.get('search_only', 0) + counts.get('not_recorded', 0)
    if never:
        if result['coverage']['other_tools']:  # another tool may have opened them
            return f"{of(never)} {verb(never, 'have', 'has')} no record of being opened"
        return f"{of(never)} {verb(never, 'were', 'was')} never opened"
    lost = counts.get('failed', 0) + counts.get('blocked', 0)
    if lost:
        return f'{of(lost)} returned no readable text'
    quotes = sum(counts.get(k, 0) for k in ('quote_missing', 'quote_ai', 'quote_other'))
    if quotes:
        return f"{quotes} of {result['quotes']} quotes {'does' if quotes == 1 else 'do'} not match the source text shown"
    named = counts.get('mentioned', 0)
    if named:
        return f"{of(named)} {verb(named, 'were', 'was')} not opened, but named on pages that were"
    weak = sum(counts.get(k, 0) for k in ('unreadable', 'unconfirmed', 'opened_ai', 'abstract_only', 'opened_part'))
    if weak:
        return f"{of(weak)} {verb(weak, 'were', 'was')} not confirmed as fully shown"
    return f"{'Every' if total != 1 else 'The'} cited link returned text" if total else 'This report cites no sources'


def audit(report, project='.', session=None):
    """Audit markdown text against a project's ledger and return plain data."""
    record = Record(Ledger(Path(project)), session)
    parsed = blocks(report)
    refs = {}
    for block in parsed:
        if block['type'] == 'reference':
            refs[REF.match(block['text'])[1]] = [canonical(a[3])[0] for a in addresses(block['text'])]
    items, short, prose = [], 0, 0
    for index, block in enumerate(parsed):
        text, links = block['text'], addresses(block['text'])
        cited = {canonical(a[3])[0] for a in links}
        for number in re.findall(r'\[\^?(\d{1,3})\](?!\()', text):
            cited.update(refs.get(number, []))
        near = set(cited)
        if block['type'] == 'quote' and not near:  # a citation often introduces or follows a block quote
            for other in parsed[max(0, index - 1):index] + parsed[index + 1:index + 2]:
                if other['type'] in ('text', 'item'):
                    near.update(canonical(a[3])[0] for a in addresses(other['text']))
                    for number in re.findall(r'\[\^?(\d{1,3})\](?!\()', other['text']):
                        near.update(refs.get(number, []))
        spans = []
        if block['type'] not in ('heading', 'reference'):
            for start, end, quote in quotes(block):
                if len(words(plain(quote))) < MIN_WORDS:
                    short += 1
                    continue
                label, event, passage = record.quote(quote, near)
                note = '' if near or label != 'quote_shown' else 'The report cites no source beside this quote.'
                spans.append((start, end, {'kind': 'quote', 'text': quote, 'label': label, 'note': note,
                                           'event': public(event), 'passage': passage}))
        for start, end, shown, url in links:
            label, event = record.source(url)
            spans.append((start, end, {'kind': 'source', 'text': shown or url, 'url': url, 'label': label, 'note': '',
                                       'event': public(event), 'passage': None}))
        segments, at = [], 0
        for start, end, item in sorted(spans, key=lambda s: (s[0], -s[1])):
            item['id'] = len(items)
            items.append(item)
            if start < at:  # a quote inside a link, or the reverse: reachable from the outer one
                segments[-1].setdefault('also', []).append(item['id'])
                continue
            segments += [{'text': text[at:start]}, {'text': item['text'] if item['kind'] == 'source' else text[start:end],
                                                  'item': item['id']}]
            at = end
        block['segments'] = [s for s in segments + [{'text': text[at:]}] if s['text']]
        if block['type'] in ('text', 'item'):
            rest = ' '.join(s['text'] for s in block['segments'] if 'item' not in s)
            prose += sum(len(words(s)) >= 4 for s in re.split(r'(?<=[.!?])\s+', rest))
    sources = {canonical(i['url'])[0]: i['label'] for i in items if i['kind'] == 'source'}
    counts = {}
    for label in [i['label'] for i in items if i['kind'] == 'quote'] + list(sources.values()):
        counts[label] = counts.get(label, 0) + 1
    others = sorted({e['tool'] for e in record.events if e['kind'] == 'other'})
    private = sum(e['kind'] == 'file_read' and not e.get('text_sha256') for e in record.events)
    result = {
        'version': 1, 'counts': counts, 'sources': len(sources), 'quotes': sum(i['kind'] == 'quote' for i in items),
        'unchecked': {'sentences': prose, 'short_quotes': short},
        'coverage': {'events': len(record.events), 'other_tools': others, 'files_not_stored': private,
                     'bad_lines': record.bad_lines, 'missing_texts': record.missing_text,
                     'harnesses': sorted({e['harness'] for e in record.events})},
        'blocks': [{'type': b['type'], 'segments': b['segments']} for b in parsed], 'items': items,
        'labels': {k: {'name': v[0], 'meaning': v[1], 'tone': 'good' if k in GOOD else 'bad' if k in BAD else 'warn'}
                   for k, v in LABELS.items()},
    }
    result['headline'] = headline(result)
    return result
