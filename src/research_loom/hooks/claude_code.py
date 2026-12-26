"""Claude Code hooks. SessionStart tells the agent the command; UserPromptSubmit notes where a turn begins;
Stop sends an unfinished run back a limited number of times, then checks the draft and writes the page.

A hook must never break a session: any error ends it silently (set LOOM_DEBUG to see why).
"""
import json
import os
from pathlib import Path
import sys

SRC = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(SRC))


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
    from research_loom.engine.ending import end_turn
    session = event.get('session_id') or ''
    run = engine.active(Store(project), session, exact=True)
    if run is None:
        return None
    done = end_turn(run, session, event.get('prompt_id') or '', event.get('last_assistant_message') or '', can_ask=not event.get('background_tasks'))
    if done is None:
        return None
    if 'ask' in done:
        return {'decision': 'block', 'reason': done['ask']}
    return {'systemMessage': f"Research Loom: {done['view']['headline']}. Page: {run.file('page').as_uri()}"}


def prompt(event):
    from research_loom.records.store import Store, find_project
    project = find_project(os.environ.get('CLAUDE_PROJECT_DIR') or event.get('cwd') or '.')
    if project:
        from research_loom.engine.ending import begin_turn
        begin_turn(Store(project), event.get('session_id') or '', event.get('prompt_id') or '')


def main():
    try:
        event = json.loads(sys.stdin.buffer.read().decode('utf-8', 'replace'))
        out = {'SessionStart': session_start, 'UserPromptSubmit': prompt, 'Stop': stop}[event['hook_event_name']](event)
        if out:
            print(json.dumps(out))
    except Exception as error:  # noqa: BLE001
        if os.environ.get('LOOM_DEBUG'):
            print(f'research loom: {error!r}', file=sys.stderr)


if __name__ == '__main__':
    main()
    sys.exit(0)
