"""Check every quote in a report against the text of the source beside it. No model takes part."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
import re
import secrets
import threading

from ..redact import clean_url, redact
from ..sources.address import canonical, is_work, version
from ..sources.load import Copy, Part, as_record, from_events, from_response, plain_markdown
from ..sources import notices
from ..sources.versions import copies as other_copies, linked
from ..records.store import now, passage_id, source_id
from . import cite, numbers
from .labels import FIXABLE, NOTICES, WEAKEST, reason_text
from .match import Stream, closest, locate, long_enough, words

CHECKER = {'name': 'quote_located', 'version': 1}
CLOSE = 0.3
CONTEXT = 300
SAME = .8  # share of words two drafts of one sentence have in common
MOVES = {'no_evidence': 'cite', 'source_only': 'requote', 'wording_differs': 'requote', 'other_source': 'requote', 'not_located': 'requote',
         'conclusion_unresolved': 'cite', 'could_not_check': 'none'}


@dataclass
class Result:
    state: str
    where: str = ''
    reason: str = ''
    part: str = ''
    copy: Copy = None
    span: tuple = ()
    tier: str = ''
    notes: list = field(default_factory=list)
    share: float = 0
    address: str = ''  # the source the reason is about, when it is not the nearest one


class Shelf:
    """Every text Loom has for the works a report cites."""

    def __init__(self, net, events=(), read=None, stored=None, offline=False, recent=None):
        self.recent = recent or {}  # what this run already fetched: {key: source records}
        self.net, self.events, self.read, self.stored, self.offline = net, list(events), read, stored or {}, offline
        self.held, self.more, self.streams, self.lock = {}, {}, {}, threading.Lock()

    def load(self, address):
        """Texts of the cited address itself, plus what the agent's own tool returned for it."""
        key = canonical(address)[0]
        if self.offline:
            found = [self.restore(r) for r in self.stored.get(key, [])]
            found = [c for c in found if c] or [Copy(address, key, reason='offline')]
        else:
            held = [r for r in self.recent.get(key, []) if r['origin'] == 'loom_fetch' and (r['address'] == clean_url(address) or r['route'] != 'cited')]
            found = [c for c in map(self.restore, held) if c]
            try:
                if not any(c.route == 'cited' for c in found):
                    found.append(from_response(self.net.get(address)))
            except Exception as error:  # one odd page must not lose the whole report
                found = [Copy(address, key, reason='unreadable_page', detail=type(error).__name__)]
        with self.lock:  # a work can be cited by several addresses
            held = self.held.setdefault(key, [])
            held += found
            if not any(c.origin == 'harness_event' for c in held):
                held += from_events(key, address, self.events, self.read)

    def load_more(self, address):
        key, found = canonical(address)[0], []
        if (key, version(address)) in self.more or any(r['route'] != 'cited' for r in self.recent.get(key, [])):
            return
        # arXiv and Europe PMC hand out the full text themselves, so their cover pages need no link followed
        pages = [c for c in self.held.get(key, []) if not key.startswith(('arxiv:', 'pmc:')) and c.route == 'cited' and c.origin == 'loom_fetch' and c.identity.get('pdfs')]
        try:
            for source in () if self.offline else [linked(p, self.net) for p in pages] + [other_copies(address, key, self.net)]:
                for copy in source:
                    if copy.text:
                        copy.key = key
                        found.append(copy)
                if any(c.route == 'linked_pdf' and c.fetch.get('declared') and c.complete for c in found):
                    break  # the paper itself was read from start to end
        except Exception:  # an extra copy is a bonus; the cited page keeps its own reason
            pass
        self.more[key, version(address)] = found

    def register(self, key):
        """Ask the registries about a cited paper, once a month at most."""
        held = self.held.get(key, [])
        found = next((c.retraction for c in held if c.retraction), {})
        if notices.stale(found) and not self.offline:
            try:
                found = notices.look_up(key, next((c.identity for c in held if c.identity.get('citation_doi')), {}), self.net)
            except Exception as error:  # an odd answer from a registry must not lose the report
                found = notices._answer('could_not_check', reason=type(error).__name__)
        for copy in self.copies_of(key):
            copy.retraction = found

    def restore(self, record):
        text = (self.stored or self.recent)['read'](record['text_sha256'])
        if not text and (record['text_sha256'] or record['reason'] in ('', 'fetch_failed', 'offline')):
            return None  # deleted, or a failure worth trying again
        return Copy(record['address'], record['key'], text, [Part(**p) for p in record['parts']], record.get('markers'),
                    record.get('title', ''), record['route'], record['origin'], record['reason'], record['detail'],
                    record.get('fetch') or {}, record.get('identity') or {}, record.get('retraction') or {})

    def copies(self, address):
        return self.copies_of(canonical(address)[0])

    def copies_of(self, key):
        return self.held.get(key, []) + [c for (k, _), found in self.more.items() if k == key for c in found]

    def whole(self, address):
        """A copy Loom read from start to end, of the version cited here."""
        return next((c for c in self.copies(address) if c.complete and c.origin == 'loom_fetch' and version(c.address) == version(address)
                     and (c.route != 'linked_pdf' or c.fetch.get('declared'))), None)

    def stream(self, copy):
        if id(copy) not in self.streams:
            self.streams[id(copy)] = Stream(copy.text, copy.markers)
        return self.streams[id(copy)]

    def find(self, quote, address):
        """Best located result: Loom's own copy of the cited page first, then other copies, then the harness's."""
        def cited(copy):
            return copy.route == 'cited' and (not is_work(copy.key) or clean_url(copy.address) == clean_url(address))
        found = sorted(self.copies(address), key=lambda c: (c.origin != 'loom_fetch', not cited(c)))
        for copy in found:
            hit = locate(quote, self.stream(copy)) if copy.text else None
            if hit:
                where = 'cited_source' if cited(copy) else 'linked_document' if copy.route == 'linked_pdf' else 'other_version'
                if copy.origin != 'loom_fetch':
                    own = any(c.text for c in found if c.origin == 'loom_fetch')
                    where = 'harness_copy_only' if own else 'harness_copy_only_fetch_failed'
                return Result('located', where, copy=copy, span=(hit.start, hit.end), tier=hit.tier, notes=hit.notes)
        return None


