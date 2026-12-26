"""Append-only JSON lines, safe for several writers at once."""
import json
import os


def append(path, record):
    line = (json.dumps(record, ensure_ascii=False) + '\n').encode('utf-8', 'replace')
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
    try:
        try:  # parallel subagents can log at the same time
            import fcntl
            fcntl.flock(fd, fcntl.LOCK_EX)
        except ImportError:
            pass
        os.write(fd, line)
    finally:
        os.close(fd)
    return record


def read(path):
    """Return (records, number of unreadable lines)."""
    found, bad = [], 0
    if path.exists():
        for line in path.read_text(encoding='utf-8').split('\n'):
            if not line:
                continue
            try:
                record = json.loads(line)
            except ValueError:
                record = None
            if isinstance(record, dict):
                found.append(record)
            else:
                bad += 1
    return found, bad
