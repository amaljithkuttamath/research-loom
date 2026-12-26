"""HTML and XML to one faithful text. Keeps line structure and records where citation markers stand."""
from dataclasses import dataclass, field
from html.parser import HTMLParser
import re
import unicodedata

SKIP = {'script', 'style', 'template'}
INLINE = set('a abbr acronym b bdi bdo big cite code data del dfn em font i img input ins kbd label mark math mi mn mo mrow ms '
             'mstyle msub msubsup msup mtext nobr output q ruby rb rp rt s samp semantics small span strike strong sub sup svg inf '
             'time tt u var wbr annotation ext-link xref italic bold sc'.split())
SAME = {'bepress_citation_pdf_url': 'citation_pdf_url', 'eprints.document_url': 'citation_pdf_url', 'bepress_citation_doi': 'citation_doi',
        'bepress_citation_title': 'citation_title'}  # how two common repository systems name the same facts
VOID = set('area base br col embed hr img input link meta source track wbr'.split())
DOWN = str.maketrans('0123456789', '₀₁₂₃₄₅₆₇₈₉')
UP = str.maketrans('0123456789+-−()', '⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻⁻⁽⁾')
MARK = re.compile(r'\[?\s*(?:(?:note|nb)\s*)?(?:\d{1,3}[a-z]?(?:\s*[,;\-–]\s*\d{1,3}[a-z]?)*|[a-z*†‡§])\s*\]?', re.I)
HIDDEN = re.compile('[\U000e0000-\U000e007f\u202a-\u202e\u2066-\u2069]')  # invisible tags and text-direction controls


@dataclass
class Page:
    text: str
    markers: list = field(default_factory=list)
    title: str = ''
    meta: dict = field(default_factory=dict)
    links: list = field(default_factory=list)  # (address as written, shown text)
    alternates: list = field(default_factory=list)


