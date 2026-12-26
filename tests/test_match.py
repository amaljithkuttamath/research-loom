from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from research_loom.proof.match import Stream, closest, locate, long_enough  # noqa: E402

# (source, quote). Each quote drops or changes something that alters the meaning.
CLIPPED = [
    ('about 10⁶ cells per dish', 'about 106 cells per dish'), ('about 10⁶ cells per dish', '10 cells per dish'),
    ('about 10⁶ cells per dish', 'about 10'), ('grew by 10^6 cells per', 'by 106 cells per'),
    ('1×10⁻³ mol of salt', '1×10³ mol of salt'), ('1×10⁻³ mol of salt', '1×103 mol of salt'),
    ('x² of the total sum', 'x of the total sum'), ('x² of the total sum', 'x2y of the total sum'),
    ('area of 5 m² per person', 'area of 5 m'), ('charge of Ca²⁺ ions was', 'charge of Ca² ions was'),
    ('H₂O is water in here', 'HO is water in here'),
    ('a change of −5 g per day', '5 g per day'), ('a change of -5 g per day', '5 g per day'),
    ('at −20 °C for two days', '20 °C for two days'), ('about ±3 points of error', '3 points of error'),
    ('about ~30 people came along', '30 people came along'), ('2 n − 1 complex numbers to describe', '1 complex numbers to describe'),
    ('we found p > 0.05 for both groups', '0.05 for both groups'), ('we found p < 0.05 for both groups', 'we found p > 0.05 for both'),
    ('we found p ≤ 0.05 for both groups', 'we found p < 0.05 for both'), ('scores of ≥ 90 were seen here', '90 were seen here'),
    ('a dose of 1.5 g per day', '5 g per day'), ('a dose of 1.5 g per day', 'a dose of 1'), ('it rose by 40.5 points', 'it rose by 40'),
    ('5.0 of the ten sites', '0 of the ten sites'), ('.05 of the ten sites', '05 of the ten sites'),
    ('between 0.5 and 1.5 units', 'between 0.5 and 1'), ('version 2.10 was released today', 'version 2.1 was released today'),
    ('rose 1,5 % in one year', 'rose 1 in one year'), ('at rate 3e-5 for training', 'at rate 3'),
    ('it rose by 40% overall', 'it rose by 40'), ('it rose by 40 percent overall', 'it rose by 40'),
    ('rose 12.5 % in one year', 'rose 12.5'), ('at 20° north of here', 'at 20'),
    ('sales of 3 million units', 'sales of 3'), ('sales of $3 billion in 2020', 'sales of $3'),
    ('a gap of 5 mm was left', 'a gap of 5 mM was left'), ('dose was 5 mg per day', 'dose was 5 Mg per day'),
    ('cost 1,234,567 dollars total', 'cost 1,234'), ('cost 1,234,567 dollars total', '567 dollars total'),
    ('cost 1 234 567 dollars total', '567 dollars total'), ('in tables 5 10 days total', 'in tables 510 days total'),
    ('in 2019 5 people were ill', 'in 20195 people were ill'),
    ('a range of 5-10 days total', 'a range of 510 days total'), ('a range of 5-10 days total', '10 days total'),
    ('a range of 5–10 days total', 'a range of 5'), ('of 75 - 85 ppi is known to', '85 ppi is known to'),
    ('of 75 - 85 ppi is known to', 'of 75'), ('ratio of 3/4 was used here', '4 was used here'), ('ratio of 3/4 was used here', 'ratio of 3'),
    ('non-significant change was seen', 'significant change was seen'), ('the drug was non-toxic to mice', 'toxic to mice'),
    ('unaffected by the drug at all', 'affected by the drug at all'),
    ('model GPT-3.5 was used here', 'model GPT-3 was used here'), ('model GPT-3.5 was used here', 'model GPT-3'),
    ('scans marked urgent [74]. Another', 'scans marked urgent [77]'),
]
SAME = [
    ('about 10⁶ cells per dish', 'about 10⁶ cells per dish'), ('about 10⁶ cells per dish', '10^6 cells per dish'),
    ('at 5 m s⁻¹ in air', 'at 5 m s-1 in air'), ('a change of −5 g per day', '-5 g per day'), ('a dose of 1.5 g per day', '1.5 g per day'),
    ('it rose by 40 % overall', 'rose by 40% overall'), ('cost 1,234,567 dollars', 'cost 1234567 dollars'),
    ('cost 1 234 567 dollars', 'cost 1,234,567 dollars'), ('a range of 5–10 days total', 'a range of 5-10 days'),
    ('we found p > 0.05 for both', 'p>0.05 for both'), ('decision-making is hard here', 'decision making is hard'),
    ('scans marked urgent [74]. Another', 'scans marked urgent [74]'), ('was shown [3] to be true', 'was shown to be true'),
    ('ends with number 40. Next one', 'ends with number 40'), ('The “main” result wasn’t clear', 'the "main" result wasn\'t clear'),
    ('– Chat reports official results', '– Chat reports official results'), ('equal to result + [a], but more efficient', 'result + [a], but more'),
    ('the changes -24% -23%\n2006\n-28% -24% -22%', '-28% -24% -22%'),
]


