"""Append-only record of tool results. Standard library only; no agent involvement."""
import datetime
import json
from pathlib import Path
import re
import uuid

from research_loom.records import kv, log, texts
from research_loom.records.store import Store, now
from research_loom.redact import clean_url, redact

FOLDER = '.research-loom'
KINDS = {'fetch', 'search', 'file_read', 'other'}
STATUSES = {'ok', 'failed', 'unknown'}
# How the stored text relates to the source:
#   converted    the page, converted (for example HTML to markdown) by the tool
#   partial      only the first part was verbatim; the tool summarised or cut the rest
#   ai_summary   nothing verbatim: the tool returned a model's description
#   tool_output  whatever the tool returned; its relation to the source is unknown
#   unreadable   binary or undecodable data
#   none         no text recorded
FIDELITIES = {'converted', 'partial', 'ai_summary', 'tool_output', 'unreadable', 'none'}


def find_ledger(start):
    """Ledger of the nearest project where recording was started with `loom init`, or by saying yes when a run asked."""
    start = Path(start).resolve()
    for folder in (start, *start.parents):
        if (folder / FOLDER / 'capture').is_dir():
            return None if kv.read(folder / FOLDER / 'runs' / 'local.json').get('capture') == 'off' else Ledger(folder)
    return None


def unreadable(text):
    if text.lstrip()[:5] == '%PDF-':
        return True
    sample = text[:20000]
    bad = sum(c == '\ufffd' or (ord(c) < 32 and c not in '\n\r\t\f') for c in sample)
    return bool(sample) and bad / len(sample) > 0.02


class Ledger:
    def __init__(self, project):
        self.root = Path(project).resolve() / FOLDER / 'capture'
        self.events_path = self.root / 'events.jsonl'
        self.sources = self.root / 'sources'

    def create(self):
        self.sources.mkdir(parents=True, exist_ok=True)
        ignore = self.root / '.gitignore'
        if not ignore.exists():  # page text may be private or copyrighted
            ignore.write_text('*\n')
        return self

    def agree(self):
        """The user said yes: also replaces an earlier no."""
        store = Store(self.root.parent.parent).create()
        with kv.locked(store.values) as values:
            if values.get('capture') != 'on':
                values.update(capture='on', capture_at=now())
        return self.create()

    def settings(self):
        try:
            value = json.loads((self.root / 'settings.json').read_text(encoding='utf-8'))
            return value if isinstance(value, dict) else {}
        except (OSError, ValueError):
            return {}

    def add(self, *, harness, tool, kind, locator='', status='unknown', fidelity='none', http_code=None,
            text='', summary='', links=(), source_chars=None, session_id=None, agent_id=None, call_id=None):
        """Record one tool result. `text` is source text, `summary` is model-written."""
        if kind not in KINDS or status not in STATUSES or fidelity not in FIDELITIES:
            raise ValueError('unknown kind, status or fidelity')
        self.create()
        if text and unreadable(text):
            text, summary, fidelity = '', '', 'unreadable'
        text, a = redact(text)
        summary, b = redact(summary)
        locator = clean_url(locator) if re.match(r'https?://', locator) else redact(locator)[0]
        event = {
            'v': 1, 'id': uuid.uuid4().hex[:12],
            'at': datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='milliseconds'),
            'harness': harness, 'tool': tool, 'kind': kind, 'locator': locator, 'status': status,
            'http_code': http_code, 'fidelity': fidelity, 'shown_chars': len(text), 'source_chars': source_chars,
            'text_sha256': texts.put(self.sources, text) if text.strip() else None,
            'summary_sha256': texts.put(self.sources, summary) if summary.strip() else None,
            'links': [clean_url(u) for u in links], 'redactions': a + b,
            'session_id': session_id, 'agent_id': agent_id, 'call_id': call_id,
        }
        return log.append(self.events_path, event)

    def events(self, session=None):
        """Return (events, number of unreadable lines)."""
        records, bad = log.read(self.events_path)
        found = [e for e in records if {'locator', 'kind', 'status'} <= e.keys()]
        bad += len(records) - len(found)
        return [e for e in found if session is None or e.get('session_id') == session], bad

    def read(self, digest):
        """Return stored text only if it still matches its fingerprint."""
        return texts.get(self.sources, digest)