def judge(evidence, shelf, everything):
    """State of one quote. An absence is only reported when a whole text was searched."""
    quote, cited = redact(evidence.quote)[0], evidence.addresses
    if not long_enough(quote, cited=bool(cited)):
        return Result('could_not_check', reason='too_short')
    typed = quote
    for quote in dict.fromkeys((typed, plain_markdown(typed))):  # the report's own bold or code marks are not words
        for address in cited:
            hit = shelf.find(quote, address)
            if hit:
                if canonical(address)[0] != canonical(cited[0])[0]:
                    hit.where = 'cited_beside'
                return hit
    read = [shelf.whole(address) for address in cited]
    whole = read[0] if read and all(read) else None
    # Words seen elsewhere say nothing about a cited source that Loom could not read in full.
    elsewhere = []
    if long_enough(quote, cited=False):
        for address in everything:
            hit = None if canonical(address)[0] in {canonical(a)[0] for a in cited} else shelf.find(quote, address)
            if hit and cited and not whole:
                elsewhere = ['also_elsewhere']
                break
            if hit:
                hit.state, hit.where = ('other_source', '') if cited else ('located', 'elsewhere_in_report')
                return hit
    if not cited:
        return Result('could_not_check', reason='no_address')
    best = Result('not_located')
    for address in cited[:3]:
        for copy in shelf.copies(address):
            share, start, end = closest(quote, copy.text)
            if share > best.share:
                best = Result('wording_differs', copy=copy, span=(start, end), share=share)
    if best.share >= CLOSE:
        return best
    if whole:
        return Result('not_located', copy=whole)
    unread = cited[read.index(None)]
    own = shelf.copies(unread)  # the first cited source that was not read in full
    reason, part = next((c.shortfall() for c in own if c.origin == 'loom_fetch' and c.shortfall()[0]), ('fetch_failed', ''))
    if reason in ('landing', 'linked_document_not_read') and any(c.route == 'linked_pdf' for c in own):
        reason = 'linked_document_searched'
    return Result('could_not_check', reason=reason, part=part, notes=elsewhere, address=unread, copy=own[0] if own and own[0].text else None)


def nearest(sentence, copies):
    """The paragraph sharing most of the sentence's rarer words. Shown as a pointer, never as evidence."""
    wanted = {w.lower() for w in words(cite.LINK.sub(' ', sentence)) if len(w) > 3 or any(c.isdigit() for c in w)}
    best = (0, None, ())
    for copy in copies:
        found, counts = [], {}
        for m in re.finditer(r'[^\n]{40,}(?:\n[^\n]+){0,4}', copy.text):
            here = wanted & {w.lower() for w in words(m[0])}
            found.append((here, m.span()))
            for word in here:
                counts[word] = counts.get(word, 0) + 1
        for here, span in found:
            score = sum(1 / counts[w] ** .5 for w in here)
            if len(here) >= 3 and score > best[0]:
                best = (score, copy, span)
    return best[1:] if best[1] else None


