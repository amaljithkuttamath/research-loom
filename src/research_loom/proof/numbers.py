"""Numbers a sentence states that stand nowhere in its sources. A pointer for the reader: the number may be worked out."""
import re

NUMBER = re.compile(r'(?<![\w.])(\d{1,3}(?:,\d{3})+|\d+)(\.\d+)?(?![\w]*\d)')
WORDS = {w: n for n, w in enumerate('zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty'.split())}
WORDS |= dict(zip('thirty forty fifty sixty seventy eighty ninety hundred'.split(), (30, 40, 50, 60, 70, 80, 90, 100))) | {'half': 50, 'quarter': 25, 'third': 33, 'double': 2, 'doubled': 2, 'doubling': 2, 'twice': 2, 'triple': 3, 'dozen': 12}
WORD = re.compile(r'\b(?:(' + '|'.join(w for w in WORDS if w.endswith('ty')) + r')[- ])?(' + '|'.join(WORDS) + r')\b', re.I)
SCALE = {'thousand': 1e3, 'million': 1e6, 'billion': 1e9}


def values(text):
    """Every number in a text, as {value: decimals written}."""
    out = {}
    for m in NUMBER.finditer(text):
        value, decimals = float(m[1].replace(',', '') + (m[2] or '')), len(m[2] or '.') - 1
        out[value] = max(decimals, out.get(value, 0))
        scale = re.match(r'[\s-]?(thousand|million|billion)\b', text[m.end():], re.I)
        if scale:
            out[value * SCALE[scale[1].lower()]] = 0
    for m in WORD.finditer(text):
        out.setdefault(float(WORDS[m[2].lower()] + (WORDS[m[1].lower()] if m[1] else 0)), 0)
    return out


def missing(sentence, texts):
    """Numbers written in digits in the sentence that no source text holds, allowing for rounding."""
    held = {}
    for text in texts:
        held |= values(text)
    out = []
    for m in NUMBER.finditer(sentence):
        if re.fullmatch(r'(?:19|20)\d\d', m[0]):
            continue  # a paper's year is often missing from its own text: 21 of 21 false alarms on 749 real sentences
        value, decimals = float(m[1].replace(',', '') + (m[2] or '')), len(m[2] or '.') - 1
        scale = re.match(r'[\s-]?(thousand|million|billion)\b', sentence[m.end():], re.I)
        wanted = value * (SCALE[scale[1].lower()] if scale else 1)
        near = .5 * 10 ** -decimals * (SCALE[scale[1].lower()] if scale else 1)
        if decimals == 0 and not scale and value >= 100 and value % 10 == 0:
            near = max(near, .5 * 10 ** (len(m[1].replace(',', '')) - len(m[1].replace(',', '').rstrip('0'))))
        # shares written as a percentage in one place and a fraction in the other
        if not any(abs(h - wanted) <= near + 1e-9 or abs(h - value) <= 1e-9 or abs(h * 100 - value) <= near + 1e-9 for h in held):
            out.append(m[0])
    return list(dict.fromkeys(out))
