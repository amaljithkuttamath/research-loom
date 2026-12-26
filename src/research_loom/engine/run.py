"""A research run: open it, say what comes next, finish it. The agent keeps files; this reads them again every time."""
import hashlib
import os
from pathlib import Path
import re

from ..errors import LoomError
from ..proof import cite, review
from ..proof.check import run as check
from ..records import kv
from ..records.store import FOLDER, Store, find_project, now
from . import audit, flow, plan as plans
from .guide import goal_settings, setting

CONSENT = ("May Research Loom record what the web tools return in this project? It can then check quotes from sites that refuse Loom itself. "
           "It keeps web pages, searches and the names of files read, only on this computer in .research-loom/, and never sends them anywhere.")
ASK = {'about': 'recording', 'question': CONSENT, 'record': 'rloom consent --capture yes   (or: no)'}
KINDS = ('brief', 'literature_review')


def session():
    return os.environ.get('RLOOM_SESSION') or os.environ.get('CLAUDE_CODE_SESSION_ID') or ''


def digest(text):
    return hashlib.sha256(text.encode('utf-8', 'replace')).hexdigest()[:16]


class Run:
    """One run and its files. `record` is the newest revision."""

    def __init__(self, store, run_id):
        self.store, self.id = store, run_id
        held = store.view(run_id)
        if run_id not in held['Run']:
            raise LoomError(f'There is no run {run_id} here')
        self.record = held['Run'][run_id]
        self.report = max(held['Report'].values(), key=lambda r: r['rev']) if held['Report'] else None

    def __getitem__(self, name):
        return self.record.get(name)

    def save(self, **changes):
        changed = {k: v for k, v in changes.items() if self.record.get(k) != v}
        if changed:
            fields = {k: v for k, v in self.record.items() if k not in ('v', 't', 'id', 'rev', 'at', 'by', 'writer')}
            self.record = self.store.add(self.id, 'Run', self.id, rev=self.record['rev'] + 1, **{**fields, **changed})

    def file(self, name):
        return self.store.root.parent / self['paths'][name]

    def text(self, name):
        try:
            return self.file(name).read_text(encoding='utf-8-sig')
        except FileNotFoundError:
            return ''


def capture_state(store):
    if kv.read(store.values).get('capture') == 'off':
        return 'off'
    if not (store.root / 'capture').is_dir():
        return 'unasked'
    return 'on' if (store.runs / '.hooks').exists() else 'no_hooks_seen'


def consent(project, yes):
    store = Store(find_project(project) or project).create()
    if yes:
        from loom_capture.record import Ledger
        Ledger(store.root.parent).agree()
    else:
        with kv.locked(store.values) as values:
            values['capture'] = 'off'
    return store


def recorded(run):
    """What the page may say about recording: counted from the events, not from the setting."""
    state = capture_state(run.store)
    if state in ('off', 'unasked'):
        return state
    from loom_capture.record import Ledger
    mine, began = set(run['sessions'] or []), run['started'] or ''
    count = sum((e.get('session_id') or '') in mine and e['at'] >= began for e in Ledger(run.store.root.parent).events()[0])
    if not count:
        return 'no_hooks_seen' if state == 'no_hooks_seen' else 'nothing'
    return 'on' if kv.read(run.store.values).get('capture_at', '') <= began else 'partway'


def start(question, project='.', kind='brief', depth='auto', goal=None):
    question = ' '.join(question.split())
    if not question:
        raise LoomError('Give the research question')
    if kind not in KINDS or depth not in ('auto', *flow.ROUNDS):
        raise LoomError(f'kind is one of {", ".join(KINDS)}; depth is auto, quick, standard or deep')
    store = Store(find_project(project) or project).create()
    if goal is not None:
        goal_settings(store.root.parent, goal)
    held = active(store, session(), exact=True)
    if held and not held['ended'] and held['question'] == question and held['goal'] == goal:
        return held  # asked twice, for example after a retry
    folder = Path('research') / slug(question, store.root.parent / 'research')
    (store.root.parent / folder).mkdir(parents=True)
    run_id = store.new_run(question=question, goal=goal, started=now(), kind=kind, asked_depth=depth, depth=depth if depth != 'auto' else None, stage='frame',
                           sub_questions=[], assumptions=[], answers=None, confirmed=None, partial='', audits=[], sessions=[session()],
                           harness='claude-code' if os.environ.get('CLAUDECODE') else '', capture=capture_state(store), ended=None,
                           paths={'plan': str(folder / 'plan.md'), 'draft': str(folder / 'report.md'), 'page': str(folder / 'report.html')})
    activate(store, run_id)
    return Run(store, run_id)


