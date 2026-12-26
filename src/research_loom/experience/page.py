"""Render a view as one self-contained page: no server, no network requests."""
from bisect import bisect_left
import html
import json
from pathlib import Path


def render(view, name='Report'):
    data = json.dumps(for_browser(view), ensure_ascii=False).replace('<', '\\u003c').replace('\u2028', '\\u2028').replace('\u2029', '\\u2029')
    page = Path(__file__).with_name('page.html').read_text(encoding='utf-8')
    head, tail = page.split('/*DATA*/null')  # report text is inserted once, never scanned again
    notes = ''.join(f"<li>{html.escape(c['text'])} <b>{html.escape(view['labels'][c['state']]['name'])}</b></li>" for c in view['claims'])
    return head.replace('{{name}}', html.escape(name)) + data + tail.replace('{{plain}}', f'<ol>{notes}</ol>')


def for_browser(view):
    """JavaScript counts an emoji as two characters, so offsets move by one for each before them."""
    wide = [i for i, c in enumerate(view['markdown']) if ord(c) > 0xffff]
    if not wide:
        return view

    def moved(place):
        return {**place, 'start': place['start'] + bisect_left(wide, place['start']), 'end': place['end'] + bisect_left(wide, place['end'])}
    return {**view, 'blocks': [moved(b) for b in view['blocks']], 'claims': [{**c, 'span': moved(c['span'])} for c in view['claims']]}
