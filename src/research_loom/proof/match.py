"""Find quoted words in source text. Exact matching only; nothing here is fuzzy except `closest`.

Finding is loose and checking is strict. Both texts are reduced to a stream of characters
without spaces, in-word hyphens or citation markers, and the quote is looked up in it. Each hit
is then checked for what was left out, so 106 is not 10⁶ and "5 g" is not found in "1.5 g".
"""
from bisect import bisect_left
from dataclasses import dataclass, field
import re
import unicodedata

FOLD = {**dict.fromkeys('‘’‛`´′', "'"), **dict.fromkeys('“”„‟«»″', '"'), **dict.fromkeys('‐‑‒–—―−﹣', '-'),
        'ﬀ': 'ff', 'ﬁ': 'fi', 'ﬂ': 'fl', 'ﬃ': 'ffi', 'ﬄ': 'ffl', 'ﬅ': 'st', 'ﬆ': 'st', '…': '...'}
DROP = set('\u200b\u200c\u200d\u2060\ufeff')
RAISED = dict(zip('⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻⁽⁾ⁿ', '0123456789+-()n')) | dict(zip('₀₁₂₃₄₅₆₇₈₉₊₋₍₎', '0123456789+-()'))
THIN = ' \u00a0\u2009\u202f'
CJK = re.compile('[\u2e80-\u9fff\uac00-\ud7af\uf900-\ufaff]')
NUMBERS = r'\d{1,3}[a-z]?(?:\s*[,;\-–]\s*\d{1,3}[a-z]?)*'
MARKER = re.compile(r'\[\s*(?:(?:note|nb)\s*)?' + NUMBERS + r'\s*\]|\[(?:citation needed|[a-z])\]', re.I)
ZERO = re.compile(r'(?<![\d])0(?![\d])')  # [0, 1] is an interval, not a citation
THOUSANDS = re.compile(r'(?<![\d.,])\d{1,3}(?:(?:,\d{3})+|(?:[' + THIN + r']\d{3})+)(?![\d])')
GAP = re.compile(r'\s*(?:\[\s*(?:\.\.\.|…)\s*\]|\(\s*(?:\.\.\.|…)\s*\)|\.\.\.|…|(?:\.\s){2,}\.)\s*')
UNITS = {'mm', 'mg', 'mw', 'mb', 'mv', 'ms', 'm', 'g', 'pa', 'gb', 'kb', 'nm', 'pm', 'mhz', 'mpa', 'mbps'}
SCALE = r'(?:\s?(?:%|‰|°|percent\b|per cent\b|percentage\b)|\s(?:thousand|million|billion|trillion|hundred)\b)'
MARKS = re.compile(r'(?:^|;)m([^;]*)(?=;)')
MAX_GAP = 600


@dataclass
class Hit:
    start: int
    end: int
    tier: str  # exact | normalised | elided
    notes: list = field(default_factory=list)


class Stream:
    """`text` reduced for searching, with the way back to the original offsets."""

    def __init__(self, text, markers=None):
        self.text = text
        if markers is None:
            markers = [m.span() for m in MARKER.finditer(text) if not ZERO.search(m[0])]
        elif markers:  # a page may link some citations and only type others
            typed = [m.span() for m in MARKER.finditer(text) if not ZERO.search(m[0])]
            linked = [(a, b) for a, b in markers if not any(c <= a and b <= d for c, d in typed)]
            markers = sorted(linked + [(c, d) for c, d in typed if all(b <= c or d <= a for a, b in linked)])
        self.markers = markers
        separators = {i for m in THOUSANDS.finditer(text) for i in range(*m.span()) if not text[i].isdigit()}
        chars, self.pos, self.raised, self.before = [], [], [], {}
        note, mark, at, end = '', 0, 0, len(text)
        while at < end:
            if mark < len(markers) and at >= markers[mark][0]:
                a, b = markers[mark]
                mark += 1
                if b > at:
                    note += 'm' + re.sub(r'\W+', ' ', text[a:b]).strip().lower() + ';'
                    at = b
                    continue
            c = text[at]
            if c in '\u00ad\ufffe\x02':
                note += 'soft;'  # a line-break hyphen the PDF reader could not name
            elif c in DROP or at in separators:
                pass
            elif c.isspace():
                if c != '\n' or 'nl;' not in note:
                    note += 'nl;' if c == '\n' else 'sp;' if 'sp;' not in note else ''
            else:
                raised = c in RAISED
                out = RAISED.get(c) or FOLD.get(c) or c
                if c == '^' and at + 1 < end and (text[at + 1].isdigit() or text[at + 1] in '-−+{'):
                    stop = re.compile(r'\^\{?[-−+]?\d+\}?').match(text, at)
                    if stop:
                        for i in range(at + 1, stop.end()):
                            if text[i] not in '{}':
                                self._add(chars, FOLD.get(text[i], text[i]), i, True, note)
                                note = ''
                        at = stop.end()
                        continue
                if out == '-' and raised and chars and chars[-1].isalpha() and not self.raised[-1]:
                    note += 'hy;'  # m s⁻¹ is often typed m s-1
                elif out == '-' and not raised and self._joins(text, at):
                    note += 'soft;' if re.match(r'.[ \t]*\n', text[at:at + 8]) else 'hy;'
                else:
                    if ord(c) > 0x2000 and not raised and c not in FOLD:
                        kind = unicodedata.decomposition(c).split(' ')[0]
                        if kind in ('<font>', '<wide>', '<narrow>'):
                            out = unicodedata.normalize('NFKC', c)
                    for piece in out:
                        self._add(chars, piece, at, raised, note)
                        note = ''
            at += 1
        self.chars = ''.join(chars)
        self.before[len(chars)] = note

    def _add(self, chars, c, at, raised, note):
        if note:
            self.before[len(chars)] = note
        low = c.lower()
        chars.append(low if len(low) == 1 else c)
        self.pos.append(at)
        self.raised.append(raised)

    @staticmethod
    def _joins(text, at):
        """A dash between two words or numbers. "of -5" is a sign, not a joint; PDFs add stray spaces to the rest."""
        left, right = at - 1, at + 1
        while left >= 0 and text[left].isspace():
            left -= 1
        while right < len(text) and text[right].isspace():
            right += 1
        if left < 0 or right >= len(text) or not text[left].isalnum() or not text[right].isalnum():
            return False
        return not (text[right].isdigit() and right == at + 1 and left < at - 1)


