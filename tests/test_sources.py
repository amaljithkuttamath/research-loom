import gzip
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
import os
import sys
import threading
import unittest
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from research_loom.proof.match import Stream, locate  # noqa: E402
from research_loom.sources import html, net, pdf  # noqa: E402
from research_loom.sources.load import from_response  # noqa: E402

try:
    import pypdf  # noqa: F401
except ImportError:
    pypdf = None


def answers(*ips):
    return lambda host, port, **_: [(2, 1, 6, '', (ip, port)) for ip in ips]


def reply(body, kind='text/html', url='https://a.example/x', **extra):
    return net.Response(url, url, 200, kind, body if isinstance(body, bytes) else body.encode(), **extra)


class GuardTests(unittest.TestCase):
    def test_private_addresses_are_refused(self):
        for ip in ('127.0.0.1', '10.0.0.1', '192.168.1.1', '169.254.169.254', '100.64.0.1', '0.0.0.0', '224.0.0.1', '::1', 'fd00::1',
                   'fe80::1', '::ffff:127.0.0.1', '::ffff:169.254.169.254', '64:ff9b::7f00:1', '2002:7f00:1::'):
            with self.assertRaises(net.Refused, msg=ip):
                net.resolve('a.example', 443, False, answers(ip))

    def test_one_private_answer_among_public_ones_is_enough_to_refuse(self):
        self.assertEqual(net.resolve('a.example', 443, False, answers('93.184.216.34')), ['93.184.216.34'])
        with self.assertRaises(net.Refused):
            net.resolve('a.example', 443, False, answers('93.184.216.34', '10.0.0.1'))

    def test_local_names_are_refused_even_behind_a_proxy(self):
        for host in ('localhost', 'db', 'x.internal', 'printer.local', '127.0.0.1', '169.254.169.254', '::1'):
            with self.assertRaises(net.Refused, msg=host):
                net.resolve(host, 80, True)

    def test_only_plain_web_addresses(self):
        for url in ('file:///etc/passwd', 'ftp://a.example/', 'gopher://a.example', 'http://user:pw@a.example/', 'https://', 'http://a.example:x/'):
            with self.assertRaises(net.Refused, msg=url):
                net.split(url)
        self.assertNotIn('\n', net.split('http://a.example/a%0ab?q=1\r\nHost: evil')[3])


