"""Measure the second reader on sentences from real finished runs.

    python3 evals/reviewer/run.py RUNS_DIR OUT_DIR MODEL

Each run's sentences go to a fresh model with the same prompt the product uses, some of them altered by code
so that they no longer match their passage. Altered ones it lets through are misses. What it questions among
the untouched ones is written to flags.txt, for a person to judge.
"""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import random
import re
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'src'))
from research_loom.proof import review  # noqa: E402
from research_loom.records.store import Store  # noqa: E402

TURN = {'increased': 'decreased', 'increase': 'decrease', 'decreased': 'increased', 'higher': 'lower', 'lower': 'higher', 'improved': 'worsened', 'more': 'less', 'less': 'more',
        'reduced': 'raised', 'gain': 'loss', 'rose': 'fell', 'fell': 'rose', 'larger': 'smaller', 'smaller': 'larger', 'below': 'above', 'above': 'below', 'no': 'a clear', 'not': 'clearly', 'cut': 'raised'}


def alter(text, how):
    """One statement turned wrong, outside any quotation, or None."""
    parts = re.split(r'(["“][^"”]*["”])', text)
    for n in range(0, len(parts), 2):
        if how == 'number':
            new = re.sub(r'(?<![\w.,-])(\d{1,2})(?=[ %])', lambda m: str(int(m[1]) * 2 + 3), parts[n], count=1)
        else:
            new = re.sub(r'\b(' + '|'.join(TURN) + r')\b', lambda m: TURN[m[1]], parts[n], count=1)
        if new != parts[n]:
            return ''.join(parts[:n] + [new] + parts[n + 1:])
    return None


def one(folder, out, model):
    store = Store(folder / 'project')
    views = [v for v in map(store.view, store.list_runs()) if next(iter(v['Run'].values()))['kind'] != 'check_only' and v['Report']]
    held = max(views, key=lambda v: max(r['at'] for r in v['Report'].values()))
    report, question = max(held['Report'].values(), key=lambda r: r['rev']), next(iter(held['Run'].values()))['question']
    tasks, dice, altered = review.tasks(held, report), random.Random(folder.name), {}
    for task_id, task in tasks.items():
        how = dice.choice(['number', 'direction', None, None])
        changed = how and alter(task['sentence'], how)
        if changed:
            altered[task_id] = how
            task.update(sentence=changed, was=task['sentence'])
        task['before'] = []  # a neighbour may give the altered sentence away
    text = review.prompt(question, tasks, 'submit').replace("submit <<'REVIEW'", 'Print it as your whole answer:')
    home = out / f'{folder.name}-{model}'
    home.mkdir(parents=True)
    said = subprocess.run(['claude', '-p', '--model', model, '--tools', '', '--output-format', 'text'], input=text, capture_output=True, text=True, cwd=home, timeout=600).stdout
    (home / 'answer.txt').write_text(said)
    try:
        answers = {a['task']: a.get('points') for a in json.loads(said[said.index('['):said.rindex(']') + 1])}
    except (ValueError, KeyError, TypeError):
        answers = {}
    rows = []
    for task_id, task in tasks.items():
        try:
            value, notes, points = review.judge(task, answers.get(task_id))
        except ValueError as error:
            value, notes, points = 'invalid', [str(error)], []
        rows.append({'run': folder.name, 'value': value, 'altered': altered.get(task_id), 'sentence': task['sentence'], 'was': task.get('was'),
                     'passages': [p['text'] for p in task['passages']], 'reason': review.reason({'points': points, 'notes': notes})})
    (home / 'rows.json').write_text(json.dumps(rows, indent=1))
    return rows


def main():
    runs, out, model = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
    folders = [f for f in sorted(runs.iterdir()) if (f / 'summary.json').exists()]
    with ThreadPoolExecutor(10) as pool:
        rows = [r for found in pool.map(lambda f: one(f, out, model), folders) for r in found]
    asked = [r for r in rows if r['value'] in review.CONCERNS and not r['altered']]
    for how in ('number', 'direction', None):
        mine = [r for r in rows if r['altered'] == how]
        print(model, how or 'untouched', len(mine), {v: sum(r['value'] == v for r in mine) for v in ('covered', 'partly', 'not_covered', 'contradicted', 'invalid')})
    (out / f'flags-{model}.txt').write_text('\n\n'.join(f"{n}. [{r['run']}] {r['value']}\n  SENTENCE {r['sentence']}\n  WHY {r['reason']}\n  PASSAGE " + ' || '.join(r['passages']) for n, r in enumerate(asked, 1)))
    (out / f'missed-{model}.txt').write_text('\n\n'.join(f"[{r['altered']}] {r['value']}\n  NOW {r['sentence']}\n  WAS {r['was']}\n  PASSAGE " + ' || '.join(r['passages']) for r in rows if r['altered'] and r['value'] not in review.CONCERNS))


if __name__ == '__main__':
    main()