def slug(question, parent):
    base = '-'.join(re.findall(r'[^\W_]+', question.lower())[:7])[:60].strip('-') or 'question'
    n, name = 1, base
    while (parent / name).exists():
        n += 1
        name = f'{base}-{n}'
    return name


def activate(store, run_id):
    with kv.locked(store.values) as values:
        runs = values.setdefault('active', {})
        runs.pop(session(), None)  # keep the newest at the end
        runs[session()] = run_id
        for old in list(runs)[:-50]:
            del runs[old]
        values['latest'] = run_id
        values.setdefault('touched', {})[session()] = run_id


def active(store, session_id, exact=False):
    """This session's run; unless `exact`, the project's latest, so a new session can pick the work up."""
    values = kv.read(store.values)
    run_id = values.get('active', {}).get(session_id) or (None if exact else values.get('latest'))
    try:
        return Run(store, run_id) if run_id else None
    except LoomError:  # its records were purged
        return None


def find(project='.', run_id=None):
    home = find_project(project)
    store = Store(home) if home else None
    run = (Run(store, run_id) if run_id else active(store, session())) if store else None
    if run is None:
        raise LoomError(f'No research run here (no {FOLDER} folder with a run). Begin with: rloom start "your question"')
    return run


def inspect(run, net=None, offline=False, final=False, draft=None, empty=False):
    """Read the plan and the draft, check the draft if it changed, and return the open items."""
    planned = plans.read(run.text('plan'))
    text = run.text('draft') if draft is None else draft
    depth = flow.depth_for(run['asked_depth'], planned['sub_questions']) if planned['sub_questions'] else run['depth']
    if run['sub_questions'] and [q['text'] for q in run['sub_questions']] != [q['text'] for q in planned['sub_questions']] and run['confirmed']:
        run.save(confirmed=None)  # the yes was for other questions
    run.save(sub_questions=planned['sub_questions'], assumptions=planned['assumptions'], depth=depth)
    print_ = digest(text + repr(planned))
    last = (run['audits'] or [{}])[-1]
    if not cite.parse(text)[1] and not empty:
        return planned, []
    seen = last.get('sha') == print_ and run.report  # a check by the end-of-turn hook is not a round
    if not seen or run.report['ended'] == 'checked_offline' and not offline or final and not offline:
        from loom_capture.record import Ledger
        from ..sources.net import Net
        ledger = Ledger(run.store.root.parent)
        check(text, run.store, net or Net(shared=run.store.values), ledger.events()[0], ledger.read, offline, run_id=run.id, final=final,
              facts=lambda claims: audit.facts(claims, planned['sub_questions'], planned['primary']))
        run.report = Run(run.store, run.id).report
    if not seen and not final:
        rows = [r for i in run.report['claim_ids'] for r in run.store.view(run.id)['Claim'][i]['evidence']]
        items = run.report['loose_ends']
        run.save(audits=(run['audits'] or []) + [{
            'sha': print_, 'at': run.report['at'], 'cited': len({r['cited_address'] for r in rows}),
            'located': run.report['counts']['rows']['located'], 'open': len(items)}])
    return planned, run.report['loose_ends']


def step(run, planned, items):
    needs_yes = bool(planned['sub_questions']) and flow.must_confirm(run['depth'], setting(run.store.root.parent, 'confirm')) and run['confirmed'] is None
    unread = 0
    if run.report and run['audits']:
        held = run.store.view(run.id)
        items, unread = items + review.concerns(held, run.report), len(review.pending(held, run.report))
    return flow.next_action(planned['sub_questions'], run['depth'], needs_yes, run['audits'] or [], items, unread, run['reviews'] or [])


