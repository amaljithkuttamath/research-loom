"""Small shared values that are not records: the active run, the answer about recording, when each site was last asked."""
import contextlib
import json
import os
import uuid


@contextlib.contextmanager
def locked(path):
    """Yield the stored values; changes are saved together when the block ends."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path.with_suffix('.lock'), 'a') as guard:
        try:
            import fcntl
            fcntl.flock(guard, fcntl.LOCK_EX)
        except ImportError:
            pass
        values = read(path)
        before = json.dumps(values, sort_keys=True)
        yield values
        if json.dumps(values, sort_keys=True) != before:
            temporary = path.with_name(f'.{uuid.uuid4().hex}')
            temporary.write_text(json.dumps(values, indent=1), encoding='utf-8')
            os.replace(temporary, path)


def read(path):
    try:
        values = json.loads(path.read_text(encoding='utf-8'))
        return values if isinstance(values, dict) else {}
    except (OSError, ValueError):
        return {}
