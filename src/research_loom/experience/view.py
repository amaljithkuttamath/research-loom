"""Assemble stored records into the one export every page and file is made from. Decides nothing."""
from ..errors import LoomError
from ..proof import review
from ..sources import notices
from ..proof.labels import LABELS, NOTICES, WHERE, headline, reason_text, summary


MARKS = {'single_source': 'Single source. Copies of one article on different sites may be counted twice.'}


def run_lines(run, report):
    """What a reader must know about the whole run. Nothing here comes from the agent's account of itself."""
    if run.get('kind', 'check_only') == 'check_only':
        return []
    out = []
    if run.get('partial'):
        out.append('Partial: ' + run['partial'])
    if run.get('ignored'):
        n = run['asks']
        out.append(f"The agent was asked {n} time{'' if n == 1 else 's'} to finish or fix this run, and stopped without closing it.")
    if run.get('confirmed') is False:
        out.append('Question not confirmed by the person who asked.')
    out += [f"Not answered: {i['text']}" for i in report['loose_ends'] if i['kind'] == 'unanswered']
    if report.get('removed'):
        out.append('Stood in an earlier draft without evidence, since removed or reworded: ' + ' / '.join(' '.join(t.split())[:160] for t in report['removed'][:5]))
    if run.get('assumptions'):
        out.append('Assumed: ' + '; '.join(run['assumptions']))
    out.append({'on': "What the agent's own tools showed it was recorded.", 'partway': "What the agent's own tools showed it was recorded, but only from partway through.",
                'nothing': 'Recording was on, but nothing was recorded during this run.',
                'no_hooks_seen': 'No record of what the agent was shown: hooks have not run here.'}
               .get(run.get('capture'), 'No record of what the agent was shown.'))
    return out


def stray(numbers):
    """Numbers of the sentence that its quotes do not show. They may be worked out, so this is not called an error."""
    if not numbers:
        return []
    source, passage = numbers['source'], [n for n in numbers['passage'] if n not in numbers['source']]
    return ([f"Not in the text Loom read of this source: {', '.join(source)}. It may be worked out from other numbers."] if source else []) + \
        ([f"Not in or near the quoted passage: {', '.join(passage)}. The source has it elsewhere."] if passage else [])


def notice(found):
    """{state, text, address} for one source. Silence from a registry is never worded as a clean bill."""
    if not found or found['state'] == 'not_applicable':
        return {'state': 'not_applicable' if found else 'not_checked', 'address': '',
                'text': 'Retractions: not looked up, because the page names no journal paper.' if found else 'Retraction not checked.'}
    day = found['checked_at'][:10]
    if found['state'] == 'could_not_check':
        why = 'Crossref has no record of this paper' if found['reason'] == 'not_in_crossref' else 'the registry did not answer'
        return {'state': 'could_not_check', 'address': '', 'text': f'Retraction could not be checked: {why}.'}
    if found['state'] == 'none_recorded':
        return {'state': 'none_recorded', 'address': '', 'text': f'No retraction recorded in Crossref as of {day}.'}
    wanted = notices.RETRACTED if found['state'] == 'retracted' else notices.CONCERN
    item = max((n for n in found['notices'] if n['type'] in wanted), key=lambda n: (bool(n['address']), n['date']))
    by = {'publisher': 'publisher', 'retraction-watch': 'Retraction Watch', 'pubmed': 'PubMed', 'title': "the paper's title"}.get(item['source'], item['source'])
    name = 'Partly retracted' if item['type'] == 'partial_retraction' else 'Retracted' if found['state'] == 'retracted' else 'Expression of concern'
    return {'state': found['state'], 'address': item['address'], 'text': f"{name}{', ' + item['date'] if item['date'] else ''} (recorded by {by})."}


def notice_lines(records, claims):
    keys = {}
    for record in records:
        found = record.get('retraction') or {}
        if found.get('state', 'not_applicable') != 'not_applicable':
            keys[record['key']] = (record['title'] or record['address']).rstrip('.'), found['state']
    out = [f"{'Retracted' if state == 'retracted' else 'Under an expression of concern'}: {title}" for title, state in keys.values() if state in NOTICES]
    n = sum(bool(c['notice']) for c in claims)
    if out:
        out[-1] += f". {n} sentence{' cites' if n == 1 else 's cite'} {'it' if len(out) == 1 else 'these papers'}."
    failed = sum(state == 'could_not_check' for _, state in keys.values())
    if keys:
        out.append(f"Looked for retraction notices on {len(keys)} cited paper{'' if len(keys) == 1 else 's'}" + (f'; {failed} could not be checked.' if failed else '.'))
    return out


