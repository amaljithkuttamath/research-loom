"""Put each repaired fault back, one at a time, and require the named test to fail.

    python3 evals/checker/mutation.py
"""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
P, S = 'src/research_loom/proof/', 'src/research_loom/sources/'
M, H, C = 'test_match.MatchTests.', 'test_sources.', 'test_check.CheckTests.'
FAULTS = [  # (what goes wrong, file, text now, text with the fault, test that must notice)
    ('numbers may be cut', P + 'match.py', 'and _edges(source, source.pos[i], source.pos[j - 1] + 1)', '', M + 'test_clipped_or_changed_numbers_signs_and_units_are_refused'),
    ('superscripts read as digits', P + 'match.py', "if quote.raised[i] != source.raised[j] and", "if False and", M + 'test_clipped_or_changed_numbers_signs_and_units_are_refused'),
    ('mm equals mM', P + 'match.py', ' and _units(quote, source, i)', '', M + 'test_clipped_or_changed_numbers_signs_and_units_are_refused'),
    ('any citation number matches', P + 'match.py', 'if typed and not (set(typed)', 'if False and not (set(typed)', M + 'test_changed_citation_number_is_refused'),
    ('citation markers block a match', P + 'match.py', 'markers = [m.span() for m in MARKER.finditer(text) if not ZERO.search(m[0])]', 'markers = []', M + 'test_the_same_words_are_located'),
    ('line-break hyphens kept', P + 'match.py', "elif out == '-' and not raised and self._joins(text, at):", 'elif False:', M + 'test_line_break_hyphens_are_rejoined'),
    ('spaces must match', P + 'match.py', "                if c != '\\n' or", "                self._add(chars, ' ', at, False, '')\n                if c != '\\n' or", M + 'test_spaces_added_or_lost_in_pdfs_do_not_matter'),
    ('word edges needed in Japanese', P + 'match.py', "CJK = re.compile('[\\u2e80-", "CJK = re.compile('[\\u9ffe-", M + 'test_japanese_and_chinese_need_no_word_edges'),
    ('skipped "not" goes unreported', P + 'match.py', "notes = ['negation_in_gap'] if", 'notes = [] if', M + 'test_ellipsis_keeps_order_and_reports_a_skipped_not'),
    ('inline tags split words', S + 'html.py', "elif tag not in INLINE and tag not in SKIP:", 'elif tag not in SKIP:', H + 'HtmlTests.test_inline_tags_do_not_split_words'),
    ('superscript tags flattened', S + 'html.py', "raised = shown.strip().translate(UP)", 'raised = shown.strip()', H + 'HtmlTests.test_superscripts_stay_superscripts'),
    ('a page without text counts as complete', S + 'pdf.py', "('none', 'image_only') if drawn", "('full', None) if drawn", H + 'PdfTests.test_each_page_has_its_own_level'),
    ('plain short pages are doubted', S + 'pdf.py', 'return {} if item is None else item.get_object()', 'return item.get_object()', H + 'PdfTests.test_each_page_has_its_own_level'),
    ('page data ignored', S + 'load.py', "html.page_data(raw) if reason", "'' if reason", H + 'LoadTests.test_words_kept_only_in_page_data_can_be_located'),
    ('cover page counts as the paper', S + 'load.py', "level, reason = 'partial', 'landing'", "level, reason = 'full', ''", C + 'test_an_absence_needs_the_whole_text'),
    ('other copies not tried', P + 'check.py', 'list(pool.map(shelf.load_more, need.values()))', 'pass', C + 'test_other_copy_of_a_paper'),
    ('a bare link is "no evidence"', P + 'check.py', "return 'source_only' if claim.evidence else", 'return', C + 'test_a_link_without_a_quote_is_not_called_no_evidence'),
    ('blocked sites count as a miss', P + 'check.py', 'if whole:', 'if own:', C + 'test_a_blocked_site_is_never_a_miss'),
    ('redirects not checked again', S + 'net.py', "raise Refused('only http and https addresses are read')", 'pass', H + 'GuardTests.test_only_plain_web_addresses'),
    ('private addresses allowed', S + 'net.py', 'if not found or not all(public(ip) for ip in found):', 'if not found or not any(public(ip) for ip in found):', H + 'GuardTests.test_one_private_answer_among_public_ones_is_enough_to_refuse'),
]


def run(fault):
    what, file, now, broken, test = fault
    with tempfile.TemporaryDirectory() as folder:
        for part in ('src', 'tests'):
            shutil.copytree(ROOT / part, Path(folder) / part, ignore=shutil.ignore_patterns('__pycache__'))
        path = Path(folder) / file
        text = path.read_text(encoding='utf-8')
        if text.count(now) < 1:
            return what, 'OUT OF DATE: the line to break is gone'
        path.write_text(text.replace(now, broken, 1), encoding='utf-8')
        done = subprocess.run([sys.executable, '-m', 'unittest', 'tests.' + test], cwd=folder, capture_output=True, text=True, timeout=60)
        if 'Ran 1 test' not in done.stderr:
            return what, 'TEST DID NOT RUN'
        return what, 'caught' if done.returncode else 'NOT CAUGHT'


if __name__ == '__main__':
    with ThreadPoolExecutor(4) as pool:
        results = list(pool.map(run, FAULTS))
    for what, outcome in results:
        print(f'{outcome:<12} {what}')
    print(f"{sum(o == 'caught' for _, o in results)} of {len(results)} faults caught")
    sys.exit(any(o != 'caught' for _, o in results))
