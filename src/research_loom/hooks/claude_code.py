"""Claude Code hooks. SessionStart tells the agent the command; Stop checks the draft and writes the page.

A hook must never break a session: any error ends it silently (set LOOM_DEBUG to see why).
"""
import json
import os
from pathlib import Path
import sys

SRC = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(SRC))
CITED = 3  # this many sentences with evidence make a chat message a report


def heartbeat(project):
    """Shows later that hooks do run here. Silence from an untrusted hook looks like success otherwise."""
    runs = Path(project) / '.research-loom' / 'runs'
    if runs.is_dir():
        (runs / '.hooks').touch()


def session_start(event):
    return {'hookSpecificOutput': {'hookEventName': 'SessionStart', 'additionalContext':
            f'Research Loom is installed. Where its skills say `rloom`, run: python3 "{SRC / "rloom.py"}"'}}


def stop(event):
    from research_loom.records.store import Store, find_project
    project = find_project(os.environ.get('CLAUDE_PROJECT_DIR') or event.get('cwd') or '.')
    if not project:
        return None
    heartbeat(project)
    from research_loom.engine import run as engine
    from research_loom.proof.cite import count_cited
    run = engine.active(Store(project), event.get('session_id') or '', exact=True)
    if run is None or event.get('background_tasks'):
        return None
    draft = run.text('draft')
    said = event.get('last_assistant_message') or ''
    if not run['ended'] and not count_cited(draft) and count_cited(said) >= CITED:
        draft = said  # the agent answered in the chat and never wrote the file
    if not draft.strip() or run['reported'] == engine.digest(draft):
        return None
    view = engine.finish(run, offline=True, draft=draft, closing=False)
    return {'systemMessage': f"Research Loom: {view['headline']}. Page: {run.file('page').as_uri()}"}


def main():
    try:
        event = json.loads(sys.stdin.buffer.read().decode('utf-8', 'replace'))
        out = {'SessionStart': session_start, 'Stop': stop}[event['hook_event_name']](event)
        if out:
            print(json.dumps(out))
    except Exception as error:  # noqa: BLE001
        if os.environ.get('LOOM_DEBUG'):
            print(f'research loom: {error!r}', file=sys.stderr)


if __name__ == '__main__':
    main()
    sys.exit(0)
