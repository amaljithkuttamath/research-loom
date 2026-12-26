"""PDF text page by page, with an honest level for each page."""
import io
import logging
import re
from pathlib import Path
import statistics
import sys
import time
import unicodedata

MAX_PAGES, SECONDS = 2000, 20
SPARSE = .25  # share of a typical page's text; set by looking at 47 pages from 34 PDFs


def read(data, seconds=SECONDS):
    """Return (pages, reason). Each page is (text, level, reason); `reason` is set when nothing could be read."""
    try:
        import pypdf
    except ImportError:
        try:  # a plugin install has no pip step, so it carries its own copy
            sys.path += [str(p) for p in (Path(__file__).resolve().parents[3] / 'vendor').glob('*.whl') if str(p) not in sys.path]
            import pypdf
        except ImportError:
            return [], 'unsupported_type'
    logging.getLogger('pypdf').setLevel(logging.CRITICAL)
    began, pages = time.monotonic(), []
    try:
        document = pypdf.PdfReader(io.BytesIO(data))
        if document.is_encrypted and not document.decrypt(''):
            return [], 'encrypted_pdf'
        total = len(document.pages)
        for number in range(min(total, MAX_PAGES)):
            if time.monotonic() - began > seconds:
                break
            page = document.pages[number]
            try:
                text = clean(page.extract_text() or '')
            except Exception:  # one broken page must not lose the others
                pages.append(('', 'none', 'unreadable_pdf'))
                continue
            pages.append((text, 'partial', 'garbled_text') if garbled(text) else (text, *level(text, page)))
        pages += [('', 'none', 'time_limit')] * (min(total, MAX_PAGES + 1) - len(pages))
    except Exception as error:
        name = type(error).__name__
        return [], 'encrypted_pdf' if 'Crypt' in name or 'Dependency' in name else 'unreadable_pdf'
    typical = statistics.median([solid(t) for t, *_ in pages] or [0])
    return [(t, 'partial', 'low_text_with_image') if state == 'image' and solid(t) < typical * SPARSE
            else (t, 'full', None) if state == 'image' else (t, state, why) for t, state, why in pages], None


def solid(text):
    return len(re.sub(r'\s', '', text))


def garbled(text):
    """Fonts without a letter table come out as codes: /g79/g114, (cid:12), or private-use characters."""
    codes = re.findall(r'(?:/[A-Za-z]{0,6}\d{1,5}(?=[/\s]|$))|\(cid:\d+\)|[\ufffd\ue000-\uf8ff]', text)
    return sum(map(len, codes)) > .2 * max(1, solid(text))


def level(text, page):
    if solid(text) >= 20 and solid(text) > 1500:
        return 'full', None
    drawn = has_image(page)
    if solid(text) < 20:
        return ('none', 'image_only') if drawn else ('full', None)
    return ('image', None) if drawn else ('full', None)


def has_image(page, depth=0):
    """A sizeable picture, or enough drawing that text may have been turned into shapes."""
    try:
        data = page.get_contents() if depth == 0 else page
        data = data.get_data() if data else b''
        if re.search(rb'(?:^|\s)BI\s+/', data) or len(re.findall(rb'\s[cl]\s', data)) > 2000:
            return True
        for item in opened(opened(page.get('/Resources')).get('/XObject')).values():
            item = opened(item)
            if item.get('/Subtype') == '/Image' and item.get('/Width', 0) * item.get('/Height', 0) > 40000:
                return True
            if item.get('/Subtype') == '/Form' and depth < 3 and has_image(item, depth + 1):
                return True
    except Exception:
        return True  # cannot tell, so do not claim the page is complete
    return False


def opened(item):
    return {} if item is None else item.get_object()


def clean(text):
    text = re.sub('[\ufffe\x02]', '\u00ad', text.replace('\r', '\n'))
    text = re.sub(r'[\x00-\x01\x03-\x08\x0b\x0c\x0e-\x1f]', ' ', text)
    return unicodedata.normalize('NFC', text)