class Reader(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out, self.size, self.markers = [], 0, []
        self.skip, self.title, self.in_title = 0, '', False
        self.meta, self.links, self.alternates = {}, [], []
        self.open = []  # (tag, offset in out, link target or None)

    def add(self, text):
        self.out.append(text)
        self.size += len(text)

    def handle_starttag(self, tag, attrs):
        attrs = {k: v or '' for k, v in attrs}
        if tag in SKIP:
            self.skip += 1
        elif tag == 'title' and not self.title:
            self.in_title = True
        elif tag == 'meta':
            name = (attrs.get('name') or attrs.get('property') or '').lower()
            name = SAME.get(name, name)
            if name and attrs.get('content'):
                self.meta.setdefault(name, []).append(attrs['content'])
        elif tag == 'link' and 'alternate' in attrs.get('rel', '').lower() and 'pdf' in attrs.get('type', '').lower():
            self.alternates.append(attrs.get('href', ''))
        if tag in ('td', 'th'):
            self.add('\t')
        elif tag not in INLINE and tag not in SKIP:
            self.add('\n')
        if tag in ('a', 'sup', 'sub', 'xref') or attrs.get('role') == 'doc-noteref':
            target = attrs.get('href') if tag == 'a' else attrs.get('rid') and '#' + attrs['rid']
            self.open.append((tag, len(self.out), self.size, target, attrs.get('role') == 'doc-noteref'))

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag in SKIP or tag in ('a', 'sup', 'sub', 'xref'):
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        if tag in SKIP:
            self.skip = max(0, self.skip - 1)
            return
        if tag == 'title':
            self.in_title = False
        for i in range(len(self.open) - 1, -1, -1):
            if self.open[i][0] == tag:
                self.close_mark(*self.open.pop(i))
                break
        if tag not in INLINE and tag not in ('td', 'th'):
            self.add('\n')

    def close_mark(self, tag, index, offset, target, noteref):
        shown = ''.join(self.out[index:])
        if target is not None and tag == 'a':
            self.links.append((target, ' '.join(shown.split())[:200]))
        inner = any(a >= offset for a, _ in self.markers)
        local = bool(target) and '#' in target
        cites = noteref or local or (tag == 'a' and shown.strip().startswith('['))
        if MARK.fullmatch(shown.strip()) and not inner and (cites or (tag == 'sup' and '[' in shown)):
            self.markers.append((offset, self.size))
        elif tag == 'sup' and not inner and re.fullmatch(r'\s*[-+−]?\d{1,4}[+\-−]?\s*', shown):
            raised = shown.strip().translate(UP)  # 10<sup>6</sup> must not become 106
            self.out[index:] = [raised]
            self.size = offset + len(raised)
        elif tag == 'sub' and re.fullmatch(r'\s*[0-9]{1,4}\s*', shown) and re.search(r'[0-9]$', ''.join(self.out[max(0, index - 3):index])):
            lowered = shown.strip().translate(DOWN)  # base 10<sub>5</sub> must not become 105
            self.out[index:] = [lowered]
            self.size = offset + len(lowered)

    def handle_data(self, data):
        if self.in_title:
            self.title += data
        elif not self.skip:
            self.add(data)


def read(raw):
    reader = Reader()
    # Some publishers print these codes as text: NO&lt;inf&gt;X&lt;/inf&gt;
    reader.feed(re.sub(r'&lt;(inf|sub|sup)&gt;([^&<]{1,12})&lt;/\1&gt;', r'<\1>\2</\1>', raw))
    reader.close()
    return tidy(''.join(reader.out), reader)


def tidy(text, reader):
    """Collapse layout white space, moving marker offsets along with the text."""
    out, where, last = [], [], ''
    for i, c in enumerate(text):
        if c in ' \r\t\n\f\v':
            c = '\n' if c == '\n' else '\t' if c == '\t' else ' '
            if last == '\n' or (last == '\t' and c != '\n') or (last == ' ' and c == ' ') or not out:
                where.append(len(out))
                continue
            if last in (' ', '\t') and c != ' ':
                out[-1] = c
                last = c
                where.append(len(out) - 1)
                continue
        elif HIDDEN.match(c):
            where.append(len(out))
            continue
        where.append(len(out))
        out.append(c)
        last = c
    where.append(len(out))
    joined = ''.join(out)
    markers = set()
    for a, b in reader.markers:
        a, b = where[a], where[b]
        while joined[a:b][:1].isspace():
            a += 1
        while a and b < len(joined) and joined[a - 1] == '[' and joined[b] == ']':
            a, b = a - 1, b + 1
        if b > a:
            markers.add((a, b))
    markers = sorted(markers)
    if not unicodedata.is_normalized('NFC', joined):
        shifted, at, built = [], 0, ''
        for a, b in markers:
            built += unicodedata.normalize('NFC', joined[at:a])
            start = len(built)
            built += unicodedata.normalize('NFC', joined[a:b])
            shifted.append((start, len(built)))
            at = b
        joined, markers = built + unicodedata.normalize('NFC', joined[at:]), shifted
    return Page(joined, markers, ' '.join(reader.title.split()), reader.meta, reader.links, reader.alternates)


def page_data(raw):
    """Readable strings that a page keeps in its scripts. A quote may only exist there on script-built pages."""
    found = []
    for script in re.findall(r'(?is)<script\b[^>]*>(.*?)</script>', raw):
        for piece in re.findall(r'"((?:[^"\\]|\\.){40,})"', script):
            for _ in range(2):  # page data is often JSON inside a JSON string
                piece = re.sub(r'\\u([0-9a-fA-F]{4})', lambda m: chr(int(m[1], 16)), piece)
                piece = piece.replace('\\n', '\n').replace('\\"', '"').replace('\\/', '/')
            piece = re.sub('[\ud800-\udfff]', '', piece)
            if ' ' in piece:
                found.append(read(piece).text if '<' in piece else piece)
    return '\n'.join(found)