def run(markdown, store, net, events=(), read=None, offline=False, run_id=None, final=True, facts=None):
    """Check a report and store the result. Returns the run id.

    Inside a research run, pass its id: pages it already fetched are reused and sentences keep their identity.
    `facts` turns the checked sentences into the engine's own loose ends, which are stored beside the quote checks.
    """
    parsed, claims = cite.parse(markdown)
    earlier = store.view(run_id) if run_id else None
    order, fetch = {}, {}
    for claim in claims:
        for evidence in claim.evidence:
            for address in evidence.addresses:
                key = canonical(address)[0]
                order.setdefault(key, address)
                # One page has one key, but a work has several addresses and versions, and one may be blocked.
                fetch.setdefault((key, clean_url(address) if is_work(key) and not offline else ''), address)
    stored = {**store.stored_copies(), 'read': store.text} if offline else None
    recent = {'read': store.text} if earlier else {}
    for record in earlier['Source'].values() if earlier else ():
        recent.setdefault(record['key'], []).append(record)
    shelf = Shelf(net, events, read, stored, offline, recent)
    everything = list(order.values())
    rows = [(claim, evidence) for claim in claims for evidence in claim.evidence]
    with ThreadPoolExecutor(8) as pool:
        list(pool.map(shelf.load, fetch.values()))
        need = {}
        for _, evidence in rows:
            if evidence.route == 'typed_quote' and evidence.addresses and not any(shelf.find(redact(evidence.quote)[0], a) for a in evidence.addresses):
                for address in evidence.addresses[:3]:
                    need[canonical(address)[0], version(address)] = address
        list(pool.map(shelf.load_more, need.values()))
        list(pool.map(shelf.register, order))
    run_id = run_id or store.new_run(question='', kind='check_only', stage='check', harness='', partial=False)
    writer = Writer(store, run_id, shelf, earlier)
    before = Earlier(earlier)
    shown, removed = redact(markdown)

    def place(at):  # offsets into the text that is stored, which has any secrets taken out
        return min(len(redact(markdown[:at])[0]), len(shown)) if removed else at
    by_claim = {}
    states, named = {}, [before.match(claim) for claim in claims]  # first, because an answer points to sentences below it
    ids = [claim_id for claim_id, _ in named]
    for claim, (claim_id, rev) in zip(claims, named):
        results, evidence_rows = [], []
        for n, evidence in enumerate(claim.evidence, 1):
            row = {'n': n, 'route': evidence.route, 'quote': redact(evidence.quote)[0],
                   'cited_address': clean_url(evidence.addresses[0]) if evidence.addresses else None, 'span': evidence.span,
                   'passage_id': None, 'tier': None}
            if evidence.route == 'typed_quote':
                result = judge(evidence, shelf, everything)
                results.append((n, result))
                row.update(writer.result(result), tier=result.tier or None)
                if result.address:
                    row['cited_address'] = clean_url(result.address)
            else:
                writer.held(evidence.addresses[0])
            evidence_rows.append(row)
        by_claim[claim_id] = [r for _, r in results]
        state = claim_state(claim, [r.state for _, r in results])
        store.add(run_id, 'Claim', claim_id, by='model', run_id=run_id, n=claim.n, text=redact(claim.text)[0], block=claim.block,
                  span={'start': place(claim.start), 'end': place(claim.end)}, kind=claim.kind, evidence=evidence_rows,
                  from_claims=[ids[n - 1] for n in claim.parents if n <= len(ids)], rev=rev, section=claim.section, key=claim.key,
                  sub_question_id=claim.sub_question or None)
        for n, result in results:
            store.add(run_id, 'Check', f'k-{claim_id[2:]}-{n}', rev=rev, subject_id=claim_id, subject_rev=rev, kind='quote_located',
                      value=result.state, where=result.where, reason_code=result.reason or None, part=result.part,
                      evidence_n=n, notes=result.notes, share=round(result.share, 2), checker=CHECKER)
        if state == 'source_only':
            near = nearest(claim.text, [c for e in claim.evidence for c in shelf.copies(e.addresses[0]) if c.text])
            if near:
                store.add(run_id, 'Check', f'k-{claim_id[2:]}-near', rev=rev, subject_id=claim_id, subject_rev=rev, kind='nearest_passage',
                          value='found', passage_ids=[writer.passage(near[0], *near[1])], checker=CHECKER)
        weakest = next((r for _, r in results if r.state == state), None)
        states[claim_id] = {'state': state, 'where': weakest.where if weakest else '',
                            'reason': reason_text(weakest.reason, weakest.part) if weakest and weakest.reason else '', 'marks': []}
    for claim, claim_id in zip(claims, ids):
        if states[claim_id]['state'] == 'conclusion' and not grounded(claim, claims):
            states[claim_id].update(state='conclusion_unresolved', reason='nothing it points to has evidence')
        elif states[claim_id]['state'] == 'limit' and not cite.states_a_limit(claim.text):
            states[claim_id].update(state='no_evidence', reason='marked as a limit, but it states a finding')
    for claim, claim_id in zip(claims, ids):
        states[claim_id].update(marks=marks(claim, shelf), numbers=stray(claim, states[claim_id]['state'], by_claim[claim_id], shelf))
    counts = tally(states, writer.values)
    ended = 'checked_offline' if offline else 'checked'
    found = facts([(i, c, states[i]['state']) for i, c in zip(ids, claims)]) if facts else []
    turn = before.report + 1
    removed_open = before.removed + [c['text'] for i, c in before.claims.items() if before.states[i]['state'] in FIXABLE]
    for n, fact in enumerate(found):
        store.add(run_id, 'Check', f'k-{turn}-{n}-{fact["kind"]}', subject_id=fact['subject_id'], subject_rev=turn, kind=fact['kind'],
                  value='fail', note=fact['text'], checker={'name': 'engine', 'version': 1})
        if fact['subject_id'] in states:
            states[fact['subject_id']]['marks'].append(fact['kind'])
    store.add(run_id, 'Report', 'rep-' + run_id[2:], rev=turn, run_id=run_id, final=final, markdown=shown, claim_ids=ids, states=states,
              counts=counts, ended=ended, loose_ends=loose_ends(ids, claims, states) + found, source_ids=sorted(writer.used),
              removed=[t for t in dict.fromkeys(removed_open) if t not in {redact(c.text)[0] for c in claims}],
              blocks=[{'type': b.type, 'start': place(b.at(0)), 'end': place(b.at(len(b.text) - 1) + 1)} for b in parsed if b.text])
    return run_id


