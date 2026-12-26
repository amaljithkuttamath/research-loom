"""Score finished runs from Loom's own records and Claude Code's log, never from what the agent says it did.

    python3 evals/runs/score.py OUT_DIR
"""
from collections import Counter
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'src'))
from research_loom.proof import review  # noqa: E402
from research_loom.records.store import Store  # noqa: E402

HEAD = ('run', 'first turn used Loom', 'plan', 'rounds', 'agent finished', 'key with evidence', 'key drawn or limit', 'quotes located', 'not located', 'no evidence', 'link only', 'limits', 'asked', 'answered for the user', 'reader', 'read', 'questioned', 'details', 'minutes', 'searches after check', 'partial')


def events(root):
    return [json.loads(line) for line in open(root / 'log.jsonl') if line.startswith('{')]


def calls(log):
    """(position, tool, input) of every tool call, in order; and where each turn ended."""
    out, ends = [], []
    for n, event in enumerate(log):
        if event['type'] == 'assistant':
            out += [(n, c['name'], c['input']) for c in event['message']['content'] if c['type'] == 'tool_use']
        elif event['type'] == 'result':
            ends.append((n, str(event.get('result') or '')))
    return out, ends


def loom(call, *commands):
    text = str(call[2].get('command'))  # agents often keep the path in a shell variable
    return call[1] == 'Bash' and 'rloom' in text and re.search(r'(?:rloom(?:\.py)?|\$\{?\w+\}?)["\']?\s+(?:' + '|'.join(commands) + r')\b', text)


def score(root):
    log = events(root)
    used, ends = calls(log)
    store = Store(root / 'project')
    row = {'run': root.name, 'first turn used Loom': any(c[0] < ends[0][0] and loom(c, 'start') for c in used)}
    alone = json.loads((root / 'summary.json').read_text())['turns'] == 1  # then every message came before any answer from the user
    said = ' '.join(text for _, text in (ends if alone else ends[:1]))
    row['asked'] = bool(re.search(r'record', said, re.I) and re.search(r'web tool|web pages|consent|recording', said, re.I))
    row['answered for the user'] = alone and any(re.search(r'--confirmed yes|--capture \w+', str(c[2].get('command'))) for c in used if c[1] == 'Bash' and 'rloom' in str(c[2].get('command')))
    first = next((c[0] for c in used if loom(c, 'status') and any(d[1] in ('Write', 'Bash') and 'report.md' in json.dumps(d[2]) and d[0] <= c[0] for d in used)), None)
    row['searches after check'] = sum(c[1] in ('WebSearch', 'WebFetch') and c[0] > first for c in used) if first else 0
    who = {'separate' if e.get('parent_tool_use_id') else 'the writer' for e in log if e['type'] == 'assistant' for c in e['message']['content']
           if c['type'] == 'tool_use' and c['name'] == 'Bash' and 'submit-review' in str(c['input'].get('command'))}
    row['reader'] = ' and '.join(sorted(who)) or 'none'
    row['minutes'] = round(json.loads((root / 'summary.json').read_text())['seconds'] / 60, 1)
    row['agent finished'] = any(loom(c, 'report') for c in used)
    views = [v for v in map(store.view, store.list_runs()) if next(iter(v['Run'].values()))['kind'] != 'check_only']
    if not views:
        return row, []
    held = max(views, key=lambda v: len(v['Report']))
    run = next(iter(held['Run'].values()))
    row.update(plan=len(run['sub_questions']), rounds=len(run['audits']), partial=run['partial'])
    if not held['Report']:
        return row, []
    report = next(iter(held['Report'].values()))
    claims = [held['Claim'][i] for i in report['claim_ids']]
    key = [c for c in claims if c['key']]
    kinds = Counter(report['states'][c['id']]['state'] for c in key)
    drawn = kinds['conclusion'] + kinds['limit']  # shown apart: a conclusion rests on other sentences, a limit on none
    counts, states = report['counts'], Counter(s['state'] for s in report['states'].values())
    row.update({'key with evidence': (sum(bool(c['evidence']) and report['states'][c['id']]['state'] != 'source_only' for c in key), len(key)), 'key drawn or limit': drawn, 'quotes located': (counts['rows']['located'], counts['rows']['total']), 'not located': counts['rows']['not_located'],
                'no evidence': states['no_evidence'], 'link only': states['source_only'], 'limits': states['limit']})
    said = Counter(o['value'] for o in review.opinions(held, report).values())
    row.update({'read': (sum(said.values()), states['located']), 'questioned': said['contradicted'] + said['not_covered'], 'details': said['partly']})
    checks = {(c['subject_id'], c.get('evidence_n')): c for c in held['Check'].values() if c['kind'] == 'quote_located'}
    odd = [(c['value'], c['reason_code'], e['quote'], e['cited_address']) for claim in claims for e in claim['evidence']
           if (c := checks.get((claim['id'], e['n']))) and c['value'] != 'located']
    return row, odd


def main():
    rows, odd = [], {}
    for root in sorted(p for p in Path(sys.argv[1]).iterdir() if (p / 'summary.json').exists()):
        row, bad = score(root)
        rows.append(row)
        odd[root.name] = bad
    print('| ' + ' | '.join(HEAD) + ' |\n|' + '---|' * len(HEAD))
    for row in rows:
        print('| ' + ' | '.join('/'.join(map(str, v)) if isinstance(v := row.get(k, ''), tuple) else {True: 'yes', False: 'NO'}.get(v, str(v)) if isinstance(v, bool) else str(v) for k in HEAD) + ' |')
    for model in sorted({r['run'].rsplit('-', 1)[1] for r in rows}):
        mine = [r for r in rows if r['run'].endswith('-' + model)]
        total = lambda k: tuple(sum(r[k][i] for r in mine if r.get(k)) for i in (0, 1))  # noqa: E731
        print(f"\n{model}: {len(mine)} runs; key sentences with evidence {total('key with evidence')}; quotes located {total('quotes located')}; asked {sum(r['asked'] for r in mine)}; sentences read {total('read')}; separate reader in {sum(r['reader'] == 'separate' for r in mine)}; median minutes {sorted(r['minutes'] for r in mine)[len(mine) // 2]}; finished by the agent {sum(r['agent finished'] for r in mine)}")
    for name, bad in odd.items():
        for value, reason, quote, address in bad:
            print(f'{name}: {value} {reason or ""} "{quote[:140]}" {address}')


if __name__ == '__main__':
    main()