class MatchTests(unittest.TestCase):
    def test_clipped_or_changed_numbers_signs_and_units_are_refused(self):
        self.assertGreaterEqual(len(CLIPPED), 40)
        self.assertEqual([(s, q) for s, q in CLIPPED if locate(q, s)], [])

    def test_the_same_words_are_located(self):
        self.assertEqual([(s, q) for s, q in SAME if not locate(q, s)], [])

    def test_changed_citation_number_is_refused(self):
        source = 'model and scans marked ‘urgent’ [74]. Another algorithm'
        self.assertTrue(locate('scans marked ‘urgent’ [74].', source))
        self.assertIsNone(locate('scans marked ‘urgent’ [77].', source))

    def test_zero_is_an_interval_not_a_citation(self):
        self.assertIsNone(locate('values in were kept', 'values in [0, 1] were kept'))

    def test_line_break_hyphens_are_rejoined(self):
        self.assertTrue(locate('the effect was large', 'the ef-\nfect was large'))
        self.assertTrue(locate('a well-known effect', 'a well-\nknown effect'))
        self.assertTrue(locate('the effect was large', 'the ef\u00adfect was large'))

    def test_spaces_added_or_lost_in_pdfs_do_not_matter(self):
        self.assertTrue(locate('the introduction was to force developers', 'the introduction wasto force devel opers'))

    def test_words_may_not_be_cut(self):
        self.assertIsNone(locate('ine of twelve sites', 'nine of twelve sites'))
        self.assertIsNone(locate('nine of twelve site', 'nine of twelve sites'))

    def test_japanese_and_chinese_need_no_word_edges(self):
        self.assertTrue(locate('光合成は植物が行う反応である', '一般に光合成は植物が行う反応であると言われる'))

    def test_ellipsis_keeps_order_and_reports_a_skipped_not(self):
        source = 'The drug was safe and it did not in any trial improve overall survival.'
        self.assertEqual(locate('The drug was safe … improve overall survival', source).notes, ['negation_in_gap'])
        self.assertIsNone(locate('improve overall survival … the drug was safe', source))
        self.assertIsNone(locate('drug was safe … improve overall', 'drug was safe' + ' filler' * 200 + ' improve overall'))

    def test_offsets_point_at_the_original_text(self):
        text = 'Before. It  was\nfound [3] that ﬁve sites failed. After.'
        hit = locate('it was found that five sites failed', text)
        self.assertEqual(text[hit.start:hit.end], 'It  was\nfound [3] that ﬁve sites failed')

    def test_closest_passage_is_near_and_unrelated_text_scores_nothing(self):
        text = 'Filler words here. The committee found that nine of twelve sites passed the first inspection. More.'
        share, start, end = closest('the committee found that nine of twelve sites failed the first inspection', text)
        self.assertGreaterEqual(share, .3)
        self.assertIn('nine of twelve sites', text[start:end])
        self.assertEqual(closest('completely different subject matter entirely here', text)[0], 0)

    def test_short_quotes(self):
        self.assertTrue(long_enough('close to zero'))
        self.assertFalse(long_enough('a little'))
        self.assertFalse(long_enough('close to zero', cited=False))

    def test_long_page_is_quick(self):
        import time
        text = 'The number 1,234.5 of cells rose by 40% in 10-20 days [3, 4]. ' * 12000
        began = time.monotonic()
        locate('no such words are here', Stream(text))
        self.assertLess(time.monotonic() - began, 8)


if __name__ == '__main__':
    unittest.main()
