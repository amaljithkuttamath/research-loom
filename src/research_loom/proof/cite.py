"""Read a markdown report into sentences and the evidence its writer gave for each."""
from dataclasses import dataclass, field
import re

from .match import CJK, long_enough, words

LINK = re.compile(r'\[((?:[^\[\]\\]|\\.|\[[^\[\]]{0,200}\]){0,500})\]\(<?(https?://(?:[^\s()<>]|\([^\s()<>]*\))+)>?(?:\s+"[^"]*")?\)')
BARE = re.compile(r'https?://(?:[^\s()<>\[\]"“”`|]|\([^\s()<>]*\))+')
IDS = re.compile(r'\barXiv:\s?(\d{4}\.\d{4,5})(?:v\d+)?|\bdoi:\s?(10\.\d{4,9}/[^\s"<>)\]]+)', re.I)
QUOTE = re.compile(r'“([^“”]+)”|«([^«»]+)»|「([^「」]+)」|(?<![\w"])"([^"\s](?:[^"]*[^"\s])?)"(?!\w)')
NOTE = re.compile(r'\[\^([^\]\s]+)\]')
NOTE_DEF = re.compile(r'\s{0,3}\[\^([^\]\s]+)\]:\s*')
NUMBER = re.compile(r'(?<!\w)\[(\d{1,3}(?:\s*[,;–-]\s*\d{1,3})*)\](?!\()')
REF = re.compile(r'^\s*(?:[-*]\s+)?(?:\[(\d{1,3})\]:?|(\d{1,3})[.)])\s+')
LIST = r'(?:sources?|references|bibliography|works cited|citations|further reading|links)'
SOURCES = re.compile(r'(?i)^\W*(?:\d+[.)]\s*)?(?:(?:key|main|primary|selected|cited|all)\s+)?' + LIST + r'(?:\s+(?:cited|used|consulted|list)|\s*(?:,|and|&)\s*(?:' + LIST + r'|notes|footnotes))*(?:\s*\([^()]*\))?\W*$')
ABBREVIATED = re.compile(r'(?i)(?:\b(?:et al|e\.g|i\.e|etc|vs|cf|fig|figs|eq|eqs|dr|mr|mrs|ms|prof|no|nos|vol|pp|p|st|approx|ca|resp|sec|ch|jr|sr|inc|ltd|co|dept)|\b[a-z])\.$')
END = re.compile(r'[.!?。！？]+["”’»」)\]*_]*')
AFTER = re.compile(r'(?i)(?:\s*(?:\[\^[^\]\s]+\]|\[(?:background|pending|limit|from\s[^\[\]]{1,80})\]|\[\d{1,3}(?:\s*[,;–-]\s*\d{1,3})*\](?!\()))+')
ANSWER = re.compile(r'(?i)\W*(?:\d+[.)]\s*)?(?:the\s+)?(?:(?:short|quick|direct|brief)\s+)?answers?(?:\s+to\s+the\s+question|\s+in\s+(?:short|brief))?\s*(?:[:(–—-].*)?\W*$')
ABSENCE = re.compile(r"(?i)\b(?:no|not|none|nothing|nobody|never|neither|nor|cannot|without|only|unable|failed|lacks?|lacking|missing|absent|limited|limits?|limitations?|"
                     r"unknown|unclear|unverified|unread|unresolved|untested|unconfirmed|unavailable|uncertain|tentative|incomplete|too\s+few|remains?\s+open|gaps?|refused|partly|partial|in\s+part|rather\s+than)\b|n['’]t\b")
ENGLISH = re.compile(r'(?i)\b(?:the|of|and|is|was|were|are|that|with|this)\b')
SUB = re.compile(r"\W*(?:\d+[.)]\s*)?(?:sub-?)?(?:question\s+)?Q(\d{1,2})\b(?!\s+(?:FY\s*)?(?:['’]\d\d|(?:19|20)\d\d)\b)", re.I)  # not "Q3 2024"
FORMAT = ('After each sentence that states something from a source, put a footnote mark like [^1], and at the end of the file '
          'define it as: [^1]: "exact words copied from the source" https://address-of-that-source')
FLAG = re.compile(r'\[(background|pending|limit|from\s+[CQ]?\d+(?:\s*,\s*(?:and\s+)?[CQ]?\d+)*)\]', re.I)


