"""Facts about a draft that belong to the question, not to one quote. All by code."""
from ..sources.address import canonical, is_work
from urllib.parse import urlsplit


def facts(claims, sub_questions, primary):
    """`claims` is [(id, claim, state)]. Returns loose-end items."""
    out = []
    keyed = [c for c in claims if c[1].key]
    if sub_questions and not keyed:
        out.append(item('missing_heading', 'answer', 'The draft has no "Answer" heading with sentences under it.', 'add_heading', True))
    own = [c for _, c, state in keyed if state not in ('limit', 'background', 'pending')]
    quoted = sum(bool(c.evidence) for c in own)
    if len(own) > 1 and quoted * 2 < len(own):
        out.append(item('answer_unquoted', 'answer', f'Only {quoted} of {len(own)} sentences under Answer carry a quote. Where one reports what a source found, repeat the mark of that finding.', 'cite', True))
    answered = {c.sub_question for _, c, _ in claims if c.sub_question}
    for question in sub_questions:
        alone = len(sub_questions) == 1 and keyed
        if question['id'] not in answered and not alone:
            out.append(item('unanswered', question['id'], f"{question['id']} has nothing under its heading: {question['text']}", 'search_again'))
    trusted = {canonical(u)[0] for u in primary}
    for claim_id, claim, state in keyed:
        if claim.kind != 'from_source' or state in ('no_evidence', 'source_only'):
            continue
        keys = {canonical(a)[0]: a for e in claim.evidence for a in e.addresses[:1]}
        # two papers are two sources wherever they are hosted; two ordinary pages of one site are one
        origins = {key if is_work(key) else (urlsplit(a).hostname or '').removeprefix('www.') for key, a in keys.items()}
        if len(origins) < 2 and not trusted & set(keys):
            out.append(item('single_source', claim_id, 'This answer rests on one source.', 'search_again', n=claim.n, key=True))
    return out


def item(kind, subject, text, move, fixable=False, n=None, key=False):
    return {'kind': kind, 'subject_id': subject, 'text': text, 'next_move': move, 'fixable': fixable, 'n': n, 'key': key}