def words(text):
    return re.findall(r"\w+(?:['’\-‐‑]\w+)*", text)


def long_enough(quote, cited=True):
    if len(CJK.findall(quote)) >= 8:
        return True
    return len(words(GAP.sub(' ', quote))) >= (3 if cited else 5)


def pieces(quote):
    out = []
    for part in GAP.split(quote):
        part = part.strip(' \t\r\n,;:!?"\'“”‘’«»*_')
        part = re.sub(r'^(?:\.(?!\d)|[-‐–—―]\s)\s*|\s[-‐–—―]$|\.+$', '', part).strip(' \t\r\n,;:"\'“”‘’')
        if part:
            out.append(part)
    return out


def _same(quote, source, at):
    """Compare what the streams left out. `at` is where the quote starts in the source stream."""
    for i in range(len(quote.chars) + 1):
        j = at + i
        if i in (0, len(quote.chars)):  # outside the words only a typed citation number matters
            typed = MARKS.findall(quote.before.get(i, ''))
            if typed and not (set(typed) <= set(MARKS.findall(source.before.get(j, '')))):
                return False
            if i:
                break
        after_letter = i and quote.chars[i - 1].isalpha()
        if quote.raised[i] != source.raised[j] and not after_letter and not (
                i and quote.raised[i - 1] != source.raised[j - 1]):
            return False
        if not i:
            continue
        a, b = quote.before.get(i, ''), source.before.get(j, '')
        if not a and not b:
            continue
        typed = MARKS.findall(a)
        if typed and typed != MARKS.findall(b):
            return False  # a citation number typed in the quote must be the one in the source
        if ('hy;' in a) != ('hy;' in b) and 'soft;' not in a + b:
            # "decision making" for "decision-making" is the same words; "510" for "5-10" is not
            space = ('sp;' in a or 'nl;' in a) if 'hy;' in b else ('sp;' in b or 'nl;' in b)
            if quote.chars[i - 1].isdigit() or quote.chars[i].isdigit() or not space:
                return False
        if quote.chars[i - 1].isdigit() and quote.chars[i].isdigit():
            if bool(re.search('sp;|nl;|soft;', a)) != bool(re.search('sp;|nl;|soft;', b)) and 'hy;' not in a + b:
                return False
    return True


def _units(quote, source, at):
    """mM is not mm. Case is compared only for a short unit straight after a number."""
    for m in re.finditer(r'(?<=\d)[a-z]{1,4}(?![a-z])', quote.chars):
        a, b = m.span()
        # The stream has no spaces, so find where the word really ends.
        q0, s0 = quote.pos[a], source.pos[at + a]
        q = re.compile(r'[A-Za-zµμ]+').match(quote.text, q0)
        s = re.compile(r'[A-Za-zµμ]+').match(source.text, s0)
        if q and s and q[0].lower() == s[0].lower() and q[0] != s[0]:
            return False
    for m in re.finditer(r'\d[ \u00a0\u2009\u202f]?([A-Za-z]{1,4})(?![A-Za-z])', quote.text):
        if m[1].lower() not in UNITS:
            continue
        i = bisect_left(quote.pos, m.start(1))
        if i >= len(quote.pos):
            continue
        start = source.pos[at + i]
        if source.text[start:start + len(m[1])] != m[1]:
            return False
    return True