class FetchTests(unittest.TestCase):
    def serve(self, *steps, robots=(404, None, '', b'', False, None, 'pinned')):
        self.asked, steps = [], list(steps)

        def once(url, deadline, accept, limit):
            if url.endswith('/robots.txt'):
                return robots
            net.split(url)
            self.asked.append(url)
            return steps.pop(0)
        return net.Net(interval=0, once=once)

    @staticmethod
    def page(status=200, location=None, body=b'ok', after=None):
        return status, location, 'text/plain', body, False, after, 'pinned'

    def test_every_redirect_is_checked_again(self):
        got = self.serve(self.page(302, 'file:///etc/passwd')).get('https://a.example/')
        self.assertEqual((got.reason, got.body), ('fetch_failed', b''))

    def test_redirects_stop(self):
        got = self.serve(*[self.page(302, f'/{n}') for n in range(20)]).get('https://a.example/')
        self.assertEqual(got.reason, 'fetch_failed')
        self.assertLessEqual(len(self.asked), net.MAX_REDIRECTS + 1)

    def test_refusals_and_failures_are_told_apart(self):
        self.assertEqual(self.serve(self.page(403)).get('https://a.example/').reason, 'blocked')
        self.assertEqual(self.serve(self.page(404)).get('https://a.example/').reason, 'fetch_failed')

    def test_one_retry_when_busy(self):
        self.assertEqual(self.serve(self.page(503, after='0'), self.page()).get('https://a.example/').body, b'ok')
        self.assertEqual(self.serve(self.page(503, after='0'), self.page(503)).get('https://a.example/').reason, 'fetch_failed')

    def test_robots_rules_are_followed(self):
        rules = b'User-agent: *\nDisallow: /private\nAllow: /private/open\nDisallow: /*.zip$\n\nUser-agent: other\nDisallow: /\n'
        client = self.serve(self.page(), self.page(), robots=(200, None, '', rules, False, None, 'pinned'))
        self.assertEqual(client.get('https://a.example/private/x').reason, 'robots')
        self.assertEqual(client.get('https://a.example/f.zip').reason, 'robots')
        self.assertEqual(client.get('https://a.example/private/open').reason, '')
        self.assertEqual(client.get('https://a.example/x').reason, '')

    def test_a_hostile_robots_pattern_costs_nothing(self):
        import time
        began = time.monotonic()
        self.assertTrue(net.permits([(False, '/' + '*a' * 20 + '$')], '/' + 'a' * 60 + 'b'))
        self.assertLess(time.monotonic() - began, 1)
        self.assertFalse(net.permits([(False, '/*a*b$')], '/xaxb'))
        self.assertTrue(net.permits([(False, '/ab*b$')], '/ab'))
        self.assertFalse(net.permits([(False, '/x$')], '/x'))
        self.assertTrue(net.permits([(False, '/x$')], '/xy'))

    def test_offline_switch(self):
        with mock.patch.dict(os.environ, RLOOM_OFFLINE='1'):
            self.assertEqual(self.serve().get('https://a.example/').reason, 'offline')
        self.assertEqual(self.asked, [])

    def test_real_connection_limits_size_and_unpacked_size(self):
        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                body = gzip.compress(os.urandom(50_000))[:20_000] if 'half' in self.path else gzip.compress(b'a' * 5_000_000) if 'zip' in self.path else b'b' * 300_000
                self.send_response(200)
                self.send_header('Content-Length', str(len(body)))
                if 'zip' in self.path:
                    self.send_header('Content-Encoding', 'gzip')
                self.end_headers()
                try:
                    self.wfile.write(body)
                except OSError:
                    pass

            def log_message(self, *_):
                pass
        server = HTTPServer(('127.0.0.1', 0), Handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        with mock.patch.object(net, 'resolve', lambda *_: ['127.0.0.1']), mock.patch.object(net, '_proxy', lambda *_: None):
            base = f'http://a.example:{server.server_port}'
            client = net.Net(interval=0, robots=False)
            for path in ('/zip', '/big'):
                got = client.get(base + path, limit=100_000)
                self.assertEqual((len(got.body), got.truncated), (100_000, True), path)
            self.assertFalse(client.get(base + '/big').truncated)
            self.assertTrue(client.get(base + '/halfzip').truncated)
        self.assertEqual(net.Net(interval=0).get(base + '/').reason, 'fetch_failed')  # the guard itself, unpatched


class HtmlTests(unittest.TestCase):
    def test_inline_tags_do_not_split_words(self):
        self.assertIn('Bold start of a word', html.read('<p><b>B</b>old <i>st</i>art of a w<span>or</span>d</p>').text)

    def test_blocks_do_not_join_words(self):
        self.assertEqual(html.read('<p>one</p><p>two</p><ul><li>three<li>four</ul>').text.split(), ['one', 'two', 'three', 'four'])

    def test_superscripts_stay_superscripts(self):
        page = html.read('<p>about 10<sup>6</sup> cells, 5 m s<sup>−1</sup>, up to 2<sup>31</sup>-3, NO&lt;sub&gt;2&lt;/sub&gt; too</p>')
        self.assertIn('10⁶ cells, 5 m s⁻¹, up to 2³¹-3, NO2 too', page.text)
        self.assertEqual(page.markers, [])

    def test_citation_markers_are_marked_not_removed(self):
        page = html.read('<p>It was shown<sup><a href="#r3">3</a></sup> to be <sup>[<a href="#r4">4</a>]</sup> true.</p>')
        self.assertEqual([page.text[a:b] for a, b in page.markers], ['3', '[4]'])
        self.assertTrue(locate('it was shown to be true', Stream(page.text, page.markers)))

    def test_subscripts_after_a_number_stay_apart(self):
        text = html.read('<p>base 10<sub>5</sub> cells and CO<sub>2</sub> levels</p>').text
        self.assertIn('10₅ cells and CO2 levels', text)
        self.assertIsNone(locate('base 105 cells and', text))

    def test_typed_and_linked_citations_on_one_page(self):
        page = html.read('<p>Costs rose<sup><a href="#r1">1</a></sup> a lot. It was shown [3] to be true [<a href="#r4">4</a>, <a href="#r5">5</a>] here.</p>')
        self.assertTrue(locate('Costs rose a lot. It was shown to be true here', Stream(page.text, page.markers)))

    def test_scripts_and_hidden_characters(self):
        page = html.read('<title>T</title><script>var a="secret"</script><style>p{}</style><p>re\u202eal te\U000e0041xt</p>')
        self.assertEqual((page.text.strip(), page.title), ('real text', 'T'))


class LoadTests(unittest.TestCase):
    long = '<html><body>' + '<p>Ordinary words fill this page so that it is long enough.</p>' * 60

    def level(self, *args, **extra):
        copy = from_response(reply(*args, **extra))
        return copy.complete, copy.shortfall()[0]

    def test_complete_and_doubtful_pages(self):
        self.assertEqual(self.level(self.long), (True, ''))
        self.assertEqual(self.level('<html><p>Short.</p>'), (False, 'short_page'))
        self.assertEqual(self.level(self.long + '<script>' + 'x' * 400000 + '</script>'), (False, 'script_built'))
        self.assertEqual(self.level(self.long, truncated=True), (False, 'truncated'))
        self.assertEqual(self.level(self.long, url='https://arxiv.org/abs/2301.00001'), (False, 'abstract_only'))
        self.assertEqual(self.level(b'\x89PNG\0\0\0', 'image/png'), (False, 'unsupported_type'))

    def test_a_cover_page_for_a_pdf_is_not_the_whole_source(self):
        self.assertEqual(self.level('<meta name="citation_pdf_url" content="/p.pdf">' + self.long), (False, 'landing'))
        self.assertEqual(self.level(self.long + '<a href="/files/report.pdf">Read it</a>'), (False, 'linked_document_not_read'))
        self.assertEqual(self.level(self.long + '<a href="https://b.other/report.pdf">Elsewhere</a>'), (True, ''))

    def test_words_kept_only_in_page_data_can_be_located(self):
        words = 'These exact words live only inside the page data of this site.'
        copy = from_response(reply(self.long + '<script>{"body":"' + words + '"}' + 'x' * 400000 + '</script>'))
        self.assertIsNotNone(locate(words, copy.text))
        self.assertFalse(copy.complete)

    def test_an_empty_reply_is_not_a_source(self):
        for body in (b'', b'Access denied'):
            self.assertEqual(self.level(body, 'text/plain'), (False, 'short_page'))

    def test_a_paper_record_without_a_body_is_only_an_abstract(self):
        from research_loom.sources.versions import copies

        class Pmc:
            def __init__(self, xml):
                self.xml = xml

            def get(self, url, robots=None):
                if 'fullText' in url:
                    return reply(self.xml, 'text/xml', url)
                return reply('{"resultList":{"result":[{"pmcid":"PMC1","isOpenAccess":"Y"}]}}', 'application/json', url)
        words = '<p>Ordinary words fill this page so that it is long enough.</p>' * 60
        for xml, want in ((f'<article><front>{words}</front></article>', False), (f'<article><body>{words}</body></article>', True)):
            self.assertEqual([c.complete for c in copies('https://doi.org/10.1234/x', 'doi:10.1234/x', Pmc(xml))], [want])

    def test_encodings_json_and_markdown(self):
        self.assertIn('café', from_response(reply('café'.encode('latin-1'), 'text/plain; charset=iso-8859-1')).text)
        self.assertIn('a "b" 5', from_response(reply('{"x":["a \\"b\\" 5"]}', 'application/json')).text)
        self.assertIn('some bold link text', from_response(reply('some **bold** [link](https://b.example) text', 'text/markdown')).text)

    def test_secrets_are_removed_before_storing(self):
        self.assertNotIn('a1B2a1B2', from_response(reply('key sk-ant-' + 'a1B2' * 8, 'text/plain')).text)


def make_pdf(*pages):
    """Pages are (text, has image)."""
    objects, kids = [b'<</Type/Catalog/Pages 2 0 R>>', b'', b'<</Type/Font/Subtype/Type1/BaseFont/Helvetica>>',
                     b'<</Type/XObject/Subtype/Image/Width 300/Height 300/ColorSpace/DeviceGray/BitsPerComponent 8/Length 0>>stream\n\nendstream'], []
    for text, image in pages:
        lines = b''.join(b'(' + line.encode() + b') Tj 0 -14 Td ' for line in text.split('\n'))
        data = b'BT /F1 11 Tf 40 760 Td ' + lines + b'ET' + (b' /I Do' if image else b'')
        objects.append(b'<</Length %d>>stream\n%s\nendstream' % (len(data), data))
        resources = b'<</Font<</F1 3 0 R>>' + (b'/XObject<</I 4 0 R>>' if image else b'') + b'>>'
        objects.append(b'<</Type/Page/Parent 2 0 R/MediaBox[0 0 612 792]/Resources %s/Contents %d 0 R>>' % (resources, len(objects)))
        kids.append(b'%d 0 R' % len(objects))
    objects[1] = b'<</Type/Pages/Count %d/Kids[%s]>>' % (len(kids), b' '.join(kids))
    out, places = b'%PDF-1.4\n', []
    for n, body in enumerate(objects, 1):
        places.append(len(out))
        out += b'%d 0 obj%s\nendobj\n' % (n, body)
    start = len(out)
    out += b'xref\n0 %d\n0000000000 65535 f \n' % (len(objects) + 1) + b''.join(b'%010d 00000 n \n' % p for p in places)
    return out + b'trailer<</Size %d/Root 1 0 R>>\nstartxref\n%d\n%%%%EOF' % (len(objects) + 1, start)


@unittest.skipUnless(pypdf, 'pypdf is not installed')
class PdfTests(unittest.TestCase):
    body = '\n'.join(['Ordinary words fill this line of the page nicely.'] * 30)

    def test_each_page_has_its_own_level(self):
        pages, reason = pdf.read(make_pdf((self.body, False), ('', True), ('Short last page.' * 2, False), ('', False), ('A caption only, no more.', True), (self.body, True), (self.body, False), (self.body, False)))
        self.assertIsNone(reason)
        self.assertEqual([p[1:] for p in pages], [('full', None), ('none', 'image_only'), ('full', None), ('full', None),
                                                  ('partial', 'low_text_with_image'), ('full', None), ('full', None), ('full', None)])

    def test_the_part_names_the_page(self):
        copy = from_response(reply(make_pdf((self.body, False), ('', True)), 'application/pdf'))
        self.assertEqual(copy.shortfall(), ('image_only', 'page 2'))

    def test_letters_without_a_table_are_not_text(self):
        raw = make_pdf((self.body, False)).replace(b'/BaseFont/Helvetica>>', b'/BaseFont/Helvetica/Encoding<</Differences[32' + b''.join(
            b'/g%d' % n for n in range(32, 127)) + b']>>>>')
        self.assertEqual(from_response(reply(raw, 'application/pdf')).shortfall(), ('garbled_text', 'page 1'))

    def test_broken_file(self):
        self.assertEqual(from_response(reply(b'%PDF-1.4 nonsense', 'application/pdf')).reason, 'unreadable_pdf')


if __name__ == '__main__':
    unittest.main()
