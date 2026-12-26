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


OPS = {'check': check}
