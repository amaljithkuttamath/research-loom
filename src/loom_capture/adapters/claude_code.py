"""Claude Code hook: turn a tool result into a ledger event.

Runs on PostToolUse and PostToolUseFailure. It must never disturb a session, so
it prints nothing and always exits 0. It records nothing unless recording was
started in the project, by saying yes when a run asked or with `loom init`.
"""
import fnmatch
import json
import os
from pathlib import Path
import re
import sys

if __package__ in (None, ''):  # run as a file by the plugin, without installation
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from loom_capture.record import find_ledger  # noqa: E402

OPEN, CLOSE = '<fetched-web-content>\n', '\n</fetched-web-content>'
SPLIT = re.compile(r'\n*\[The verbatim page text stops here[^\]]*\]\n?')
URL = re.compile(r'''https?://[^\s"'<>|;)\\]+''')
SKIP = {'ToolSearch', 'Agent', 'Task', 'SendMessage', 'TodoWrite', 'Glob', 'Edit', 'Write', 'Skill', 'NotebookEdit'}


def split_page(result):
    """Separate the verbatim part of a WebFetch result from any model-written part."""
    start, end = result.find(OPEN), result.rfind(CLOSE)
    if start < 0 or end < start:
        return '', result, 'ai_summary', None  # no marker says this is the page itself
    head, body = result[:start], result[start + len(OPEN):end]
    head = head[head.rfind(' (HTTP '):]  # the page address comes first and can contain any word
    size = re.search(r'(\d+) characters', head)
    size = int(size[1]) if size else None
    if 'truncated' not in head and 'summary' not in head:
        return body, '', 'converted', size
    split = SPLIT.search(body)
    if not split:
        return '', body, 'ai_summary', size  # cannot tell the two apart
    return body[:split.start()], body[split.end():], 'partial', size


def result_links(response):
    for group in response.get('results') or []:
        if isinstance(group, dict):
            for hit in group.get('content') or []:
                if isinstance(hit, dict) and str(hit.get('url', '')).startswith('http'):
                    yield hit['url']


def convert(event, settings):
    """Map a hook payload to Ledger.add arguments, one dict per source."""
    tool, given, response = event['tool_name'], event.get('tool_input') or {}, event.get('tool_response')
    failed = event.get('hook_event_name') == 'PostToolUseFailure' or isinstance(response, str)
    base = {'harness': 'claude-code', 'tool': tool, 'session_id': event.get('session_id'),
            'agent_id': event.get('agent_id'), 'call_id': event.get('tool_use_id')}
    data = response if isinstance(response, dict) else {}
    if tool == 'WebFetch':
        item = dict(base, kind='fetch', locator=str(given.get('url', '')))
        code = data.get('code')
        if failed or not isinstance(code, int) or not 200 <= code < 300:
            return [dict(item, status='failed', http_code=code if isinstance(code, int) else None)]
        text, summary, fidelity, size = split_page(str(data.get('result', '')))
        return [dict(item, status='ok', http_code=code, text=text, summary=summary, fidelity=fidelity, source_chars=size)]
    if tool == 'WebSearch':
        prose = '\n'.join(r for r in data.get('results') or [] if isinstance(r, str))  # written by a model, not a page
        return [dict(base, kind='search', locator=str(given.get('query', '')), status='failed' if failed else 'ok',
                     summary=prose, fidelity='ai_summary' if prose else 'none', links=list(dict.fromkeys(result_links(data))))]
    if tool == 'Read':
        path = str(given.get('file_path', ''))
        body = (data.get('file') or {}).get('content') if isinstance(data.get('file'), dict) else None
        item = dict(base, kind='file_read', locator=path, status='failed' if failed else 'ok')
        relative = os.path.relpath(path, event.get('cwd') or '.')
        keep = any(fnmatch.fnmatch(p, g) for g in settings.get('store_files', []) for p in (path, relative))
        return [dict(item, text=body, fidelity='tool_output')] if keep and isinstance(body, str) else [item]
    if tool == 'Bash':  # commands and output can be private: keep only web addresses that were requested
        command = str(given.get('command', ''))
        urls = URL.findall(command) if re.search(r'\b(?:curl|wget)\b', command) else []
        return [dict(base, kind='fetch', locator=u, status='failed' if failed else 'unknown') for u in dict.fromkeys(urls)] \
            or [dict(base, kind='other')]
    return [] if tool in SKIP else [dict(base, kind='other', status='failed' if failed else 'unknown')]


def main():
    try:
        event = json.loads(sys.stdin.buffer.read().decode('utf-8', 'replace'))
        ledger = find_ledger(os.environ.get('CLAUDE_PROJECT_DIR') or event.get('cwd') or '.')
        if ledger:
            (ledger.root.parent / 'runs').mkdir(exist_ok=True)
            (ledger.root.parent / 'runs' / '.hooks').touch()  # proof that hooks run here
            for item in convert(event, ledger.settings()):
                ledger.add(**item)
    except Exception as error:  # noqa: BLE001 - recording must never break the session
        if os.environ.get('LOOM_DEBUG'):
            print(f'loom capture: {error!r}', file=sys.stderr)


if __name__ == '__main__':
    main()
    sys.exit(0)
