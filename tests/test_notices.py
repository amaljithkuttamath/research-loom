import datetime
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'src'), str(ROOT / 'tests')]
from research_loom import ops  # noqa: E402
from research_loom.proof import numbers  # noqa: E402
from research_loom.sources import notices  # noqa: E402
from research_loom.sources.net import Response  # noqa: E402
from test_check import PAGE, Web  # noqa: E402

DOI = 'https://doi.org/10.1000/a'
API = notices.CROSSREF + '10.1000/a'


def work(*updates, title='A paper'):
    return json.dumps({'message': {'DOI': '10.1000/a', 'title': [title], 'updated-by': [
        {'type': t, 'DOI': '10.1000/notice', 'source': 'publisher', 'updated': {'date-parts': [[2020, 1, d]]}} for d, t in enumerate(updates, 1)]}})


class NoticeTests(unittest.TestCase):
    def look(self, body, key='doi:10.1000/a', **identity):
        return notices.look_up(key, identity, Web(**{API: body} if body is not None else {}))

    def test_states(self):
        for updates, want in ((('retraction',), 'retracted'), (('correction',), 'none_recorded'), (('expression_of_concern',), 'concern'),
                              (('expression_of_concern', 'retraction'), 'retracted'), (('retraction', 'reinstatement'), 'none_recorded'), ((), 'none_recorded')):
            self.assertEqual(self.look(work(*updates))['state'], want, updates)
        self.assertEqual(self.look(work(title='RETRACTED: A paper'))['state'], 'retracted')
        self.assertEqual(self.look(work(title='Retracted papers and who cites them'))['state'], 'none_recorded')

    def test_a_failed_lookup_is_not_a_clean_bill(self):
        found = self.look(None)
        self.assertEqual((found['state'], found['reason']), ('could_not_check', 'not_in_crossref'))
        found = self.look(Response(API, API, 503, reason='fetch_failed'))
        self.assertEqual((found['state'], found['reason']), ('could_not_check', 'fetch_failed'))
        self.assertEqual(self.look('not json')['state'], 'could_not_check')

    def test_which_pages_are_looked_up(self):
        self.assertEqual(self.look(None, key='https://a.example/x')['state'], 'not_applicable')
        self.assertEqual(self.look(work('retraction'), key='https://a.example/x', citation_doi='doi:10.1000/a')['state'], 'retracted')
        self.assertEqual(self.look(None, key='arxiv:2401.00001', citation_doi='10.48550/arXiv.2401.00001')['state'], 'not_applicable')

    def test_when_to_look_again(self):
        found = self.look(work())
        self.assertFalse(notices.stale(found))
        self.assertTrue(notices.stale(found, datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(days=31)))
        self.assertTrue(notices.stale({}))


class PageTests(unittest.TestCase):
    def check(self, text, **pages):
        with tempfile.TemporaryDirectory() as folder:
            self.web = Web(**pages)
            return ops.check(text, folder, net=self.web)

    def test_a_retracted_paper_is_named_on_the_sentence_and_at_the_top(self):
        said = 'Most of the sites failed.[^1]\n\n[^1]: "nine of twelve sites failed the first inspection" ' + DOI
        report = self.check(said, **{DOI: PAGE, API: work('retraction')})
        view = report.data
        self.assertEqual((view['claims'][0]['state'], view['claims'][0]['notice']), ('located', 'Cites a retracted paper'))
        self.assertTrue(view['header_lines'][0].startswith('Retracted: '))
        self.assertIn('1 sentence cites it.', view['header_lines'][0])
        self.assertIn('Retracted, 2020-01-01 (recorded by publisher).', [s['notice']['text'] for s in view['sources'].values()])
        self.assertEqual(view['loose_ends'], 1)
        view = self.check(said.replace('failed.', 'failed, in a paper that was later retracted.'), **{DOI: PAGE, API: work('retraction')}).data
        self.assertEqual((view['loose_ends'], view['claims'][0]['notice']), (0, 'Cites a retracted paper'))

    def test_silence_is_worded_as_silence(self):
        view = self.check('Most failed.[^1]\n\n[^1]: "nine of twelve sites failed the first inspection" ' + DOI, **{DOI: PAGE, API: work()}).data
        text = next(iter(view['sources'].values()))['notice']['text']
        self.assertTrue(text.startswith('No retraction recorded in Crossref as of '))

    def test_numbers_the_source_lacks(self):
        view = self.check('Some 47 sites failed.[^1]\n\n[^1]: "nine of twelve sites failed the first inspection" https://a.example/x').data
        self.assertIn('Not in the text Loom read of this source: 47', view['claims'][0]['marks'][0])

    def test_number_rules(self):
        for sentence, source, want in (('About 16 failed', 'it was 15.8', []), ('A 40% share', 'two in five, 0.4', []), ('In 2019, 12 failed', 'twelve failed', []),
                                       ('1,000 people', '1000 people', []), ('37 million', '37,112,004', []), ('5 g', '1.5 g', ['5']), ('41 people', '14 people', ['41'])):
            self.assertEqual(numbers.missing(sentence, [source]), want, sentence)


