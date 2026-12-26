"""Cut signs, decimals, units and exponents off numbers in real pages; count how many the matcher still accepts.

    python3 evals/checker/clipped.py CACHE_DIR
"""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import pickle
import random
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'src'))
from research_loom.proof.match import Stream, locate  # noqa: E402
from research_loom.sources import load, net, pdf  # noqa: E402

pdf.SECONDS = 15
BEFORE, AFTER = r'((?:[A-Za-z]{2,}[ \n]){4})', r'((?:[ \n][A-Za-z]{2,}){4})'
CUTS = {  # name: (pattern, clipped quote)
    'decimals cut off the end': (BEFORE + r'(\d+)(\.\d+)', lambda m: m[1] + m[2]),
    'whole part cut off': (r'\b(\d+[.,])(\d+)' + AFTER, lambda m: m[2] + m[3]),
    'percent sign dropped': (BEFORE + r'(\d+(?:\.\d+)?)( ?%)', lambda m: m[1] + m[2]),
    'sign or inequality dropped': (r'(?<=[ (=])([-−<>≤≥±~] ?)(\d+(?:\.\d+)?%?)' + AFTER, lambda m: m[2] + m[3]),
    'range cut short': (BEFORE + r'(\d+)([-–]\d+)', lambda m: m[1] + m[2]),
    'million or billion dropped': (BEFORE + r'(\$?\d+(?:\.\d+)?)( (?:million|billion|thousand|percent))', lambda m: m[1] + m[2]),
    'digit changed': (BEFORE + r'(\d+)(\d)\b', lambda m: m[1] + m[2] + str((int(m[3]) + 1) % 10)),
    'thousands group dropped': (BEFORE + r'(\d{1,3})(,\d{3})', lambda m: m[1] + m[2]),
    'exponent flattened': (r'((?:[A-Za-z]{2,}[ \n]){2,4})(\d+)([⁰¹²³⁴-⁹⁻]+)', lambda m: m[1] + m[2] + m[3].translate(str.maketrans('⁰¹²³⁴⁵⁶⁷⁸⁹⁻', '0123456789-'))),
}


def whole(text, m):
    """The same words without cutting anything: out to white space, plus two words on each side."""
    left = re.search(r'(?:\S+\s+){0,2}\S*$', text[max(0, m.start() - 80):m.start()])[0]
    right = re.match(r'\S*(?:\s+\S+){0,2}', text[m.end():m.end() + 80])[0]
    return (left + m[0] + right).strip()


def one(path):
    status, kind, body, final, encoding = pickle.loads(path.read_bytes())
    if status != 200 or len(body) > 6_000_000:
        return []
    copy = load.from_response(net.Response(final or 'https://x.example/', final or 'https://x.example/', 200, kind, body))
    if not copy.text:
        return []
    stream, out, rng = Stream(copy.text, copy.markers), [], random.Random(path.name)
    for name, (pattern, cut) in CUTS.items():
        found = list(re.finditer(pattern, copy.text))
        for m in rng.sample(found, min(12, len(found))):
            quote = cut(m).strip()
            hit = locate(quote, stream)
            honest = locate(whole(copy.text, m), stream)
            elsewhere = hit and not (hit.start < m.end() and hit.end > m.start())
            out.append((name, bool(hit) and not elsewhere, bool(honest), quote, whole(copy.text, m)))
    return out


if __name__ == '__main__':
    tried, wrong, lost = Counter(), Counter(), Counter()
    shown = 0
    with ProcessPoolExecutor(4) as pool:
        for rows in pool.map(one, sorted(p for p in Path(sys.argv[1]).iterdir() if p.is_file()), chunksize=4):
            for name, accepted, honest, quote, full in rows:
                tried[name] += 1
                wrong[name] += accepted
                lost[name] += not honest
                if accepted or not honest and (shown := shown + 1) <= 25:
                    print('ACCEPTED' if accepted else 'MISSED', name, repr(quote), 'from', repr(full))
    for name in CUTS:
        print(f'{name:<28} tried {tried[name]:>4}  wrongly accepted {wrong[name]:>3}  uncut version missed {lost[name]:>3}')
    print('total', sum(tried.values()), sum(wrong.values()), sum(lost.values()))