def status(run, net=None, plan=None, draft=None, answers=None, confirmed=None, offline=False):
    """What the run still needs, as plain data. Text arguments are for hosts without files."""
    if confirmed is not None and not plans.read(run.text('plan') if plan is None else plan)['sub_questions']:
        raise LoomError('There are no sub-questions to confirm yet. Write the plan first')
    for name, text in (('plan', plan), ('draft', draft)):
        if text is not None:
            run.file(name).write_text(text, encoding='utf-8')
    if answers is not None:
        run.save(answers=answers)
    planned, items = plans.read(run.text('plan')), []
    if confirmed is not None:
        run.save(sub_questions=planned['sub_questions'], confirmed=confirmed)
    planned, items = inspect(run, net, offline)
    action = step(run, planned, items)
    if run.report and run['audits']:
        items = items + review.concerns(run.store.view(run.id), run.report)
    capture = capture_state(run.store)
    run.save(stage=action.stage, capture=capture, ended=None, sessions=list(dict.fromkeys((run['sessions'] or []) + [session()])))
    activate(run.store, run.id)
    ask = []
    if capture == 'unasked':
        ask.append(ASK)
    if action.stage == 'frame':
        listed = '; '.join(f"{q['id']} {q['text']}" for q in planned['sub_questions'])
        ask.append({'about': 'question', 'question': f"Is this the right question to research? {run['question']} Sub-questions: {listed}",
                    'record': 'rloom status --confirmed yes   only after the user has said yes in a message. If nobody can answer now: --confirmed no, and carry on; the page then says the question was not confirmed'})
    return {'run_id': run.id, 'question': run['question'], 'stage': action.stage, 'why': action.why, 'depth': run['depth'],
            'round': len(run['audits'] or []), 'may_finish': action.stage == 'check', 'ask_user': ask, 'loose_ends': items,
            'counts': run.report['counts'] if run.report else None, 'problems': planned['problems'], 'capture': capture,
            'paths': {k: str(run.file(k)) for k in run['paths']}}


def review_tasks(run, command):
    """The whole prompt for a separate reader, or '' when nothing waits."""
    held = run.store.view(run.id)
    waiting = review.pending(held, run.report) if run.report else {}
    return review.prompt(run['question'], waiting, command) if waiting else ''


def submit_review(run, text):
    if not run.report:
        raise LoomError('There is no checked draft to review yet. Run `rloom status` first')
    stored, problems = review.submit(run.store, run.id, run.store.view(run.id), run.report, text)
    done = len(run['audits'] or [])
    if stored and (run['reviews'] or [None])[-1] != done:
        run.save(reviews=(run['reviews'] or []) + [done])
    return stored, problems, len(review.pending(run.store.view(run.id), run.report))


def finish(run, net=None, offline=False, draft=None, closing=True, empty=False):
    """Check the report, store it, and write the page. Says what was left undone.

    `closing` is False when a turn merely ended: the user may still be about to answer.
    `empty` allows a page for a run that stopped before anything was written.
    """
    from ..experience.page import render
    from ..experience.view import build_view
    text = run.text('draft') if draft is None else draft
    if not cite.parse(text)[1] and not empty:
        raise LoomError(f"There is no report to finish yet. Write it to {run.file('draft')}")
    planned, items = inspect(run, net, offline, True, draft, empty)
    action = step(run, planned, items)
    missing = []
    if not planned['sub_questions']:
        missing.append('no plan was written')
    if not cite.parse(text)[1]:
        missing.append('the agent stopped before writing a report')
    elif any(i['kind'] == 'unanswered' for i in items):
        missing.append('some sub-questions have no answer')
    if action.stage == 'frame':
        missing.append('the sub-questions were not confirmed')
        if closing:
            run.save(confirmed=False)
    elif action.stage in ('answer', 'research'):
        missing.append('it ended before the planned search rounds were used')
    elif action.stage == 'review' and run['asks'] and not closing:
        missing.append('no separate reader compared the sentences with their quotes')
    run.save(partial='; '.join(missing), stage='check', ended=run.report['ended'], ignored=bool(run['asks'] and not closing), reported=digest(text), capture=recorded(run))
    view = build_view(run.id, run.store)
    run.file('page').write_text(render(view, run['question']), encoding='utf-8')
    return view
