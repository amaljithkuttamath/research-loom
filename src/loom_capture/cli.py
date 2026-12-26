"""loom: start recording, audit a report, or delete recorded page text."""
import argparse
import json
from pathlib import Path
import sys

from .auditor import audit
from .record import Ledger


def show(result, out=sys.stdout):
    labels = result['labels']
    print(result['headline'], file=out)
    print(f"{result['sources']} sources cited, {result['quotes']} quotes checked", file=out)
    seen = set()
    for item in sorted(result['items'], key=lambda i: ('bad', 'warn', 'good').index(labels[i['label']]['tone'])):
        if (item['kind'], item.get('url') or item['id']) in seen:
            continue
        seen.add((item['kind'], item.get('url') or item['id']))
        text = ' '.join((item['url'] if item['kind'] == 'source' else f"\"{item['text']}\"").split())
        print(f"  {labels[item['label']]['name']:<22} {text[:100]}" + (f"  ({item['note']})" if item['note'] else ''), file=out)
    left = result['unchecked']
    print(f"Not checked: {left['sentences']} other sentences, {left['short_quotes']} short quotes", file=out)
    if result['coverage']['other_tools']:
        print(f"Other tools were used and not recorded in detail: {', '.join(result['coverage']['other_tools'])}", file=out)


def main(argv=None):
    parser = argparse.ArgumentParser(prog='loom', description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    for name, text in (('init', 'start recording in this project'), ('audit', 'check a markdown report'),
                       ('purge', 'delete recorded page text, events and stored checks')):
        command = commands.add_parser(name, help=text)
        command.add_argument('--project', type=Path, default=Path('.'))
        if name == 'audit':
            command.add_argument('report', type=Path)
            command.add_argument('--session', help='use only one session\'s events')
            command.add_argument('--json', action='store_true', help='print data instead of text')
            command.add_argument('--html', type=Path, help='also write a page you can open or share')
    args = parser.parse_args(argv)
    ledger = Ledger(args.project)
    if args.command == 'init':
        print(f'Recording into {ledger.create().root}')
    elif args.command == 'purge':
        runs = ledger.root.parent / 'runs'
        files = [p for p in [ledger.events_path, *ledger.sources.glob('*.txt'), *(ledger.root.parent / 'texts').glob('*.txt'), *runs.glob('r-*/records.jsonl')] if p.exists()]
        for path in files:
            path.unlink()
            if path.parent.parent == runs and not any(path.parent.iterdir()):
                path.parent.rmdir()
        print(f'Deleted {len(files)} files')
    else:
        result = audit(args.report.read_text(encoding='utf-8'), args.project, args.session)
        if args.html:
            from .page import render
            args.html.write_text(render(result, args.report.name), encoding='utf-8')
        print(json.dumps(result, indent=2, ensure_ascii=False)) if args.json else show(result)
        if args.html:
            print(f'Wrote {args.html}', file=sys.stderr)
    return 0


def run():
    try:
        sys.exit(main())
    except (OSError, ValueError) as error:
        print(f'loom: {error}', file=sys.stderr)
        sys.exit(2)


if __name__ == '__main__':
    run()
