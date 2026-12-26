"""Source text, stored once under its own fingerprint."""
import hashlib
import os
import re
import uuid


def put(folder, text):
    digest = hashlib.sha256(text.encode('utf-8', 'replace')).hexdigest()
    path = folder / f'{digest}.txt'
    if not path.exists():
        temporary = folder / f'.{uuid.uuid4().hex}'
        fd = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, 'w', encoding='utf-8', errors='replace', newline='') as stream:
            stream.write(text)
        os.replace(temporary, path)
    return digest


def get(folder, digest):
    """Return stored text only if it still matches its fingerprint."""
    if not digest or not re.fullmatch(r'[0-9a-f]{64}', digest):
        return ''
    try:
        data = (folder / f'{digest}.txt').read_bytes()
    except OSError:
        return ''
    return data.decode('utf-8', 'replace') if hashlib.sha256(data).hexdigest() == digest else ''
