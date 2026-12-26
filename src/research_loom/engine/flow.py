"""The one place that decides the next step. Pure functions over what the records already say."""
from collections import namedtuple

Action = namedtuple('Action', 'stage why')
ROUNDS = {'quick': 1, 'standard': 2, 'deep': 3}  # research rounds after the first draft; untested numbers
REVIEWS = 2
FIXES = 2  # further rounds for wording only
NEEDS_RESEARCH = {'unanswered', 'single_source'}


def depth_for(asked, sub_questions):
    if asked != 'auto':
        return asked
    return 'quick' if len(sub_questions) <= 1 else 'standard' if len(sub_questions) <= 4 else 'deep'


def must_confirm(depth, setting):
    return depth == 'deep' or setting == 'always'


def stalls(audits):
    """How many audits in a row brought nothing new: no new source, no newly located quote, no gap closed."""
    count = 0
    for before, after in zip(audits, audits[1:]):
        better = after['cited'] > before['cited'] or after['located'] > before['located'] or after['open'] < before['open']
        count = 0 if better else count + 1
    return count


def next_action(sub_questions, depth, needs_yes, audits, items, unread=0, reviews=()):
    if not sub_questions:
        return Action('plan', 'There is no plan with sub-questions yet.')
    if needs_yes:
        return Action('frame', 'The question and sub-questions need a yes from the user before searching.')
    if not audits:
        return Action('answer', 'There is no draft yet.')
    done, cap, stuck = len(audits), ROUNDS[depth], stalls(audits)
    # A sentence with no evidence under Answer is a question for the search, not for the wording.
    gaps = [i for i in items if i['kind'] in NEEDS_RESEARCH or i['key'] and i['kind'] in ('no_evidence', 'could_not_check')]
    fixable = [i for i in items if i['fixable'] and not i['kind'].startswith('review_')]
    if gaps and done <= cap and stuck < 2:
        if stuck:
            return Action('research', 'The last round added nothing new. Change the approach: other terms, another kind of source, or another period.')
        return Action('research', f'{len(gaps)} open point{"s" if len(gaps) != 1 else ""} need more evidence (round {done} of {cap}).')
    if fixable and done <= cap + FIXES and stuck < 2:
        return Action('write', f'{len(fixable)} sentence{"s" if len(fixable) != 1 else ""} can still be fixed in the text.')
    # The second reader comes last, because every rewording would need it again. One rewrite after each reading, two readings at most.
    if [i for i in items if i['kind'].startswith('review_')] and reviews and done == reviews[-1]:
        return Action('write', 'A separate reader questions some sentences. Fix what is right in it, then run `rloom status`; if you disagree with all of it, run `rloom report`.')
    if unread and len(reviews) < REVIEWS:
        return Action('review', f'{unread} sentence{"s" if unread != 1 else ""} with a located quote still need{"" if unread != 1 else "s"} a separate reader. If you cannot start another agent, run `rloom report`.')
    return Action('check', 'Finish: run `rloom report`. What is still open will be listed on the page.')
