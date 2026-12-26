"""Render an audit as one self-contained page: no server, no network requests."""
import html
import json
from pathlib import Path


def render(result, name):
    data = json.dumps(result, ensure_ascii=False).replace('<', '\\u003c').replace('\u2028', '\\u2028').replace('\u2029', '\\u2029')
    page = (Path(__file__).with_name('page.html')).read_text(encoding='utf-8')
    head, tail = page.split('/*DATA*/null')  # report text is inserted once, never re-scanned
    return head.replace('{{name}}', html.escape(name)) + data + tail