@dataclass
class Evidence:
    route: str  # typed_quote | address_only
    quote: str = ''
    addresses: list = field(default_factory=list)  # the cited one first, then others in the same sentence
    span: tuple = ()  # where the quote or link stands in the markdown


@dataclass
class Claim:
    n: int
    text: str
    start: int
    end: int
    block: int
    kind: str = 'from_source'  # from_source | conclusion | background | pending | limit
    evidence: list = field(default_factory=list)
    parents: list = field(default_factory=list)
    section: list = field(default_factory=list)  # headings above it, outermost first
    key: bool = False  # stands under the Answer heading
    sub_question: str = ''  # Q2, when a heading above it says so


class Block:
    """Lines of one paragraph, heading, item, row or quotation, with their place in the markdown."""

    def __init__(self, kind):
        self.type, self.lines, self.text, self.offsets, self.depth = kind, [], '', [], 0

    def add(self, text, at):
        if self.text:
            self.text += '\n'
            self.offsets.append(at - 1)
        self.text += text
        self.offsets += range(at, at + len(text))

    def at(self, i):
        return self.offsets[i] if i < len(self.offsets) else self.offsets[-1] + 1


def blocks(markdown):
    out, current, fence, position, listing = [], None, '', 0, 0
    for line in markdown.splitlines(keepends=True):
        at, position = position, position + len(line)
        body = line.rstrip('\r\n')
        text = body.strip()
        place = at + len(body) - len(body.lstrip())
        mark = re.match(r'(```+|~~~+)', text)
        if mark:
            current = None
            fence = '' if fence and text.startswith(fence) else fence or mark[1]
            continue
        if fence:
            continue
        if not text or re.fullmatch(r'(?:[-*_]\s*){3,}', text) or re.fullmatch(r'<!--.*-->', text):
            current = None
            continue
        kind, skip = None, 0
        if re.match(r'#{1,6}\s', text):
            kind, skip = 'heading', len(re.match(r'#+\s+', text)[0])
        elif NOTE_DEF.match(text):
            kind = 'note'
        elif text.startswith('>'):
            kind, skip = 'quote', len(re.match(r'>\s?', text)[0])
        elif text.startswith('|'):
            if re.fullmatch(r'[\s|:-]+', text):
                if out and out[-1].type == 'row':
                    out[-1].type = 'head'
                continue
            kind = 'row'
        elif REF.match(text) and re.search(r'https?://|arXiv:|doi:', text, re.I) and (listing or text.startswith('[')):
            kind = 'reference'
        elif re.match(r'(?:[-*+]|\d+[.)])\s', text):
            kind, skip = 'item', len(re.match(r'(?:[-*+]|\d+[.)])\s+(?:\[[ xX]\]\s)?', text)[0])
        if kind is None and current is not None and current.type != 'heading':
            current.add(text, place)
            continue
        if kind == 'quote' and current is not None and current.type == 'quote':
            if text[skip:]:
                current.add(text[skip:], place + skip)
            continue
        current = Block(kind or 'text')
        if not text[skip:]:
            current = None
            continue
        current.add(text[skip:], place + skip)
        out.append(current)
        if kind == 'heading':
            depth = current.depth = len(re.match(r'#+', text)[0])
            if SOURCES.match(current.text):
                listing = depth
            elif listing and depth <= listing:
                listing = 0
        elif kind is None and SOURCES.match(re.sub(r'[*_:]', '', text)) and re.match(r'\*\*|__|\w+:$', text):
            current.type, listing, current.depth = 'heading', 6, 6
        elif listing and kind in (None, 'item'):
            current.type = 'reference'
    return out


def addresses(text):
    """[(start, end, url)] for links, bare addresses, arXiv IDs and DOIs."""
    found = [(m.start(), m.end(), m[2]) for m in LINK.finditer(text)]
    # A link may wrap a quote: ["the exact words"](address). Its words are read as a quote elsewhere.

    def free(m):
        return all(m.end() <= a or m.start() >= b for a, b, _ in found)
    for m in BARE.finditer(text):
        if free(m):
            url = m[0].rstrip('.,;:!?*_\'')
            found.append((m.start(), m.start() + len(url), url))
    for m in IDS.finditer(text):
        if free(m):
            found.append((m.start(), m.end(), f'https://arxiv.org/abs/{m[1]}' if m[1] else 'https://doi.org/' + m[2].rstrip('.,;')))
    return sorted(found)


