"""Assemble stored records into the one export every page and file is made from. Decides nothing."""
from ..errors import LoomError
from ..proof.labels import LABELS, WHERE, headline, reason_text, summary


def build_view(run_id, store):
    held = store.view(run_id)
    if not held['Report']:
        raise LoomError(f'Run {run_id} has no report yet')
    report = max(held['Report'].values(), key=lambda r: r['at'])
    checks = {}
    for check in held['Check'].values():
        checks.setdefault(check['subject_id'], []).append(check)
    names = {record_id: f'S{n}' for n, record_id in enumerate(held['Source'], 1)}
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
        claims.append({'n': claim['n'], 'text': claim['text'], 'span': claim['span'], 'state': state['state'], 'reason': state['reason'],
                       'evidence': rows, 'nearest': near, 'from': [held['Claim'][i]['n'] for i in claim['from_claims'] if i in held['Claim']]})
    passages = {p['id']: {'text': p['text'], 'before': p['before'], 'after': p['after'], 'source': names[p['source_id']],
                          'label': p['position']['label']} for p in held['Passage'].values()}
    sources = {}
    for record in held['Source'].values():
        short = next((p for p in record['parts'] if p['level'] != 'full'), None)
        reason = record['reason'] or (short['reason'] if short else '')
        sources[names[record['id']]] = {
            'key': record['key'], 'address': record['address'], 'title': record['title'], 'route': record['route'],
            'origin': record['origin'], 'complete': record['complete'], 'read': bool(record['text_sha256']),
            'reason': reason_text(reason, short['label'] if short else '') if reason else '', 'detail': record['detail'],
            'pages': sum(p['kind'] == 'page' for p in record['parts']), 'fetched_at': record['fetched_at']}
    lines = ['Support was not reviewed. Loom looks for the quoted words; it does not judge whether they back the sentence.']
    if report['ended'] == 'checked_offline':
        lines.append('Checked against stored text only.')
    return {'view_schema': 1, 'run': run_id, 'at': report['at'], 'markdown': report['markdown'], 'blocks': report['blocks'],
            'headline': headline(report['counts']), 'summary': summary(report['counts']), 'counts': report['counts'],
            'claims': claims, 'passages': passages, 'sources': sources, 'header_lines': lines, 'loose_ends': len(report['loose_ends']),
            'labels': {k: {'name': v[0], 'meaning': v[1], 'mark': v[2], 'tone': v[3]} for k, v in LABELS.items()}}
