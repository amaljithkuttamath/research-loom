import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from loom_capture.adapters import claude_code  # noqa: E402
from loom_capture.auditor import audit, canonical, plain  # noqa: E402
from loom_capture.redact import clean_url  # noqa: E402
from loom_capture.record import Ledger, find_ledger  # noqa: E402

HOOK = ROOT / 'src/loom_capture/adapters/claude_code.py'
PAGE = 'Intro text. The committee found that nine of twelve sites failed the first inspection. More text follows.'
KEY = 'sk-ant-' + 'a1B2' * 8


def fetched(url, body, head='text/html, 100 characters', code=200, **extra):
    """A WebFetch payload in the shape Claude Code 2.1.358 sends."""
    result = f'Fetched {url} (HTTP {code} OK, {head}).\n<fetched-web-content>\n{body}\n</fetched-web-content>'
    return {'hook_event_name': 'PostToolUse', 'tool_name': 'WebFetch', 'tool_input': {'url': url}, 'session_id': 's1',
            'tool_response': {'code': code, 'result': result, 'url': url}, **extra}


class Base(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.project = Path(temp.name).resolve()
        self.ledger = Ledger(self.project).create()

    def hook(self, payload):
        for item in claude_code.convert(payload, self.ledger.settings()):
            self.ledger.add(**item)

    def labels(self, report):
        return [i['label'] for i in audit(report, self.project)['items']]


class AuditTests(Base):
    def test_true_and_invented_quotes(self):
        self.hook(fetched('https://a.example/x', PAGE))
        self.assertEqual(self.labels('It says “nine of twelve sites failed the first inspection” [a](https://a.example/x).'),
                         ['quote_shown', 'opened'])
        for changed in ('nine of twelve sites passed the first inspection', 'ine of twelve sites failed the first inspection',
                        'nine of twelve sites failed the first inspections'):
            self.assertEqual(self.labels(f'It says "{changed}" https://a.example/x')[0], 'quote_missing', changed)

    def test_markup_and_typography_do_not_hide_a_quote(self):
        self.hook(fetched('https://a.example/x', 'The [review](https://b.example) wasn’t  *able* to\nreproduce the main\u00a0result — twice.'))
        self.assertEqual(self.labels('"The review wasn\'t able to reproduce the main result - twice." https://a.example/x')[0], 'quote_shown')

    def test_quote_credited_to_the_wrong_source(self):
        self.hook(fetched('https://a.example/x', PAGE))
        self.hook(fetched('https://b.example/y', 'Something unrelated.'))
        report = '"nine of twelve sites failed the first inspection" (https://b.example/y)'
        self.assertEqual(self.labels(report)[0], 'quote_other')

    def test_summary_is_never_source_text(self):
        body = ('Verbatim opening of the page.\n\n[The verbatim page text stops here, 29 of 900 characters in; more.]\n'
                'The authors conclude that nothing works at all.')
        self.hook(fetched('https://a.example/x', body, 'text/html, 900 characters, truncated to the first 29, then a model-extracted summary of the rest'))
        self.assertEqual(self.labels('"The authors conclude that nothing works at all" https://a.example/x'), ['quote_ai', 'opened_part'])

    def test_unmarked_split_or_wrapper_is_treated_as_summary(self):
        self.hook(fetched('https://a.example/x', PAGE, 'text/html, 9 characters, truncated to the first 5'))
        payload = fetched('https://a.example/y', PAGE)
        payload['tool_response']['result'] = PAGE
        self.hook(payload)
        self.assertEqual(self.labels('"nine of twelve sites failed the first inspection" https://a.example/x https://a.example/y'),
                         ['quote_ai', 'opened_ai', 'opened_ai'])

    def test_failed_unreadable_searched_and_unrecorded_sources(self):
        self.hook(fetched('https://a.example/gone', '', code=404))
        self.hook(fetched('https://a.example/p.pdf', '%PDF-1.7 \ufffd\ufffd'))
        self.hook({'hook_event_name': 'PostToolUse', 'tool_name': 'WebSearch', 'tool_input': {'query': 'q'},
                   'tool_response': {'results': [{'content': [{'title': 't', 'url': 'https://a.example/hit'}]}, 'Prose.']}})
        self.hook({'hook_event_name': 'PostToolUseFailure', 'tool_name': 'WebFetch', 'tool_input': {'url': 'https://dead.example'}, 'error': 'refused'})
        self.assertEqual(self.labels('https://a.example/gone https://a.example/p.pdf https://a.example/hit https://dead.example https://no.example/'),
                         ['failed', 'unreadable', 'search_only', 'failed', 'not_recorded'])

    def test_a_later_success_replaces_a_failure(self):
        self.hook(fetched('https://a.example/x', '', code=503))
        self.hook(fetched('https://a.example/x', PAGE))
        self.assertEqual(self.labels('https://a.example/x'), ['opened'])

    def test_abstract_page_does_not_vouch_for_the_paper(self):
        self.hook(fetched('https://arxiv.org/abs/2401.00001', PAGE))
        self.assertEqual(self.labels('https://arxiv.org/pdf/2401.00001v2 and arXiv:2401.00001'), ['abstract_only'] * 2)
        self.hook(fetched('https://arxiv.org/html/2401.00001v1', PAGE))
        self.assertEqual(self.labels('arXiv:2401.00001'), ['opened'])

    def test_subagent_and_agent_prose_are_not_sources(self):
        self.hook({'hook_event_name': 'PostToolUse', 'tool_name': 'Agent', 'tool_input': {}, 'tool_response': {'content': PAGE}})
        self.assertEqual(self.labels('"nine of twelve sites failed the first inspection"'), ['quote_missing'])

    def test_numbered_references_and_block_quotes(self):
        self.hook(fetched('https://a.example/x', PAGE))
        report = ('As shown [1]:\n\n> nine of twelve sites failed the first inspection\n\n'
                  '## Sources\n\n[1] Report. https://a.example/x\n')
        self.assertEqual(self.labels(report), ['quote_shown', 'opened'])

    def test_ellipsis_keeps_order(self):
        self.hook(fetched('https://a.example/x', PAGE))
        self.assertEqual(self.labels('"nine of twelve sites ... the first inspection" https://a.example/x')[0], 'quote_shown')
        self.assertEqual(self.labels('"the first inspection ... nine of twelve sites" https://a.example/x')[0], 'quote_missing')

    def test_unchecked_text_is_counted(self):
        result = audit('This sentence has no quote. This one says "too short" only.\n\n```\n"code is not a quote at all here"\n```', self.project)
        self.assertEqual((result['unchecked'], result['items']), ({'sentences': 2, 'short_quotes': 1}, []))

    def test_edited_source_text_stops_matching(self):
        self.hook(fetched('https://a.example/x', PAGE))
        path = next(self.ledger.sources.glob('*.txt'))
        path.write_text(PAGE + ' An added sentence that was never on the page.')
        result = audit('"An added sentence that was never on the page" https://a.example/x', self.project)
        self.assertEqual((result['items'][0]['label'], result['coverage']['missing_texts']), ('quote_missing', 1))

    def test_paper_read_through_a_copy_is_not_called_unopened(self):
        self.hook(fetched('https://index.example/search', '{"doi":"10.1000/abc.1","text":"' + PAGE + '"}'))
        report = '"nine of twelve sites failed the first inspection" https://doi.org/10.1000/ABC.1'
        self.assertEqual(self.labels(report), ['quote_copy', 'mentioned'])
        self.assertEqual(audit(report, self.project)['headline'], 'The cited link was not opened, but named on pages that were')
        self.assertEqual(self.labels('https://doi.org/10.1000/abc.12 https://doi.org/10.1000/abc'), ['not_recorded'] * 2)

    def test_paper_read_through_europe_pmc(self):
        self.hook(fetched('https://pubmed.ncbi.nlm.nih.gov/12345678/', 'Checking your browser'))
        self.hook(fetched('https://epmc.example/search', '{"pmid":"12345678","pmcid":"PMC765","text":"' + PAGE + '"} 87654321'))
        self.assertEqual(self.labels('"nine of twelve sites failed the first inspection" https://pubmed.ncbi.nlm.nih.gov/12345678/'),
                         ['quote_copy', 'mentioned'])
        self.assertEqual(self.labels('https://pmc.ncbi.nlm.nih.gov/articles/PMC765/ https://pubmed.ncbi.nlm.nih.gov/87654321/'),
                         ['mentioned', 'not_recorded'])

    def test_pdf_is_not_reported_as_a_failure(self):
        self.hook(fetched('https://a.example/p.pdf', '%PDF-1.7'))
        self.assertEqual(audit('https://a.example/p.pdf', self.project)['headline'], 'The cited link was not confirmed as fully shown')

    def test_browser_check_is_not_an_opened_source(self):
        self.hook(fetched('https://a.example/x', 'Checking your browser - reCAPTCHA'))
        self.assertEqual(self.labels('https://a.example/x'), ['blocked'])

    def test_quote_is_not_called_missing_when_a_file_was_read(self):
        self.hook({'hook_event_name': 'PostToolUse', 'tool_name': 'Read', 'tool_input': {'file_path': '/tmp/paper.pdf'},
                   'tool_response': {'type': 'pdf', 'file': {'base64': 'JVBERi0'}}})
        self.assertEqual(self.labels('"these words came from the attached paper"'), ['quote_unknown'])

    def test_quote_inside_a_link_stays_reachable(self):
        self.hook(fetched('https://a.example/x', PAGE))
        block = audit('[They wrote "words that never appeared on that page"](https://a.example/x)', self.project)['blocks'][0]
        self.assertEqual([(s.get('item'), s.get('also')) for s in block['segments']], [(0, [1])])

    def test_search_prose_is_not_source_text(self):
        self.hook({'hook_event_name': 'PostToolUse', 'tool_name': 'WebSearch', 'tool_input': {'query': 'q'},
                   'tool_response': {'results': ['The search says that nothing really works here.']}})
        self.assertEqual(self.labels('"nothing really works here"'), [])
        self.assertEqual(self.labels('"says that nothing really works here"'), ['quote_ai'])

    def test_headline_never_exceeds_the_record(self):
        report = 'https://a.example/x and https://b.example/y'
        self.assertIn('Nothing was recorded', audit(report, self.project)['headline'])
        self.hook(fetched('https://a.example/x', PAGE))
        self.assertEqual(audit(report, self.project)['headline'], '1 of 2 cited links was never opened')
        self.hook({'hook_event_name': 'PostToolUse', 'tool_name': 'mcp__web__open', 'tool_input': {}, 'tool_response': ''})
        self.assertEqual(audit(report, self.project)['headline'], '1 of 2 cited links has no record of being opened')

    def test_page_cannot_be_escaped_by_report_text(self):
        from loom_capture.page import render
        page = render(audit('</script><script>alert(1)</script> {{name}} /*DATA*/null', self.project), '<b>.md')
        self.assertEqual((page.count('<script'), page.count('</script>'), '<b>.md' in page), (1, 1, False))

    def test_same_work_different_addresses(self):
        for a, b in (('http://www.a.example/x/?utm_source=z#top', 'https://a.example/x'),
                     ('https://doi.org/10.1000/ABC.1', 'https://pub.example/doi/full/10.1000/abc.1')):
            self.assertEqual(canonical(a)[0], canonical(b)[0])
        self.assertNotEqual(canonical('https://a.example/x?id=1')[0], canonical('https://a.example/x?id=2')[0])

    def test_cleaned_and_malformed_addresses(self):
        for url in ('https://a.example/x?author=lee', 'https://a.example/x?token=abcd1234efgh', 'http://a.example:abc/x', 'http://[bad/x'):
            self.hook(fetched(url, PAGE))
        self.assertEqual(self.labels('https://a.example/x?author=lee https://a.example/x?token=abcd1234efgh http://a.example:abc/x'), ['opened'] * 3)

    def test_unrecorded_fetch_text_counts_as_a_gap(self):
        self.hook({'hook_event_name': 'PostToolUse', 'tool_name': 'Bash', 'tool_input': {'command': 'curl -s https://a.example/x'},
                   'tool_response': {'stdout': PAGE}})
        self.assertEqual(self.labels('"nine of twelve sites failed the first inspection" https://a.example/x'), ['quote_unknown', 'unconfirmed'])

    def test_words_in_the_address_do_not_change_the_label(self):
        self.hook(fetched('https://a.example/truncated-summary', PAGE))
        self.assertEqual(self.labels('"nine of twelve sites failed the first inspection" https://a.example/truncated-summary'), ['quote_shown', 'opened'])

    def test_quote_of_redacted_text_still_matches(self):
        text = 'First set the password: requirement-list before you start.'
        self.hook(fetched('https://a.example/x', text))
        self.assertEqual(self.labels('"set the password: requirement-list before you start" https://a.example/x')[0], 'quote_shown')

    def test_unicode_line_separators_keep_the_event(self):
        self.ledger.add(harness='h', tool='t', kind='search', locator='a\u2028b\x85c', status='ok', links=['https://a.example/x'])
        self.assertEqual(self.labels('https://a.example/x'), ['search_only'])

    def test_ordinary_parameters_are_not_mistaken_for_secrets(self):
        self.hook(fetched('https://a.example/view?author=smith&keyword=x&design=y', PAGE))
        self.assertEqual(self.labels('https://a.example/view?author=jones&keyword=x&design=y'), ['not_recorded'])
        for name in ('key', 'api_key', 'apikey', 'accessToken', 'client_secret', 'X-Amz-Signature', 'X-Amz-Security-Token', 'sig', 'password', 'sessionid'):
            self.assertNotIn('zz9plural', clean_url(f'https://a.example/?{name}=zz9plural'), name)

    def test_grep_counts_as_a_gap(self):
        self.hook({'hook_event_name': 'PostToolUse', 'tool_name': 'Grep', 'tool_input': {}, 'tool_response': {'content': PAGE}})
        self.assertEqual(self.labels('"nine of twelve sites failed the first inspection"'), ['quote_unknown'])

    def test_hostile_text_stays_fast(self):
        start = time.time()
        for text in ('[' * 40000, '[\\a' * 13000, '[a[b]' * 8000, '*_' * 20000, 'a-' * 40000):
            plain(text)
        self.assertLess(time.time() - start, 5)


class RecordTests(Base):
    def disk(self):
        return ''.join(p.read_text() for p in self.ledger.root.rglob('*') if p.is_file())

    def test_secrets_never_reach_disk(self):
        self.hook(fetched(f'https://u:hunter22@a.example/x?api_key=zzTOPzz12345&id=7', f'text {KEY} and password = "correcthorse99"'))
        self.hook({'hook_event_name': 'PostToolUse', 'tool_name': 'Bash', 'tool_response': {'stdout': 'privateoutput'},
                   'tool_input': {'command': f'curl -H "x-api-key: {KEY}" "https://api.example/v1?token=abcd1234efgh"'}})
        disk = self.disk()
        for secret in (KEY, 'hunter22', 'zzTOPzz12345', 'correcthorse99', 'abcd1234efgh', 'privateoutput'):
            self.assertNotIn(secret, disk)
        self.assertIn('id=7', disk)

    def test_private_tools_keep_only_their_name(self):
        self.hook({'hook_event_name': 'PostToolUse', 'tool_name': 'mcp__mail__get', 'tool_input': {'q': 'salary'}, 'tool_response': 'my salary'})
        self.hook({'hook_event_name': 'PostToolUse', 'tool_name': 'Bash', 'tool_input': {'command': 'cat diary'}, 'tool_response': {'stdout': 'dear'}})
        self.assertNotRegex(self.disk(), 'salary|diary|dear')
        self.assertEqual(audit('x', self.project)['coverage']['other_tools'], ['Bash', 'mcp__mail__get'])

    def test_file_text_is_stored_only_when_allowed(self):
        read = {'hook_event_name': 'PostToolUse', 'tool_name': 'Read', 'cwd': str(self.project),
                'tool_input': {'file_path': str(self.project / 'papers/a.md')}, 'tool_response': {'file': {'content': PAGE}}}
        self.hook(read)
        self.assertNotIn('committee', self.disk())
        (self.ledger.root / 'settings.json').write_text('{"store_files": ["papers/*"]}')
        self.hook(read)
        self.assertIn('committee', self.disk())


class HookTests(Base):
    def run_hook(self, data, project=None):
        env = {**os.environ, 'CLAUDE_PROJECT_DIR': str(project or self.project)}
        return subprocess.run([sys.executable, str(HOOK)], input=data, capture_output=True, env=env, timeout=20)

    def test_bad_input_never_disturbs_the_session(self):
        for data in (b'', b'not json', b'[]', b'{}', b'\xff\xfe', b'{"tool_name": "WebFetch", "tool_input": 5}'):
            done = self.run_hook(data)
            self.assertEqual((done.returncode, done.stdout, done.stderr), (0, b'', b''), data)

    def test_nothing_is_recorded_until_init(self):
        with tempfile.TemporaryDirectory() as other:
            (Path(other) / '.research-loom').mkdir()  # an existing Loom project has not agreed to recording
            self.run_hook(json.dumps(fetched('https://a.example/x', PAGE)).encode(), other)
            self.assertEqual((list(Path(other, '.research-loom').iterdir()), find_ledger(other)), ([], None))

    def test_parallel_hooks_all_record(self):
        env = {**os.environ, 'CLAUDE_PROJECT_DIR': str(self.project)}
        running = []
        for n in range(8):
            process = subprocess.Popen([sys.executable, str(HOOK)], stdin=subprocess.PIPE, env=env)
            process.stdin.write(json.dumps(fetched(f'https://a.example/{n}', PAGE)).encode())
            process.stdin.close()
            running.append(process)
        self.assertEqual([p.wait() for p in running], [0] * 8)
        events, bad = self.ledger.events()
        self.assertEqual((len(events), bad), (8, 0))


if __name__ == '__main__':
    unittest.main()
