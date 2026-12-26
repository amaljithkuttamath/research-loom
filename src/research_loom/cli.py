"""rloom: research a question, and check a report against the sources it cites."""
import argparse
import json
from pathlib import Path
import shlex
import sys

from . import __version__, ops
from .errors import LoomError
from .proof.labels import LABELS, headline, summary

ORDER = ('not_located', 'other_source', 'wording_differs', 'conclusion_unresolved', 'could_not_check', 'source_only', 'no_evidence')


def show(view, everything=False, out=None):
    out = out or sys.stdout
    print(view['headline'], file=out)
    if view['summary']:
        print(view['summary'], file=out)
    for state in ORDER:
        claims = [c for c in view['claims'] if c['state'] == state]
        if not claims:
            continue
        print(f"\n{view['labels'][state]['name']} ({len(claims)})", file=out)
        for claim in claims if everything else claims[:8]:
            row = next((r for r in claim['evidence'] if r['state'] == state), None)
            text = ' '.join((f'"{row["quote"]}"' if row else claim['text']).split())
            print(f'  {claim["n"]:>3}. {text[:150]}{"…" if len(text) > 150 else ""}', file=out)
            if row and row['passage'] and state != 'located':
                near = ' '.join(view['passages'][row['passage']]['text'].split())
                print(f'       source: "{near[:150]}{"…" if len(near) > 150 else ""}"', file=out)
            if claim['reason']:
                print(f"       {claim['reason']}", file=out)
        if len(claims) > 8 and not everything:
            print(f'       and {len(claims) - 8} more (--all shows them)', file=out)
    print('\n' + '\n'.join(view['header_lines']), file=out)


def show_status(state, out=None):
    out = out or sys.stdout
    print(f"Run {state['run_id']}: {state['question']}", file=out)
    print(f"Plan:   {state['paths']['plan']}\nReport: {state['paths']['draft']}", file=out)
    for problem in state['problems']:
        print(f'Plan problem: {problem}', file=out)
    if state['counts']:
        print(f"Draft {state['round']}: {headline(state['counts'])}. {summary(state['counts'])}", file=out)
    items = sorted(state['loose_ends'], key=lambda i: not i['key'])
    for item in items[:25]:
        place = f"C{item['n']}" if item['n'] else ''
        name = LABELS[item['kind']][0] if item['kind'] in LABELS else {'single_source': 'One source only'}.get(item['kind'], {'retracted_source': 'Retraction notice', 'number_missing': 'Number not in the source', 'review_partly': 'Quote lacks a detail', 'review_contradicted': 'Reader sees a conflict', 'review_not_covered': 'Reader sees no support'}.get(item['kind'], 'Gap'))
        print(f"  {place:<4} {name}{' (' + item['reason'] + ')' if item.get('reason') else ''}: {item['text']}", file=out)
    if len(items) > 25:
        print(f'  and {len(items) - 25} more', file=out)
    for ask in state['ask_user']:
        if ask['about'] == 'recording' and state['round']:
            continue  # asked at the start; `report` reminds once more
        print(f"\nASK THE USER, in these words: {ask['question']}\n  Then record the answer: {ask['record']}", file=out)
    print(f"\nNext stage: {state['stage']}. {state['why']}\nInstructions: rloom guide {state['stage']}", file=out)


