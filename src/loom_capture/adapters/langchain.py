"""LangChain middleware: record tool results without telling the model.

    agent = create_agent(model, tools, middleware=[LoomCapture('my-project')])

Tools that take a `url` are recorded as fetches. For other source tools, such as
a retriever, pass `describe(tool_call, message)` returning Ledger.add fields, or
None to keep only the tool's name.
"""
import json

from langchain.agents.middleware import AgentMiddleware

from ..record import Ledger


def content_text(message):
    content = getattr(message, 'content', '')
    if isinstance(content, str):
        return content
    return '\n'.join(b if isinstance(b, str) else str(b.get('text', '')) for b in content if isinstance(b, (str, dict)))


class LoomCapture(AgentMiddleware):
    def __init__(self, project='.', describe=None, session_id=None):
        super().__init__()
        self.ledger = Ledger(project).create()
        self.describe, self.session_id = describe, session_id
        self.errors = 0  # recording problems never reach the agent; check this to see them

    def _record(self, call, message=None, failed=False):
        try:
            args = call.get('args') or {}
            base = {'harness': 'langchain', 'tool': call['name'], 'call_id': call.get('id'),
                    'session_id': self.session_id, 'kind': 'other'}
            failed = failed or getattr(message, 'status', None) == 'error'
            custom = self.describe(call, message) if self.describe and message is not None else None
            if custom:
                base.update(custom)
            elif str(args.get('url', '')).startswith('http'):
                text, code = content_text(message), None
                try:
                    data = json.loads(text)
                except ValueError:
                    data = None
                if isinstance(data, dict):  # tools that report {"status_code": 404, "text": ...}
                    code = next((data[k] for k in ('status_code', 'code', 'status') if type(data.get(k)) is int and 100 <= data[k] < 600), None)
                    text = next((data[k] for k in ('text', 'content', 'result') if isinstance(data.get(k), str)), text)
                failed = failed or (code is not None and not 200 <= code < 300)
                status = 'failed' if failed else 'ok' if code else 'unknown'
                base.update(kind='fetch', locator=args['url'], status=status, http_code=code)
                if not failed and text:
                    base.update(text=text, fidelity='tool_output')
            elif failed:
                base['status'] = 'failed'
            self.ledger.add(**base)
        except Exception:  # noqa: BLE001 - recording must never break the agent
            self.errors += 1

    def wrap_tool_call(self, request, handler):
        try:
            result = handler(request)
        except Exception:
            self._record(request.tool_call, failed=True)
            raise
        self._record(request.tool_call, result)
        return result

    async def awrap_tool_call(self, request, handler):
        try:
            result = await handler(request)
        except Exception:
            self._record(request.tool_call, failed=True)
            raise
        self._record(request.tool_call, result)
        return result