def marks(claim, shelf):
    """Notices about the papers a sentence cites, worst first."""
    found = {c.retraction.get('state') for e in claim.evidence for a in e.addresses for c in shelf.copies(a)}
    return [state for state in ('retracted', 'concern') if state in found]


def stray(claim, state, results, shelf):
    """Numbers of a located sentence that its passages lack, and those that its sources lack altogether."""
    if state != 'located':
        return {}
    text = cite.bare(claim.text)
    passages = [r.copy.text[max(0, r.span[0] - CONTEXT):r.span[1] + CONTEXT] for r in results]
    absent = numbers.missing(text, passages)
    if not absent:
        return {}
    whole = [f'{c.text} {c.title} {c.address}' for r in results for c in shelf.copies_of(r.copy.key)]
    return {'passage': absent, 'source': [n for n in numbers.missing(text, passages + whole) if n in absent]}


SAID = re.compile(r'(?i)retract|withdr[ae]w|expression of concern')


def loose_ends(ids, claims, states):
    """Every sentence that is not settled, as items the engine, the hooks and the page all read."""
    out = []
    for claim_id, claim in zip(ids, claims):
        state = states[claim_id]
        if state['state'] in FIXABLE or state['state'] == 'could_not_check':
            out.append({'kind': state['state'], 'subject_id': claim_id, 'text': ' '.join(redact(claim.text)[0].split())[:200],
                        'reason': state['reason'], 'next_move': MOVES[state['state']], 'fixable': state['state'] in FIXABLE,
                        'n': claim.n, 'key': claim.key})
        about = {'text': ' '.join(redact(claim.text)[0].split())[:200], 'subject_id': claim_id, 'fixable': True, 'n': claim.n, 'key': claim.key}
        if NOTICES.keys() & set(state['marks']) and not SAID.search(claim.text):
            out.append({**about, 'kind': 'retracted_source', 'next_move': 'search_again',
                        'reason': 'it cites a retracted paper' if 'retracted' in state['marks'] else 'the paper it cites is under an expression of concern'})
        if state['numbers'].get('source'):
            out.append({**about, 'kind': 'number_missing', 'next_move': 'reword', 'reason': 'not in the text of the source: ' + ', '.join(state['numbers']['source'])})
    return out


