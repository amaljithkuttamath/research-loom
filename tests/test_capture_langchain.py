"""Run a scripted LangChain agent. The model is fake: this tests recording, not agent behaviour."""
import asyncio
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'src'), str(ROOT / 'tests')]
try:
    from langchain.agents import create_agent
    from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
    from langchain_core.messages import AIMessage, ToolMessage
    from langchain_core.tools import tool
    from loom_capture.adapters.langchain import LoomCapture
except ImportError:
    create_agent = None
from loom_capture.adapters import claude_code  # noqa: E402
from loom_capture.auditor import audit  # noqa: E402
from loom_capture.record import Ledger  # noqa: E402
from test_capture import PAGE, fetched  # noqa: E402

REPORT = '"nine of twelve sites failed the first inspection" https://a.example/x and https://a.example/gone and https://a.example/never'


@unittest.skipIf(create_agent is None, 'langchain is not installed')
class LangChainTests(unittest.TestCase):
    def agent(self, project, **options):
        @tool
        def open_page(url: str) -> dict:
            """Open a page."""
            return {'status_code': 404, 'text': ''} if url.endswith('gone') else {'status_code': 200, 'text': PAGE}

        class Scripted(GenericFakeChatModel):
            def bind_tools(self, tools, **kwargs):
                return self
        calls = [{'name': 'open_page', 'args': {'url': f'https://a.example/{p}'}, 'id': p} for p in ('x', 'gone')]
        model = Scripted(messages=iter([AIMessage('', tool_calls=calls), AIMessage(REPORT)]))
        self.capture = LoomCapture(project, **options)
        return create_agent(model, [open_page], middleware=[self.capture])

    def test_same_audit_as_claude_code(self):
        for run in ('invoke', 'ainvoke'):
            with self.subTest(run), tempfile.TemporaryDirectory() as one, tempfile.TemporaryDirectory() as two:
                message = {'messages': [('user', 'go')]}
                agent = self.agent(one)
                done = agent.invoke(message) if run == 'invoke' else asyncio.run(agent.ainvoke(message))
                self.assertEqual((done['messages'][-1].content, self.capture.errors), (REPORT, 0))
                for payload in (fetched('https://a.example/x', PAGE), fetched('https://a.example/gone', '', code=404)):
                    for item in claude_code.convert(payload, {}):
                        Ledger(two).add(**item)
                results = [audit(REPORT, p) for p in (one, two)]
                self.assertEqual(*[[i['label'] for i in r['items']] for r in results])
                self.assertEqual([i['label'] for i in results[0]['items']], ['quote_shown', 'opened', 'failed', 'not_recorded'])
                for name in ('locator', 'status', 'http_code', 'kind', 'text_sha256'):
                    self.assertEqual(*[sorted(str(e[name]) for e in Ledger(p).events()[0]) for p in (one, two)], name)

    def test_application_codes_are_not_http_statuses(self):
        for code in (0, 1):
            with tempfile.TemporaryDirectory() as project:
                message = ToolMessage(json.dumps({'status': code, 'text': PAGE}), tool_call_id='1')
                LoomCapture(project)._record({'name': 'open', 'args': {'url': 'https://a.example/x'}, 'id': '1'}, message)
                self.assertEqual([i['label'] for i in audit('"nine of twelve sites failed the first inspection" https://a.example/x', project)['items']],
                                 ['quote_shown', 'unconfirmed'])

    def test_recording_errors_do_not_reach_the_agent(self):
        with tempfile.TemporaryDirectory() as project:
            agent = self.agent(project, describe=lambda call, message: {'kind': 'nonsense'})
            self.assertEqual(agent.invoke({'messages': [('user', 'go')]})['messages'][-1].content, REPORT)
            self.assertEqual(self.capture.errors, 2)


if __name__ == '__main__':
    unittest.main()