def quotes(text, links=()):
    """[(start, end, words)]. Quotation marks inside an address are not quotes."""
    out = []
    for m in QUOTE.finditer(text):
        body = LINK.sub(lambda k: k[1], next(g for g in m.groups() if g))
        if any(a < m.start() and m.end() < b and text[a:b].find('](') + a < m.start() for a, b, _ in links):
            continue
        out.append((m.start(), m.end(), body))
    return out


def sentences(text, links):
    """[(start, end)]. Never splits inside a quotation or a link; trailing note marks stay with their sentence."""
    guard = [(a, b) for a, b, _ in links] + [m.span() for m in QUOTE.finditer(text)]
    out, begin, at = [], 0, 0
    while True:
        m = END.search(text, at)
        if not m:
            break
        at = m.end()
        inside = next((b for a, b in guard if a < m.start() and m.end() < b), None)
        if inside:
            at = inside
            # A quotation that ends its own sentence ends ours too.
            if not (text[inside - 1] in '"”»」' and text[inside - 2] in '.!?。') :
                continue
        note = AFTER.match(text, at)
        stop = note.end() if note else at
        tail = re.match(r'\s*\(?(?:\[(?:[^\[\]]|\[[^\[\]]*\])*\]\((?:[^\s()]|\([^\s()]*\))*\)(?:[,;]?\s*))+\)?\.?(?=\s*$|\s+["“(*\[]*[A-Z0-9])', text[stop:])
        if tail:
            stop += len(tail[0].rstrip())
        rest = text[stop:]
        if not rest.strip():
            break
        cjk = text[m.start()] in '。！？'
        if not cjk and not re.match(r'\s+["“‘(\[*_«]*[A-Z0-9À-ÞΑ-ΩА-Я]|\s*\n', rest):
            continue
        if text[m.start()] == '.' and not note and ABBREVIATED.search(text[max(0, m.start() - 12):m.start() + 1]):
            continue
        out.append((begin, stop))
        begin = at = stop + len(rest) - len(rest.lstrip())
    if text[begin:].strip():
        out.append((begin, len(text)))
    return out


def definitions(found):
    """Notes and numbered references: {id: (quotes, addresses)}."""
    notes, numbered = {}, {}
    for block in found:
        if block.type == 'note':
            m = NOTE_DEF.match(block.text)
            body, target, name = block.text[m.end():], notes, m[1]
        elif block.type == 'reference' and (m := REF.match(block.text)):
            body, target, name = block.text[m.end():], numbered, m[1] or m[2]
        else:
            continue
        links = addresses(body)
        said = [q[2] for q in quotes(body, links)]
        target.setdefault(name, (said, [u for *_, u in links]))
    return notes, numbered


def numbers(text):
    out = []
    for piece in re.split(r'[,;]', text):
        ends = [int(n) for n in re.findall(r'\d+', piece)]
        out += range(ends[0], ends[-1] + 1) if len(ends) == 2 and ends[1] - ends[0] < 30 else ends
    return [str(n) for n in out]


def parse(markdown):
    """Return (blocks, claims)."""
    found, claims = blocks(markdown), []
    notes, numbered = definitions(found)
    path = []
    for index, block in enumerate(found):
        if block.type == 'heading':
            path = [h for h in path if h[0] < block.depth] + [(block.depth, block.text)]
        if block.type not in ('text', 'item', 'row', 'quote'):
            continue
        links = addresses(block.text)
        whole = block.type in ('row', 'quote')
        spans = [(0, len(block.text))] if whole else sentences(block.text, links)
        made = []
        for a, b in spans:
            claim = Claim(0, block.text[a:b], block.at(a), block.at(b - 1) + 1, index)
            read_evidence(claim, block, a, b, links, notes, numbered)
            made.append((a, b, claim))
        lend_addresses(made, links, block)
        for _, _, claim in made:
            shown = NOTE.sub('', LINK.sub(lambda m: m[1], claim.text))
            if claim.evidence or claim.kind != 'from_source' or len(words(shown)) >= 6 or len(CJK.findall(shown)) >= 10:
                claim.n = len(claims) + 1
                claim.section = [name for _, name in path]
                claim.key = any(ANSWER.match(name) for name in claim.section)
                claim.sub_question = next((f'Q{int(m[1])}' for name in reversed(claim.section) if (m := SUB.match(name))), '')
                claims.append(claim)
    for claim in claims:
        if claim.kind == 'conclusion':
            named = [[c.n for c in claims if c is not claim and (c.sub_question == p if p[0] == 'Q' else c.n == int(p.strip('C')))] for p in claim.parents]
            claim.parents = list(dict.fromkeys(n for group in named for n in group))
            if not all(named):
                claim.kind = 'conclusion_unresolved'
    return found, claims


