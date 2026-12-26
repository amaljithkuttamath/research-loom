"""Score the shipped checker on the earlier trial's quotes, using its saved pages. No network.

    python3 evals/checker/replay.py CACHE_DIR SET.json [--list]

The cache holds pickles written by our own trial script. Never point this at a cache from anyone else.
"""
import collections
from concurrent.futures import ProcessPoolExecutor
import hashlib
import json
from pathlib import Path
import pickle
import re
import sys
from urllib.parse import quote

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'src'))
from research_loom.proof.check import Shelf, judge  # noqa: E402
from research_loom.proof.cite import Evidence  # noqa: E402
from research_loom.sources import pdf  # noqa: E402
from research_loom.sources.net import BLOCKED, Response  # noqa: E402

pdf.SECONDS = 120  # several run at once here


class Saved:
    """Stands in for the network."""

    def __init__(self, folder, cited=''):
        self.folder, doi = Path(folder), re.search(r'10\.\d{4,9}/[^\s?#]+', cited)
        self.doi = doi[0] if doi else ''  # the trial saved lookups under the DOI's original capitals

    def get(self, url, robots=None):
        for name in (url, re.sub(re.escape(self.doi), self.doi, url, flags=re.I) if self.doi else url,
                     re.sub(r'(?i)' + re.escape(quote(self.doi)), quote(self.doi), url) if self.doi else url):
            path = self.folder / hashlib.md5(f'{name}|0'.encode()).hexdigest()
            if path.exists():
                status, kind, body, final, encoding = pickle.loads(path.read_bytes())
                if encoding and 'charset' not in kind:
                    kind += f'; charset={encoding}'
                reason = '' if status == 200 else 'blocked' if status in BLOCKED else 'fetch_failed'
                return Response(url, final or url, status, kind, body, reason, f'HTTP {status}')
        return Response(url, reason='fetch_failed', detail='not saved')


def one(job):
    folder, url, pairs = job
    shelf, out = Shelf(Saved(folder, url)), []
    shelf.load(url)
    for pair in pairs:
        result = judge(Evidence('typed_quote', pair['quote'], [url]), shelf, [url])
        if result.state != 'located':
            shelf.load_more(url)
            result = judge(Evidence('typed_quote', pair['quote'], [url]), shelf, [url])
        out.append((pair, result.state, result.reason, round(result.share, 2)))
    return out


if __name__ == '__main__':
    by, table, why = collections.defaultdict(list), collections.Counter(), collections.Counter()
    for pair in json.load(open(sys.argv[2])):
        by[pair['url']].append(pair)
    with ProcessPoolExecutor(3) as pool:
        for results in pool.map(one, [(sys.argv[1], url, pairs) for url, pairs in by.items()]):
            for pair, state, reason, share in results:
                table[('true' if pair['truth'] else 'altered', state)] += 1
                why[('true' if pair['truth'] else 'altered', reason)] += bool(reason)
                if '--list' in sys.argv and (pair['truth'] and state != 'located' and reason not in ('blocked', 'fetch_failed') or not pair['truth'] and state == 'located'):
                    print(pair['truth'], state, reason, share, pair['kind'], pair['url'], '|', pair['quote'][:200])
    for key, n in sorted(table.items()):
        print(*key, n)
    print({' '.join(k): n for k, n in why.items() if n})