def build_view(run_id, store):
    held = store.view(run_id)
    if not held['Report']:
        raise LoomError(f'Run {run_id} has no report yet')
    report = max(held['Report'].values(), key=lambda r: r['at'])
    checks = {}
    for check in held['Check'].values():
        if check['subject_id'] in held['Claim'] and check['subject_rev'] != held['Claim'][check['subject_id']]['rev'] and check['kind'] in ('quote_located', 'nearest_passage'):
            continue  # about an earlier wording
        checks.setdefault(check['subject_id'], []).append(check)
    cited = report.get('source_ids', list(held['Source']))  # an earlier draft may have cited others
    names = {record_id: f'S{n}' for n, record_id in enumerate((i for i in held['Source'] if i in cited), 1)}
    second = review.opinions(held, report)
    claims = []
    for claim_id in report['claim_ids']:
        claim, state = held['Claim'][claim_id], report['states'][claim_id]
        rows = []
        for row in claim['evidence']:
            check = next((c for c in checks.get(claim_id, []) if c.get('evidence_n') == row['n']), None)
            rows.append({'route': row['route'], 'quote': row['quote'], 'address': row['cited_address'],
                         'passage': row.get('passage_id'), 'source': names.get(row.get('source_id')),
                         'state': check['value'] if check else None, 'where': WHERE.get(check['where'], '') if check else '',
                         'reason': reason_text(check['reason_code'], check['part']) if check and check['reason_code'] else '',
                         'notes': check['notes'] if check else []})
        near = next((c['passage_ids'][0] for c in checks.get(claim_id, []) if c['kind'] == 'nearest_passage'), None)
        opinion = second.get(claim_id)
        claims.append({'opinion': {'value': opinion['value'], 'concern': review.CONCERNS.get(opinion['value'], ''), 'detail': review.DETAIL if opinion['value'] == 'partly' else '', 'points': opinion['points'], 'notes': opinion['notes']} if opinion else None,
                       'n': claim['n'], 'text': claim['text'], 'span': claim['span'], 'state': state['state'], 'reason': state['reason'], 'marks': [MARKS[m] for m in state['marks'] if m in MARKS] + stray(state.get('numbers')),
                       'notice': next((NOTICES[m] for m in state['marks'] if m in NOTICES), ''),
                       'evidence': rows, 'nearest': near, 'from': [held['Claim'][i]['n'] for i in claim['from_claims'] if i in held['Claim']]})
    passages = {p['id']: {'text': p['text'], 'before': p['before'], 'after': p['after'], 'source': names[p['source_id']],
                          'label': p['position']['label']} for p in held['Passage'].values() if p['source_id'] in names}
    sources = {}
    for record in (held['Source'][i] for i in names):
        short = next((p for p in record['parts'] if p['level'] != 'full'), None)
        reason = record['reason'] or (short['reason'] if short else '')
        sources[names[record['id']]] = {
            'key': record['key'], 'address': record['address'], 'title': record['title'], 'route': record['route'],
            'origin': record['origin'], 'complete': record['complete'], 'read': bool(record['text_sha256']),
            'reason': reason_text(reason, short['label'] if short else '') if reason else '', 'detail': record['detail'],
            'pages': sum(p['kind'] == 'page' for p in record['parts']), 'fetched_at': record['fetched_at'], 'notice': notice(record.get('retraction'))}
    asked = sum(o['value'] in review.CONCERNS for o in second.values())
    lacking = sum(o['value'] == 'partly' for o in second.values())
    lines = notice_lines([held['Source'][i] for i in names], claims) + run_lines(held['Run'].get(run_id, {}), report)
    lines.append(f"An AI reader compared {len(second)} of {sum(s['state'] == 'located' for s in report['states'].values())} sentences that have a located quote with their passages, and questions {asked or 'none'}. " + (f'In {lacking} more, the quote does not show every detail. ' if lacking else '') +
                 'This is an opinion, and it can be wrong. It should be another agent than the writer; Loom cannot confirm that it was. Conclusions and limits were not read.' if second else
                 'Support was not reviewed. Loom looks for the quoted words; it does not judge whether they back the sentence.')
    if report['ended'] == 'checked_offline':
        lines.append('Checked against stored text only.')
    return {'view_schema': 1, 'run': run_id, 'at': report['at'], 'markdown': report['markdown'], 'blocks': report['blocks'],
            'headline': headline(report['counts']), 'summary': summary(report['counts']) + (f" The AI reader questions {asked} sentence{'' if asked == 1 else 's'}." if asked else ''), 'counts': report['counts'],
            'claims': claims, 'passages': passages, 'sources': sources, 'header_lines': lines, 'loose_ends': sum(i['fixable'] for i in report['loose_ends']),
            'question': held['Run'].get(run_id, {}).get('question', ''),
            'labels': {k: {'name': v[0], 'meaning': v[1], 'mark': v[2], 'tone': v[3]} for k, v in LABELS.items()}}
