"""The operations. Python, the command line and later the other harnesses all call these."""
from pathlib import Path
import tempfile

from .errors import LoomError


class CheckedReport:
    """What `check` returns: plain data in `.data`, a page from `.html()`."""

    def __init__(self, view, name):
        self.data, self.name = view, name

    def html(self):
        from .experience.page import render
        return render(self.data, self.name)

    def save(self, path):
        Path(path).write_text(self.html(), encoding='utf-8')
        return Path(path)

    def _repr_html_(self):  # a notebook shows the page itself
        import html
        return f'<iframe srcdoc="{html.escape(self.html())}" style="width:100%;height:760px;border:0"></iframe>'

    def __repr__(self):
        return f"<{self.data['headline']}. {self.data['summary']}>"


def check(markdown, project=None, *, offline=False, name='Report', net=None):
    """Check a finished markdown report: open every cited source and look for each quoted passage.

    Results are kept in the project's `.research-loom` folder when there is one, otherwise nowhere.
    """
    from .experience.view import build_view
    from .proof.check import run
    from .records.store import FOLDER, Store, find_project
    from .sources.net import Net, offline as told_offline
    if not isinstance(markdown, str) or not markdown.strip():
        raise LoomError('The report is empty')
    offline = offline or told_offline()
    if project is not None and not Path(project).is_dir():
        raise LoomError(f'{project} is not a folder')
    home = find_project(project or '.') or project
    if home is None and offline:
        raise LoomError(f'An offline check needs a project with a {FOLDER} folder that holds stored sources')
    with tempfile.TemporaryDirectory() as spare:
        store = Store(home or spare).create()
        from loom_capture.record import Ledger
        ledger = Ledger(home or spare)
        run_id = run(markdown, store, net or Net(), ledger.events()[0], ledger.read, offline)
        view = build_view(run_id, store)
    view['stored_in'] = str(store.runs / run_id) if home else None
    return CheckedReport(view, name)


def start(question, project='.', *, kind='brief', depth='auto', goal=None):
    """Open a research run and say what to do first."""
    from .engine import run
    return run.status(run.start(question, project, kind, depth, goal))


def status(project='.', run_id=None, *, plan=None, draft=None, answers=None, confirmed=None, offline=False, net=None):
    """What the current run still needs. Reads the plan and draft files again each time."""
    from .engine import run
    return run.status(run.find(project, run_id), net, plan, draft, answers, confirmed, offline)


def report(project='.', run_id=None, *, offline=False, net=None):
    """Finish the run: check the report, store it, write the page."""
    from .engine import run
    held = run.find(project, run_id)
    result = CheckedReport(run.finish(held, net, offline), held['question'])
    result.page = held.file('page')
    result.ask = run.ASK if held['capture'] == 'unasked' else None
    return result


def run_id(project='.', run_id=None):
    from .engine import run
    return run.find(project, run_id).id


def review_tasks(project='.', run_id=None, *, command='rloom submit-review -'):
    """The complete prompt for a separate reader of the sentences, for a fresh model call. '' when nothing waits."""
    from .engine import run
    return run.review_tasks(run.find(project, run_id), command)


def submit_review(text, project='.', run_id=None):
    """Store the reader's answer. Returns {'stored', 'problems', 'left'}."""
    from .engine import run
    return dict(zip(('stored', 'problems', 'left'), run.submit_review(run.find(project, run_id), text)))


def guide(stage, project='.'):
    """Instructions for one stage."""
    from .engine.guide import guide as read
    from .engine import run
    from .records.store import Store, find_project
    home = find_project(project)
    held = run.active(Store(home), run.session()) if home else None
    return read(stage, home or project, held['goal'] if held else None)


def consent(project='.', *, capture):
    """Keep the user's answer about recording what tools show the agent. Asked once per project."""
    from .engine import run
    return run.capture_state(run.consent(project, capture))


OPS = {'start': start, 'status': status, 'guide': guide, 'check': check, 'report': report, 'consent': consent, 'review_tasks': review_tasks, 'submit_review': submit_review}