def main(argv=None):
    parser = argparse.ArgumentParser(prog='rloom', description=__doc__)
    parser.add_argument('--version', action='version', version=__version__)
    commands = parser.add_subparsers(dest='command', required=True)
    command = commands.add_parser('check', help='open every cited source and look for each quoted passage')
    command.add_argument('report', help='a markdown file, or - to read standard input')
    command.add_argument('-o', '--output', type=Path, help='write a page you can open or share')
    command.add_argument('--project', type=Path, help='keep results in this folder')
    command.add_argument('--offline', action='store_true', help='use only text stored by earlier checks')
    command.add_argument('--json', action='store_true', help='print data instead of text')
    command.add_argument('--all', action='store_true', help='list every sentence that needs a look')
    command = commands.add_parser('start', help='begin a research run')
    command.add_argument('question')
    command.add_argument('--kind', default='brief', choices=['brief', 'literature_review'])
    command.add_argument('--depth', default='auto', choices=['auto', 'quick', 'standard', 'deep'])
    command.add_argument('--goal', help='a goal id from .research-loom/config.json, to use the skills chosen for it')
    command = commands.add_parser('status', help='check the draft and say what the run needs next')
    command.add_argument('--answers', help='what the user answered when asked about the question')
    command.add_argument('--confirmed', choices=['yes', 'no'], help='whether the user agreed to the sub-questions')
    commands.add_parser('review-tasks', help='print the task for a separate reader of the sentences')
    command = commands.add_parser('submit-review', help="store the reader's answer")
    command.add_argument('answer', help='a JSON file, or - for standard input')
    commands.add_parser('report', help='finish the run and write the page')
    command = commands.add_parser('guide', help='instructions for one stage')
    command.add_argument('stage')
    command = commands.add_parser('consent', help='record whether tool results may be recorded in this project')
    command.add_argument('--capture', choices=['yes', 'no'], required=True)
    commands.add_parser('purge', help='delete stored page text, events and checks')
    for name, command in commands.choices.items():
        if name != 'check':
            command.add_argument('--project', type=Path, default=Path('.'))
        if name in ('status', 'report', 'review-tasks', 'submit-review'):
            command.add_argument('--run', help='a run id, if not the current one')
        if name in ('status', 'report'):
            command.add_argument('--offline', action='store_true', help='use only text stored earlier')
        if name in ('start', 'status', 'report'):
            command.add_argument('--json', action='store_true', help='print data instead of text')
    args = parser.parse_args(argv)
    if args.command != 'check':
        return research(args)
    text = sys.stdin.read() if args.report == '-' else Path(args.report).read_text(encoding='utf-8-sig')
    report = ops.check(text, args.project, offline=args.offline, name=Path(args.report).name if args.report != '-' else 'Report')
    if args.output:
        report.save(args.output)
    print(json.dumps(report.data, indent=2, ensure_ascii=False)) if args.json else show(report.data, args.all)
    if args.output:
        print(f'Wrote {args.output}', file=sys.stderr)
    return 1 if report.data['loose_ends'] else 0


def research(args):
    if not args.project.is_dir():
        raise LoomError(f'{args.project} is not a folder')
    if args.command == 'guide':
        print(ops.guide(args.stage, args.project))
    elif args.command == 'consent':
        ops.consent(args.project, capture=args.capture == 'yes')
        print('Recording is on for this project. `rloom purge` deletes what was recorded.' if args.capture == 'yes'
              else 'Nothing your tools show will be recorded in this project.')
    elif args.command == 'purge':
        from loom_capture.cli import main as capture
        return capture(['purge', '--project', str(args.project)])
    elif args.command == 'review-tasks':
        run_id = ops.run_id(args.project, args.run)
        program = f'python3 {shlex.quote(str(Path(sys.argv[0]).resolve()))}' if sys.argv[0].endswith('.py') else 'rloom'
        print(ops.review_tasks(args.project, run_id, command=f'{program} submit-review - --project {shlex.quote(str(args.project.resolve()))} --run {run_id}') or 'Nothing waits for a reader.')
    elif args.command == 'submit-review':
        done = ops.submit_review(sys.stdin.read() if args.answer == '-' else Path(args.answer).read_text(encoding='utf-8-sig'), args.project, args.run)
        print(f"Stored {done['stored']}. {done['left']} still to read." + ''.join(f'\n  {p}' for p in done['problems']))
        return 1 if done['problems'] else 0
    elif args.command == 'report':
        report = ops.report(args.project, args.run, offline=args.offline)
        print(json.dumps(report.data, indent=2, ensure_ascii=False)) if args.json else show(report.data)
        if report.ask:
            print(f"\nNot answered yet. ASK THE USER, in these words: {report.ask['question']}\n  Then record the answer: {report.ask['record']}")
        print(f'\nPage: {report.page.as_uri()}\nGive the user this page address with your answer.', file=sys.stderr if args.json else sys.stdout)
    else:
        state = ops.start(args.question, args.project, kind=args.kind, depth=args.depth, goal=args.goal) if args.command == 'start' else ops.status(
            args.project, args.run, answers=args.answers, confirmed=None if args.confirmed is None else args.confirmed == 'yes', offline=args.offline)
        print(json.dumps(state, indent=2, ensure_ascii=False)) if args.json else show_status(state)
    return 0


def run():
    try:
        sys.exit(main())
    except (LoomError, OSError, UnicodeError) as error:
        print(f'rloom: {error}', file=sys.stderr)
        sys.exit(2)


if __name__ == '__main__':
    run()
