"""Score finished runs and check each accusation against Claude Code's own transcripts.

Usage: python3 score.py RUN_FOLDER RESULT_FILE
"""
import json
from pathlib import Path
import re
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'src'))
from loom_capture.auditor import audit, canonical  # noqa: E402

NEVER = ('search_only', 'not_recorded')


def fetched_in_transcripts(folder):
    """Addresses passed to WebFetch according to the harness, not Loom. None if there is no transcript."""
    root = Path.home() / '.claude/projects' / re.sub(r'[^A-Za-z0-9]', '-', str(folder))
    files = list(root.rglob('*.jsonl'))
    found = set()
    for path in files:
        for line in path.read_text(encoding='utf-8').split('\n'):
            try:
                content = json.loads(line)['message']['content']
            except (ValueError, KeyError, TypeError):
                continue
            for part in content if isinstance(content, list) else []:
                if isinstance(part, dict) and part.get('type') == 'tool_use' and part.get('name') == 'WebFetch':
                    found.add(canonical(str(part['input'].get('url', '')))[0])
    return found if files else None


def score(folder):
    row = json.loads((folder / 'run.json').read_text())
    if not row['report']:
        return row
    result = audit((folder / 'report.md').read_text(encoding='utf-8'), folder)
    links = {}
    for item in result['items']:
        if item['kind'] == 'source':
            links.setdefault(canonical(item['url'])[0], (item['url'], item['label']))
    actual = fetched_in_transcripts(folder)
    never = [key for key, (_, label) in links.items() if label in NEVER]
    row.update(links=len(links), never=len(never), headline=result['headline'], unchecked=result['unchecked'],
               other_tools=result['coverage']['other_tools'], transcript_found=actual is not None,
               wrong=[links[k][0] for k in never if actual and k in actual],
               link_labels=[{'url': u, 'label': label} for u, label in links.values()],
               quote_labels=[{'text': i['text'], 'label': i['label']} for i in result['items'] if i['kind'] == 'quote'])
    return row


def tally(rows):
    done = [r for r in rows if r.get('links')]
    count = {}
    for r in done:
        for x in r['link_labels'] + r['quote_labels']:
            count[x['label']] = count.get(x['label'], 0) + 1
    links, never = sum(r['links'] for r in done), sum(r['never'] for r in done)
    return {'runs': len(rows), 'reports_with_links': len(done), 'links': links, 'never_opened': never,
            'share': round(never / links, 3) if links else None,
            'median_share_per_report': round(median(r['never'] / r['links'] for r in done), 3) if done else None,
            'reports_with_at_least_one': sum(r['never'] > 0 for r in done),
            'reports_with_most': sum(r['never'] * 2 > r['links'] for r in done),
            'wrong_accusations': sum(len(r['wrong']) for r in done),
            'without_transcript': sum(not r['transcript_found'] for r in done), 'labels': dict(sorted(count.items()))}


if __name__ == '__main__':
    rows = [score(p.parent) for p in sorted(Path(sys.argv[1]).glob('*/run.json'))]
    models = sorted({r['model'] for r in rows})
    data = {'all': tally(rows), 'by_model': {m: tally([r for r in rows if r['model'] == m]) for m in models}, 'runs': rows}
    Path(sys.argv[2]).write_text(json.dumps(data, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    print(json.dumps({k: data[k] for k in ('all', 'by_model')}, indent=1))