class Earlier:
    """The last draft of this run, so an edited sentence keeps its id."""

    def __init__(self, held):
        self.report, self.claims, self.states, self.removed = 0, {}, {}, []
        if held and held['Report']:
            last = max(held['Report'].values(), key=lambda r: r['rev'])
            self.report, self.states, self.removed = last['rev'], last['states'], last.get('removed', [])
            self.claims = {i: held['Claim'][i] for i in last['claim_ids'] if i in held['Claim']}

    def match(self, claim):
        """(id, revision): the same words, or at least 80% of them, are the same sentence."""
        mine, best = Counter(words(claim.text.lower())), (0, None)
        for claim_id, old in self.claims.items():
            theirs = Counter(words(old['text'].lower()))
            share = 1 if old['text'] == claim.text else sum((mine & theirs).values()) / max(sum(mine.values()), sum(theirs.values()), 1)
            if share > best[0]:
                best = (share, claim_id)
        if best[0] < SAME:
            return 'c-' + secrets.token_hex(5), 1
        return best[1], self.claims.pop(best[1])['rev'] + 1


def grounded(claim, claims, seen=()):
    """A conclusion needs a sentence with evidence of its own somewhere below it."""
    for n in claim.parents:
        parent = claims[n - 1]
        if parent.evidence or parent.kind == 'conclusion' and n not in seen and grounded(parent, claims, (*seen, n)):
            return True
    return False


def claim_state(claim, values):
    weakest = min(values, key=WEAKEST.index) if values else None
    if claim.kind != 'from_source' and weakest is None:
        return claim.kind  # a tag never hides a quote that needs a look
    if weakest:
        return weakest
    return 'source_only' if claim.evidence else 'no_evidence'


def tally(states, values):
    held = [s['state'] for s in states.values()]
    rows = {key: values.count(key) for key in WEAKEST}
    return {'sentences': len(held), 'rows': {'total': len(values), **rows},
            **{key: held.count(key) for key in ('no_evidence', 'source_only', 'pending', 'conclusion', 'background', 'limit')}}


class Writer:
    """Stores sources and passages the first time they are used."""

    def __init__(self, store, run_id, shelf, earlier=None):
        self.store, self.run_id, self.shelf, self.done, self.values = store, run_id, shelf, {}, []
        self.used, self.known = set(), {k: earlier[k] for k in ('Source', 'Passage')} if earlier else {'Source': {}, 'Passage': {}}

    def held(self, address):
        for copy in self.shelf.copies(address):
            self.source(copy)

    def source(self, copy):
        if id(copy) not in self.done:
            digest = self.store.put_text(copy.text) if copy.text else None
            record_id = source_id(copy.key, digest or copy.address)
            markers = copy.markers if copy.markers is None else [list(m) for m in copy.markers]
            fields = as_record(copy)
            fields['address'] = clean_url(copy.address)
            old = self.known['Source'].get(record_id)
            if old is None or (old['reason'], old['detail'], old.get('retraction') or {}) != (fields['reason'], fields['detail'], fields['retraction']):
                self.store.add(self.run_id, 'Source', record_id, rev=old['rev'] + 1 if old else 1, **fields, markers=markers, complete=copy.complete,
                               text_sha256=digest, fetched_at=now())
            self.used.add(record_id)
            self.done[id(copy)] = record_id, digest
        return self.done[id(copy)]

    def passage(self, copy, start, end):
        record_id, _ = self.source(copy)
        name = passage_id(record_id, start, end)
        if name not in self.done and name not in self.known['Passage']:
            self.done[name] = True
            part = copy.part_at(start)
            before, after = copy.text[max(0, start - CONTEXT):start], copy.text[end:end + CONTEXT]
            if start > CONTEXT:
                before = before.partition(' ')[2]
            if end + CONTEXT < len(copy.text):
                after = after.rpartition(' ')[0]
            self.store.add(self.run_id, 'Passage', name, source_id=record_id, text=copy.text[start:end],
                           before=before, after=after, position={'start': start, 'end': end, 'label': part.label if part else ''})
        return name

    def result(self, result):
        self.values.append(result.state)
        if result.copy is None:
            return {}
        record_id, _ = self.source(result.copy)
        if not result.span:
            return {'source_id': record_id}
        return {'source_id': record_id, 'passage_id': self.passage(result.copy, *result.span),
                'start': result.span[0], 'end': result.span[1]}