def _edges(source, start, end):
    """A match may not cut a word or a number: no lost sign, decimal, percent, inequality or exponent."""
    text = source.text
    skip = {b: a for a, b in source.markers}
    forward = dict(source.markers)
    left, right = start, end
    while left in skip and skip[left] < left:
        left = skip[left]
    while right in forward and forward[right] > right:
        right = forward[right]
    before, after = text[max(0, left - 14):left], text[right:right + 16]
    first, last = text[start], text[end - 1]
    if before and before[-1].isalnum() and first.isalnum() and left == start and not (CJK.match(before[-1]) or CJK.match(first)):
        return False
    if after and after[0].isalnum() and last.isalnum() and right == end and not (CJK.match(after[0]) or CJK.match(last)):
        return False
    if first.isalnum() and re.search(r'\w[-‐‑]$', before):
        return False  # "negative" out of "non-negative"
    if last.isalnum() and re.match(r'[-‐‑]\w', after):
        return False
    if first.isdigit():
        if re.search(r'[-−–+±/~≈≥≤<>=^]$|[≥≤<>≈±]\s$|\d[.,]$|(?<!\w)[.]$', before):
            return False
        if re.search(r'−\s$|[\d%)]\s?[-–+/×]\s$', before):
            return False  # "75 - 85" and "n − 1", where the dash is a range or a minus
        if re.search(r'(?<![\d.,])\d{1,3}[' + THIN + r']$', before) and re.match(r'\d{3}(?!\d)', text[start:start + 4]):
            return False
    if last.isdigit():
        if re.match(SCALE + r'|\s[-−–×]\s[\d.]|[.,/]\d|[-−–]\d|\^|[' + THIN + r']?[±×]', after, re.I):
            return False
        if re.match('[' + THIN + r']\d{3}(?!\d)', after) and re.search(r'(?<![\d.,])\d{1,3}$', text[max(0, end - 6):end]):
            return False
    return not after or after[0] not in RAISED or not last.isalnum()


def locate(quote, source):
    """First place where every piece of the quote stands, in order. Returns a Hit or None."""
    if not isinstance(source, Stream):
        source = Stream(source)
    parts = pieces(quote)
    if not parts:
        return None
    if len(parts) > 1 and any(len(words(p)) < 2 and len(CJK.findall(p)) < 4 for p in parts):
        return None  # one stray word either side of an ellipsis proves nothing
    streams = [Stream(p) for p in parts]
    found = _place(parts, streams, source)
    if not found and any(s.markers for s in streams):  # "[a]" may be part of the words, not a citation
        found = _place(parts, [Stream(p, []) for p in parts], source)
    return found


def _place(parts, streams, source):
    if not all(s.chars for s in streams):
        return None
    begin = 0
    while True:
        spans, at = [], begin
        for stream in streams:
            hit = _next(stream, source, at)
            if hit is None:
                break
            spans.append(hit)
            at = hit[1]
        if not spans:
            return None
        gaps = [source.text[source.pos[a[1] - 1] + 1:source.pos[b[0]]] for a, b in zip(spans, spans[1:])]
        if len(spans) == len(streams) and all(len(g) <= MAX_GAP for g in gaps):
            break
        begin = spans[0][0] + 1
    start, end = source.pos[spans[0][0]], source.pos[spans[-1][1] - 1] + 1
    notes = ['negation_in_gap'] if any(re.search(r"(?i)\b(?:not|no|never|without|cannot|nor|neither)\b|n['’]t\b", g) for g in gaps) else []
    tier = 'elided' if gaps else 'exact' if parts[0] == source.text[start:end] else 'normalised'
    return Hit(start, end, tier, notes)


def _next(quote, source, at):
    while True:
        i = source.chars.find(quote.chars, at)
        if i < 0:
            return None
        j = i + len(quote.chars)
        if _same(quote, source, i) and _units(quote, source, i) and _edges(source, source.pos[i], source.pos[j - 1] + 1):
            return i, j
        at = i + 1


def count(quote, source):
    """How often a one-piece quote occurs."""
    source, stream = source if isinstance(source, Stream) else Stream(source), Stream((pieces(quote) or [''])[0])
    n = at = 0
    while stream.chars and (hit := _next(stream, source, at)):
        n, at = n + 1, hit[1]
    return n


TOKEN = re.compile('[\u2e80-\u9fff\uac00-\ud7af]|[^\\W_]+')


def closest(quote, text):
    """(share, start, end) of the stretch holding most of the quote's word runs. For display, never a match."""
    want = [w.lower() for w in TOKEN.findall(GAP.sub(' ', quote))]
    size = 5 if len(want) >= 12 else 3  # one changed word breaks most five-word runs of a short quote
    runs = {tuple(want[i:i + size]) for i in range(len(want) - size + 1)}
    if not runs:
        return 0.0, 0, 0
    spots = [(m[0].lower(), m.start(), m.end()) for m in TOKEN.finditer(text)]
    found = [(i, run) for i in range(len(spots) - size + 1)
             if (run := tuple(s[0] for s in spots[i:i + size])) in runs]
    best, reach = (0, 0, 0), int(len(want) * 1.5) + size
    left, inside = 0, {}
    for right, (i, run) in enumerate(found):
        inside[run] = inside.get(run, 0) + 1
        while found[left][0] < i - reach:
            old = found[left][1]
            inside[old] -= 1
            if not inside[old]:
                del inside[old]
            left += 1
        if len(inside) > best[0]:
            best = len(inside), found[left][0], i + size - 1
    if not best[0]:
        return 0.0, 0, 0
    return best[0] / len(runs), spots[best[1]][1], spots[best[2]][2]