def read_evidence(claim, block, a, b, links, notes, numbered):
    text = block.text
    flag = FLAG.search(text, a, b)
    if flag:
        word = flag[1].lower()
        claim.kind = word if word in ('background', 'pending', 'limit') else 'conclusion'
        # C7 is a sentence; Q2 is everything under that heading, which stays right when sentences are added.
        claim.parents = [letter.upper() + str(int(n)) for letter, n in re.findall(r'\b([cq]?)(\d+)', word)] if claim.kind == 'conclusion' else []
    here = [(s, e, u) for s, e, u in links if a <= s < b]
    for m in NUMBER.finditer(text, a, b):
        for n in numbers(m[1]):
            here += [(m.start(), m.end(), u) for u in numbered.get(n, ([], []))[1][:1]]
    said = [(s, e, q) for s, e, q in quotes(text, links) if a <= s < b]
    if block.type == 'quote' and not said:
        body = re.split(r'\n\s*(?:[-–—]{1,3}\s|\(?\[)|\s+(?:[-–—]{1,3}\s*)?\(?\[[^\]]*\]\(http', text)[0].strip()
        body = NOTE.sub('', body).strip()
        said = [(0, len(body), body)] if body else []
    for m in NOTE.finditer(text, a, b):
        words_given, given = notes.get(m[1], ([], []))
        place = (block.at(m.start()), block.at(m.end() - 1) + 1)
        for q in words_given:
            claim.evidence.append(Evidence('typed_quote', q, given[:], place))
        if not words_given:
            here += [(m.start(), m.end(), u) for u in given[:1]]
    here.sort()
    for s, e, q in said:
        if not long_enough(q):
            continue  # one or two quoted words are emphasis or a name, not a quotation to look up
        near = sorted(here, key=lambda h: (h[0] < e and h[1] < s, abs(h[0] - e)))
        if any(clean(q) in clean(x.quote) for x in claim.evidence):
            continue  # the note already gives these words in full
        claim.evidence.append(Evidence('typed_quote', q, list(dict.fromkeys(u for *_, u in near)), (block.at(s), block.at(e - 1) + 1)))
    if not any(x.quote for x in claim.evidence):
        for s, e, u in here:
            if u not in [x.addresses[0] for x in claim.evidence]:
                claim.evidence.append(Evidence('address_only', '', [u], (block.at(s), block.at(e - 1) + 1)))


def bare(text):
    """A sentence as its reader sees it: no note marks, tags or link targets."""
    return ' '.join(NOTE.sub('', FLAG.sub('', LINK.sub(lambda m: m[1], text))).split())


def states_a_limit(text):
    """Does it say something is missing? A finding with [limit] behind it is still a finding. Only English can be judged."""
    plain = NOTE.sub('', FLAG.sub('', LINK.sub(lambda m: m[1], text)))
    return bool(ABSENCE.search(plain)) or not ENGLISH.search(plain)


def count_cited(markdown):
    """Sentences that carry evidence of any kind: enough of them make a chat message a report."""
    return sum(bool(claim.evidence) for claim in parse(markdown)[1])


def clean(text):
    return re.sub(r'\W+', ' ', text).strip().lower()


def lend_addresses(made, links, block):
    """A quote without an address uses the nearest one later in its paragraph, else the nearest before."""
    given = [(i, u) for i, (*_, c) in enumerate(made) for x in c.evidence for u in x.addresses[:1]]
    for i, (*_, claim) in enumerate(made):
        for x in claim.evidence:
            if x.route == 'typed_quote' and not x.addresses:
                order = sorted(given, key=lambda g: (g[0] < i, abs(g[0] - i)))
                x.addresses = list(dict.fromkeys(u for _, u in order))
        claim.evidence = [x for x in claim.evidence if x.addresses or long_enough(x.quote, cited=False)]
