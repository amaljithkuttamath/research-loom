"""What to do when an agent ends its turn: let it go, or ask it once more.

Rules (docs/plan/05-harnesses.md, 3.1): ask only about work of this turn, only about what the agent can do,
never while a person is being asked something, and never without end. Then the page is written as things stand.
"""
import re

from ..proof import cite
from ..records import kv
from . import plan as plans
from .guide import setting
from .run import active, digest, finish, step

TEXT_ASKS = 2  # for sentences that can be fixed in the text
CITED = 3  # this many sentences with evidence make a chat message a report
CLOSING = 'If the user asked you to stop here, or you cannot go on, tell them what was not done and stop. The page will then say so.'


def begin_turn(store, session, turn):
    """Called when a person sends a message. Without this record of the turn, nothing is ever asked."""
    run = active(store, session, exact=True)
    with kv.locked(store.values) as values:
        turns = values.setdefault('turns', {})
        turns.pop(session, None)
        turns[session] = {'turn': turn, 'draft': digest(run.text('draft')) if run else '', 'text': 0, 'unfinished': 0}
        for old in list(turns)[:-50]:
            del turns[old]
        values.setdefault('touched', {}).pop(session, None)


def asks_a_person(message):
    """A question near the end of the last message means the agent is waiting for an answer.

    Question marks in addresses and in headings, which often repeat the research question, do not count.
    """
    message = re.sub(r'https?://\S+|(?m:^\s*#.*$)', ' ', message)
    return bool(re.search(r'[?？؟]', message if len(message) < 1200 else message[-600:]))


def request(run, session, turn, said, can_ask=True):
    """(kind, words to send back) or None. `can_ask` is False when the harness still has work running."""
    values = kv.read(run.store.values)
    mine = values.get('turns', {}).get(session)
    if not can_ask or not mine or mine['turn'] != turn or setting(run.store.root.parent, 'ask_to_finish') == 'never':
        return None
    draft = run.text('draft')
    edited = digest(draft) != mine['draft']
    if run['ended'] and (run['reported'] == digest(draft) or not edited) or not (edited or values.get('touched', {}).get(session) == run.id):
        return None
    if asks_a_person(said):
        return None
    planned = plans.read(run.text('plan'))
    written = bool(cite.parse(draft)[1])
    if written and not checked(run, draft, planned):
        kind, why = 'text', f'The report changed after its last check. Run `rloom status` and do what it says. The report is {run.file("draft")}.'
    else:
        items = run.report['loose_ends'] if written and run.report else []
        action = step(run, planned, items)
        if action.stage in ('frame', 'check'):
            return None
        kind = 'text' if action.stage == 'write' else 'unfinished'
        why = f'{action.why} Next stage: {action.stage}. Run `rloom status` for the list and `rloom guide {action.stage}` for how.'
        if not written and cite.count_cited(said) >= CITED:
            why = f'The report is only in the chat. Write it to {run.file("draft")}, with its evidence, then run `rloom status`.'
    if mine[kind] >= (TEXT_ASKS if kind == 'text' else 1):
        return None
    return kind, f'Research Loom: this research run is not finished. {why} {CLOSING}'


def checked(run, draft, planned):
    last = (run['audits'] or [{}])[-1]
    return last.get('sha') == digest(draft + repr(planned)) or run['reported'] == digest(draft)


def end_turn(run, session, turn, said, can_ask=True):
    """{'ask': text} to send the agent back, {'view': view} when a page was written, or None."""
    asked = request(run, session, turn, said, can_ask)
    if asked:
        with kv.locked(run.store.values) as values:  # counted before asking, so a failure can never ask for ever
            values['turns'][session][asked[0]] += 1
        run.save(asks=(run['asks'] or 0) + 1)
        return {'ask': asked[1]}
    if not can_ask:
        return None
    draft = run.text('draft')
    if not run['ended'] and not cite.count_cited(draft) and cite.count_cited(said) >= CITED:
        draft = said  # the agent answered in the chat and never wrote the file
    mine = kv.read(run.store.values).get('turns', {}).get(session) or {}
    gave_up = not run['ended'] and mine.get('turn') == turn and mine.get('unfinished') and not asks_a_person(said)
    if not cite.parse(draft)[1] and not gave_up or run['reported'] == digest(draft):
        return None
    return {'view': finish(run, offline=True, draft=draft, closing=False, empty=bool(gave_up))}
