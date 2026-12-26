import contextlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from loom_capture.record import Ledger  # noqa: E402
from research_loom import cli, ops  # noqa: E402
from research_loom.errors import LoomError  # noqa: E402
from research_loom.proof import cite  # noqa: E402
from research_loom.proof.labels import LABELS  # noqa: E402
from research_loom.records.store import Store  # noqa: E402
from research_loom.sources.net import Response  # noqa: E402

FILL = '<p>Ordinary words fill this page so that it is long enough to be read whole.</p>' * 40
PAGE = '<html><title>Inspection report</title>' + FILL + '<p>The committee found that nine of twelve sites failed the first inspection. Costs rose by 40% overall.</p>'
OTHER = '<html><title>Other</title>' + FILL + '<p>Rainfall was unusually heavy across the northern region that spring.</p>'


class Web:
    def __init__(self, **pages):
        self.pages = {'https://a.example/x': PAGE, 'https://b.example/y': OTHER, **pages}
        self.asked = []

    def get(self, url, robots=None):
        self.asked.append(url)
        body = self.pages.get(url)
        if body is None:
            return Response(url, url, 404, reason='fetch_failed', detail='HTTP 404')
        if isinstance(body, Response):
            return body
        return Response(url, url, 200, 'text/html', body.encode())


class CiteTests(unittest.TestCase):
    def claims(self, text):
        return cite.parse(text)[1]

    def rows(self, text):
        return [(e.route, e.quote, e.addresses) for c in self.claims(text) for e in c.evidence]

    def test_notes_links_and_numbered_references(self):
        want = [('typed_quote', 'nine of twelve sites failed', ['https://a.example/x'])]
        self.assertEqual(self.rows('Most sites failed the check.[^1]\n\n[^1]: "nine of twelve sites failed" https://a.example/x'), want)
        self.assertEqual(self.rows('Most sites failed the check.[^a]\n\n[^a]: [Report](https://a.example/x), “nine of twelve sites failed”'), want)
        self.assertEqual(self.rows('It says "nine of twelve sites failed" ([Report](https://a.example/x)).'), want)
        self.assertEqual(self.rows('It says "nine of twelve sites failed" [1].\n\n## References\n\n1. Report. https://a.example/x'), want)
        self.assertEqual(self.rows('> nine of twelve sites failed\n> — [Report](https://a.example/x)'), want)

    def test_a_link_without_words_is_an_address(self):
        self.assertEqual(self.rows('Most of the sites failed the check ([Report](https://a.example/x)).'), [('address_only', '', ['https://a.example/x'])])

    def test_each_quote_gets_the_nearest_address(self):
        rows = self.rows('One says "nine of twelve sites" [a](https://a.example/x) and one "rainfall was unusually heavy" [b](https://b.example/y).')
        self.assertEqual([r[2][0] for r in rows], ['https://a.example/x', 'https://b.example/y'])

    def test_sentences(self):
        text = 'Smith et al. found 3.5 kg in the U.S. sample. "It works. It really does," they said here. The [Next one](https://a.example/x) also held up well. Yes.'
        self.assertEqual([c.text[:9] for c in self.claims(text)], ['Smith et ', '"It works', 'The [Next'])
        text = 'First sentence is long enough here.[^1] [Cioffi](https://a.example/x) pooled eleven separate trials.'
        self.assertEqual([bool(c.evidence) for c in self.claims(text)], [False, True])

    def test_places_point_into_the_report(self):
        text = '# Title\n\n- An item that goes on\n  over two lines, clearly.\n\n> quoted words stand here now\n\n| a | b |\n|---|---|\n| one two three | four five six |\n'
        for claim in self.claims(text):
            self.assertEqual(' '.join(text[claim.start:claim.end].split()), ' '.join(claim.text.split()))

    def test_code_headings_and_sources_are_not_sentences(self):
        text = '# A heading with many words in it\n\n```\ncode with many words in it here\n```\n\n## Sources\n\n- [A long title with many words](https://a.example/x)\n\n## Next\n\nThis sentence is a real one here.'
        self.assertEqual([c.text for c in self.claims(text)], ['This sentence is a real one here.'])

    def test_only_real_source_lists_are_skipped(self):
        text = '\n\nIt says "nine of twelve sites failed" here.'
        for heading, n in {'Sources of error': 1, 'Links between sleep and memory': 1, 'Sources': 0, '7. References': 0, 'Sources consulted': 0,
                           'Sources and further reading': 0, 'References (selected)': 0}.items():
            self.assertEqual(len(self.claims(f'## {heading}{text}')), n, heading)

    def test_many_adjacent_links_are_quick(self):
        import time
        began = time.monotonic()
        self.claims('This is a sentence of words. ' + '[1](https://a.example/x)' * 40 + ' and then lower case')
        self.assertLess(time.monotonic() - began, 1)

    def test_a_tag_belongs_to_the_sentence_before_it(self):
        claims = self.claims('## Q1 One\nIt rose a little in most places that year.[from Q1, C2] A study found that it rose by nine points there.[^1] '
                             'Nobody has checked the other places yet. [limit] The last sentence stands here on its own.\n\n[^1]: "nine of twelve sites failed" https://a.example/x')
        self.assertEqual([(c.kind, len(c.evidence)) for c in claims], [('conclusion', 0), ('from_source', 1), ('limit', 0), ('from_source', 0)])

    def test_declared_kinds(self):
        claims = self.claims('Sites often fail the first check. [background]\n\nSo the rule should change soon. [from 1]\n\nAnd this follows as well too. [from 9]')
        self.assertEqual([c.kind for c in claims], ['background', 'conclusion', 'conclusion_unresolved'])


class CheckTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name).resolve()

    def check(self, text, web=None, **extra):
        return ops.check(text, self.home, net=web or Web(), **extra).data

    def state(self, text, web=None, **extra):
        claim = self.check(text, web, **extra)['claims'][0]
        return claim['state'], claim['reason'] or (claim['evidence'][0]['where'] if claim['evidence'] else '')

    def test_states(self):
        for text, want in {
            'It says "nine of twelve sites failed the first inspection" [a](https://a.example/x).': ('located', 'in the cited source'),
            'It says "nine of twelve sites passed the first inspection" [a](https://a.example/x).': ('wording_differs', ''),
            'It says "purple elephants dance slowly under moonlight tonight" [a](https://a.example/x).': ('not_located', ''),
            'It says "rainfall was unusually heavy across the northern region" [a](https://a.example/x).\n\nSee [b](https://b.example/y) for more on this subject.': ('other_source', ''),
            'It says "nine of twelve sites failed" [a](https://gone.example/x).': ('could_not_check', 'the address did not load'),
            'It says "costs rose by 40" [a](https://a.example/x) in the end.': ('wording_differs', ''),
            'Most of the sites failed the check ([a](https://a.example/x)).': ('source_only', ''),
            'Most of the sites failed the very first check.': ('no_evidence', ''),
        }.items():
            self.assertEqual(self.state(text), want, text)

    def test_a_link_without_a_quote_is_not_called_no_evidence(self):
        claim = self.check('Nine of the twelve sites failed the first inspection ([a](https://a.example/x)).')['claims'][0]
        self.assertEqual(claim['state'], 'source_only')
        self.assertTrue(claim['nearest'])

    def test_an_absence_needs_the_whole_text(self):
        page = PAGE.replace('<title>', '<meta name="citation_pdf_url" content="/p.pdf"><title>')
        self.assertEqual(self.state('It says "purple elephants dance slowly under moonlight" [a](https://c.example/z).', Web(**{'https://c.example/z': page}))[0], 'could_not_check')

    def test_a_blocked_site_is_never_a_miss(self):
        web = Web(**{'https://c.example/z': Response('https://c.example/z', reason='blocked', detail='HTTP 403')})
        self.assertEqual(self.state('It says "nine of twelve sites failed" [a](https://c.example/z).', web), ('could_not_check', 'the site refused Loom'))

    def test_words_elsewhere_prove_nothing_when_the_cited_source_was_not_read(self):
        text = 'It says "rainfall was unusually heavy across the northern region" [a](https://gone.example/x).\n\nSee [b](https://b.example/y) for more on this subject.'
        self.assertEqual(self.state(text), ('could_not_check', 'the address did not load'))
        self.assertEqual(self.check(text)['claims'][0]['evidence'][0]['notes'], ['also_elsewhere'])

    def test_what_the_agent_was_shown_can_rescue_a_quote(self):
        Ledger(self.home).add(harness='t', tool='WebFetch', kind='fetch', locator='https://gone.example/x', status='ok', fidelity='converted',
                              text='We saw that **nine** of twelve sites failed the inspection.')
        self.assertEqual(self.state('It says "nine of twelve sites failed" [a](https://gone.example/x).'),
                         ('located', 'in what the agent was shown; Loom could not open the source itself'))

    def test_other_copy_of_a_paper(self):
        web = Web(**{'https://arxiv.org/abs/2301.00001': '<p>Abstract only here.</p>', 'https://arxiv.org/pdf/2301.00001': PAGE})
        self.assertEqual(self.state('It says "nine of twelve sites failed" [a](https://arxiv.org/abs/2301.00001).', web), ('located', 'in another copy of the same work'))

    def test_offline_uses_stored_text_and_asks_nothing(self):
        text = 'It says "nine of twelve sites failed the first inspection" [a](https://a.example/x).'
        self.check(text)
        web = Web()
        self.assertEqual(self.state(text, web, offline=True)[0], 'located')
        self.assertEqual(web.asked, [])
        self.assertEqual(self.state('It says "nine of twelve sites failed" [a](https://new.example/x).', web, offline=True)[1], 'Loom was offline and holds no copy')

    def test_records_are_kept_private_and_rebuild_the_same_view(self):
        data = self.check('It says "nine of twelve sites failed the first inspection" [a](https://a.example/x).')
        store = Store(self.home)
        self.assertEqual((store.runs / '.gitignore').read_text(), '*\n')
        from research_loom.experience.view import build_view
        again = build_view(data['run'], store)
        self.assertEqual({k: v for k, v in data.items() if k != 'stored_in'}, json.loads(json.dumps(again)))

    def test_no_project_leaves_nothing_behind(self):
        with mock.patch('research_loom.records.store.find_project', lambda *_: None):
            self.assertIsNone(ops.check('Most of the sites failed the very first check.', net=Web()).data['stored_in'])
            with self.assertRaises(LoomError):  # nothing stored to check against
                ops.check('Most of the sites failed the very first check.', offline=True)
        self.assertEqual(list(self.home.iterdir()), [])

    def test_nothing_is_called_verified_or_not_found(self):
        words = json.dumps(LABELS).lower()
        for banned in ('verified', 'not found', 'fake', 'false'):
            self.assertNotIn(banned, words)

    def test_page_holds_hostile_text_safely(self):
        report = ops.check('It says "</script><script>alert(1)</script> nine of twelve" [a](https://a.example/x).', self.home, net=Web())
        page = report.html()
        self.assertEqual(page.count('<script>'), 1)
        self.assertNotIn('/*DATA*/null', page)

    def test_python_and_command_line_agree(self):
        path = self.home / 'r.md'
        path.write_text('It says "nine of twelve sites failed the first inspection" [a](https://a.example/x). Most sites failed the very first check too.')
        out = io.StringIO()
        with mock.patch('research_loom.sources.net.Net', Web), contextlib.redirect_stdout(out):
            code = cli.main(['check', str(path), '--project', str(self.home), '--json'])
        shown, direct = json.loads(out.getvalue()), self.check(path.read_text())
        self.assertEqual(code, 1)
        for key in ('headline', 'summary', 'counts'):
            self.assertEqual(shown[key], direct[key])

    def test_the_hook_loads_only_the_record_and_audit_stays_a_function(self):
        code = ('import sys, loom_capture.adapters.claude_code; assert "research_loom.sources.net" not in sys.modules;'
                'from loom_capture import audit; assert callable(audit); import loom_capture.auditor;'
                'from loom_capture import audit; assert callable(audit)')
        subprocess.run([sys.executable, '-c', code], check=True, env={'PYTHONPATH': str(ROOT / 'src')})

    def test_purge_deletes_stored_checks_too(self):
        from loom_capture.cli import main
        self.check('It says "nine of twelve sites failed the first inspection" [a](https://a.example/x).')
        with contextlib.redirect_stdout(io.StringIO()):
            main(['purge', '--project', str(self.home)])
        left = [p.name for p in (self.home / '.research-loom').rglob('*') if p.is_file()]
        self.assertEqual(set(left), {'.gitignore'})

    def test_a_neighbouring_link_is_not_the_cited_source(self):
        text = 'It says "rainfall was unusually heavy across the northern region" [a](https://a.example/x), unlike [b](https://b.example/y).'
        self.assertEqual(self.state(text), ('located', 'in another source cited near it, not the nearest one'))

    def test_absence_needs_every_cited_source_read(self):
        text = 'It says "purple elephants dance slowly under moonlight tonight" [a](https://a.example/x) [b](https://gone.example/y).'
        self.assertEqual(self.state(text), ('could_not_check', 'the address did not load'))
        self.assertEqual(self.check(text)['claims'][0]['evidence'][0]['address'], 'https://gone.example/y')

    def test_each_version_of_a_paper_is_fetched(self):
        web = Web(**{'https://arxiv.org/pdf/2301.00001v1': PAGE, 'https://arxiv.org/pdf/2301.00001v2': OTHER})
        data = self.check('It says "nine of twelve sites failed" [a](https://arxiv.org/pdf/2301.00001v1).\n\n'
                          'It says "rainfall was unusually heavy" [b](https://arxiv.org/pdf/2301.00001v2).', web)
        self.assertEqual([c['evidence'][0]['where'] for c in data['claims']], ['in the cited source'] * 2)

    def test_an_open_address_helps_when_another_for_the_same_work_is_blocked(self):
        web = Web(**{'https://pub.example/doi/10.1234/abc': PAGE})
        data = self.check('Most sites failed the first check ([a](https://doi.org/10.1234/abc)).\n\n'
                          'It says "nine of twelve sites failed" [b](https://pub.example/doi/10.1234/abc).', web)
        self.assertEqual(data['claims'][1]['state'], 'located')

    def test_malformed_links_do_not_stop_the_check(self):
        page = PAGE + '<a href="http://[x/a.pdf">p</a>'
        self.assertEqual(self.state('It says "nine of twelve sites failed" [a](https://c.example/z).', Web(**{'https://c.example/z': page}))[0], 'located')

        class Broken(Web):
            def get(self, url, robots=None):
                raise RuntimeError('odd')
        self.assertEqual(self.state('It says "nine of twelve sites failed" [a](https://a.example/x).', Broken()), ('could_not_check', 'Loom could not read this page'))
        from research_loom.sources.net import Net
        self.assertEqual(Net().get('http://[abc/z').reason, 'fetch_failed')

    def test_a_tag_does_not_hide_a_failed_quote(self):
        for tag in ('background', 'pending'):
            data = self.check(f'It says "purple elephants dance slowly under moonlight tonight" [a](https://a.example/x). [{tag}]')
            self.assertEqual((data['claims'][0]['state'], data['loose_ends']), ('not_located', 1))

    def test_a_check_does_not_turn_on_recording(self):
        from loom_capture.record import find_ledger
        (self.home / '.research-loom').mkdir()
        self.check('It says "nine of twelve sites failed" [a](https://a.example/x).')
        self.assertIsNone(find_ledger(self.home))

    def test_same_text_at_two_addresses_keeps_both_links(self):
        web = Web(**{'https://c.example/z': PAGE})
        data = self.check('It says "nine of twelve sites failed" [a](https://a.example/x).\n\nIt says "nine of twelve sites failed" [a](https://c.example/z).', web)
        shown = [data['sources'][data['passages'][c['evidence'][0]['passage']]['source']]['address'] for c in data['claims']]
        self.assertEqual(shown, ['https://a.example/x', 'https://c.example/z'])

    def test_places_survive_redaction_and_emoji(self):
        quoted = 'It says "nine of twelve sites failed" [a](https://a.example/x).'
        data = self.check('🎉🎉🎉 The key sk-ant-' + 'a1B2' * 8 + ' is in this long sentence here. ' + quoted)
        span = data['claims'][1]['span']
        self.assertEqual(data['markdown'][span['start']:span['end']], quoted)
        from research_loom.experience.page import for_browser
        page = for_browser(data)
        span = page['claims'][1]['span']
        wide = page['markdown'].encode('utf-16-le')
        self.assertEqual(wide[2 * span['start']:2 * span['end']].decode('utf-16-le'), quoted)

    def test_empty_report(self):
        with self.assertRaises(LoomError):
            ops.check('  ')

    def test_packages_import_in_either_order(self):
        for first, second in (('research_loom.ops', 'loom_capture'), ('research_loom.sources.load', 'loom_capture.auditor'), ('loom_capture', 'research_loom.proof.check')):
            subprocess.run([sys.executable, '-c', f'import {first}, {second}'], check=True, env={'PYTHONPATH': str(ROOT / 'src')})


class StoreTests(unittest.TestCase):
    def test_highest_revision_wins_in_any_line_order(self):
        with tempfile.TemporaryDirectory() as folder:
            store = Store(folder)
            run = store.new_run(question='', kind='check_only', stage='check')
            fields = {'run_id': run, 'span': {}, 'kind': 'from_source', 'evidence': []}
            store.add(run, 'Claim', 'c-1', rev=2, text='new', **fields)
            store.add(run, 'Claim', 'c-1', rev=1, text='old', **fields)
            self.assertEqual(store.view(run)['Claim']['c-1']['text'], 'new')
            with store.path(run).open('a') as stream:
                stream.write('{broken\n')
            self.assertEqual(store.view(run)['Claim']['c-1']['text'], 'new')

    def test_missing_fields_and_odd_ids_are_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            store = Store(folder)
            run = store.new_run(question='', kind='check_only', stage='check')
            with self.assertRaises(ValueError):
                store.add(run, 'Passage', 'p-1', text='x')
            with self.assertRaises(LoomError):
                store.view('../../etc')


if __name__ == '__main__':
    unittest.main()