class LinkedTests(unittest.TestCase):
    COVER = '<html><head><meta name=citation_pdf_url content="/p.pdf"></head><body>' + '<p>About this paper and its many authors.</p>' * 60 + '</body></html>'

    def test_a_quote_in_the_linked_pdf_is_located_and_says_where(self):
        from unittest import mock
        from research_loom.sources import pdf
        cover, paper = 'https://c.example/paper', 'https://c.example/p.pdf'
        said = 'It rose.[^1]\n\n[^1]: "%s" ' + cover
        for words, state in (('the share of failing sites rose in every region', 'located'), ('completely unrelated phrase about marine biology', 'not_located')):
            web = Web(**{cover: self.COVER, paper: Response(paper, paper, 200, 'application/pdf', b'%PDF-1.7')})
            with mock.patch.object(pdf, 'read', return_value=([('We find the share of failing sites rose in every region.', 'full', '')], '')), tempfile.TemporaryDirectory() as folder:
                view = ops.check(said % words, folder, net=web).data
            row = view['claims'][0]['evidence'][0]
            self.assertEqual(row['state'], state)
            if state == 'located':
                self.assertEqual((row['where'], view['passages'][row['passage']]['label']), ('in a PDF linked from the cited page', 'page 1'))
            self.assertEqual(web.asked.count(paper), 1)

    def test_a_refused_paper_is_read_from_an_open_copy(self):
        from unittest import mock
        from research_loom.sources import pdf, versions
        paper = 'https://c.example/p.pdf'
        web = Web(**{DOI: Response(DOI, DOI, 403, reason='blocked'), paper: Response(paper, paper, 200, 'application/pdf', b'%PDF-1.7'),
                     versions.OPENALEX + '10.1000/a': '{"locations": [{"is_oa": false, "pdf_url": "https://c.example/closed.pdf"}, {"is_oa": true, "pdf_url": "https://c.example/p.pdf"}]}'})
        with mock.patch.object(pdf, 'read', return_value=([('We find the share of failing sites rose in every region.', 'full', '')], '')), tempfile.TemporaryDirectory() as folder:
            view = ops.check('It rose.[^1]\n\n[^1]: "the share of failing sites rose in every region" ' + DOI, folder, net=web).data
        self.assertEqual(view['claims'][0]['evidence'][0]['where'], 'in another copy of the same work')
        self.assertNotIn('https://c.example/closed.pdf', web.asked)

    def test_a_link_that_is_not_a_pdf_ends_the_hop(self):
        cover = 'https://c.example/paper'
        web = Web(**{cover: self.COVER, 'https://c.example/p.pdf': self.COVER})
        with tempfile.TemporaryDirectory() as folder:
            view = ops.check('It rose.[^1]\n\n[^1]: "the share of failing sites rose in every region" ' + cover, folder, net=web).data
        self.assertEqual(view['claims'][0]['state'], 'could_not_check')


if __name__ == '__main__':
    unittest.main()
