"""Everything a run writes, in one folder. A record changes by adding a newer line, never by editing."""
import datetime
import hashlib
from pathlib import Path
import re
import secrets

from ..errors import LoomError
from . import log, texts

FOLDER, VERSION = '.research-loom', 2
# type: fields that must be there. Anything else is kept as given.
SCHEMA = {
    'Run': {'question', 'kind', 'stage'},
    'Source': {'key', 'address', 'parts', 'complete', 'text_sha256', 'fetched_at'},
    'Passage': {'source_id', 'text', 'position'},
    'Claim': {'run_id', 'text', 'span', 'kind', 'evidence'},
    'Check': {'subject_id', 'subject_rev', 'kind', 'value', 'checker'},
    'Report': {'run_id', 'final', 'markdown', 'claim_ids', 'states', 'counts', 'ended'},
}


def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='milliseconds')


def find_project(start='.'):
    start = Path(start).resolve()
    return next((folder for folder in (start, *start.parents) if (folder / FOLDER).is_dir()), None)


def source_id(key, digest):
    return 's-' + hashlib.sha256(f'{key}\n{digest}'.encode()).hexdigest()[:16]


def passage_id(source, start, end):
    return 'p-' + hashlib.sha256(f'{source}\n{start}\n{end}'.encode()).hexdigest()[:16]


class Store:
    def __init__(self, project):
        self.root = Path(project).resolve() / FOLDER
        self.runs = self.root / 'runs'
        self.values = self.runs / 'local.json'  # small shared values, see kv.py; private to this computer
        self.sources = self.root / 'texts'  # not in capture/: that folder means the user agreed to recording

    def create(self):
        for folder in (self.runs, self.sources):
            folder.mkdir(parents=True, exist_ok=True)
            ignore = folder / '.gitignore'
            if not ignore.exists():  # questions, addresses and page text may be private
                ignore.write_text('*\n')
        return self

    def new_run(self, **fields):
        self.create()
        run_id = f'r-{datetime.datetime.now(datetime.timezone.utc):%Y%m%d}-{secrets.token_hex(3)}'
        (self.runs / run_id).mkdir()
        self.add(run_id, 'Run', run_id, **fields)
        return run_id

    def path(self, run_id):
        if not re.fullmatch(r'r-\d{8}-[0-9a-f]{6}', run_id):
            raise LoomError(f'{run_id} is not a run id')
        return self.runs / run_id / 'records.jsonl'

    def add(self, run_id, record_type, record_id, /, rev=1, by='code', **fields):
        missing = SCHEMA[record_type] - fields.keys()
        if missing:
            raise ValueError(f'{record_type} needs {", ".join(sorted(missing))}')
        return log.append(self.path(run_id), {'v': VERSION, 't': record_type, 'id': record_id, 'rev': rev, 'at': now(), 'by': by,
                                              'writer': {'Run': 'engine', 'Source': 'sources', 'Passage': 'sources'}.get(record_type, 'proof'), **fields})

    def view(self, run_id):
        """Current records by type: the highest revision wins, whatever order the lines are in."""
        path = self.path(run_id)
        if not path.exists():
            raise LoomError(f'There is no run {run_id} here')
        out = {kind: {} for kind in SCHEMA}
        for record in log.read(path)[0]:
            held = out.setdefault(record.get('t'), {})
            old = held.get(record.get('id'))
            if old is None or (record['rev'], record['at']) >= (old['rev'], old['at']):
                held[record['id']] = record
        return out

    def list_runs(self):
        return sorted(p.name for p in self.runs.glob('r-*')) if self.runs.is_dir() else []

    def put_text(self, text):
        return texts.put(self.sources, text)

    def text(self, digest):
        return texts.get(self.sources, digest)

    def stored_copies(self):
        """{work key: newest source records}, for checking without a network."""
        found = {}
        for run_id in self.list_runs():
            for record in self.view(run_id)['Source'].values():
                found.setdefault(record['key'], {})[(record['address'], record['origin'])] = record
        return {key: list(items.values()) for key, items in found.items()}
