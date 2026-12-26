# Step 1 results: the quote checker

Run 2026-12-26 on one cloud machine. Re-run with `replay.py`, `clipped.py` and `mutation.py` in this folder. The first two need the earlier trial's saved pages, which are not in the repository because they hold other people's text.

| Measure | Target | Result |
|---|---|---|
| True quotes located, set A (153) | 134 | **132, missed by 2** |
| True quotes located, set B (130) | 125 | 125 |
| True quotes called "not located", A and B | at most 1 and 3 | 0 and 0 |
| Altered or invented quotes accepted, A and B (342) | 0 | 0 |
| Hand-written clipped numbers, signs, units, exponents accepted (56) | 0 of at least 40 | 0 |
| Repaired faults put back that a named test catches | all | 20 of 20 |
| Older tests for capture | pass | pass |

**The two missed on set A** dropped a maths symbol: `231` for 2³¹, and `1/ t` for 1/√t. The rule that refuses clipped numbers refuses them, and the reader is shown the closest passage. The rule was not loosened to reach 134.

**Real numbers cut automatically** (4,183 cuts on the trial's saved pages): 4 accepted, all the same table row, where a dash is an empty cell and not a minus sign. The first run accepted 14, which found a missing rule for dashes with spaces ("75 - 85", "n − 1"). In 111 cases the uncut words were refused too. The ones read by hand were mostly samples that still began or ended inside a word or number; the rest were not read.

**PDF pages** (34 files, 1,096 pages): 18 pages are flagged as possibly holding text in a picture. All 18 were looked at and do hold a picture; some, such as a seal or a signature, hide no useful text. Looking first found seven plain pages flagged by mistake and one figure missed, both now fixed. The 24 emptiest pages called complete were looked at before that fix. The other pages were not, so this is not a full hand-marked set, which was the target.

**Summary pages for a paper** (9 quotes that exist only in the linked PDF): the old rules called 7 "not found". Now all 9 read "could not check". Following the PDF link comes in step 3.

**Real reports** (48 saved reports, 1,134 sentences, live pages): 234 quotes, 206 located, 26 could not be checked, 2 questioned. 5 of the 206 stand in a source cited near the quote but not nearest to it, and are labelled so. Of the 2 questioned, one is an altered quote confirmed by hand. The other cites a WHO summary page for words that stand in another cited source.

One quote already known to be wrong now reads "could not check" and not "not located". Two sources are cited around it, and one page of the second may hold text in a picture. That is the price of never claiming an absence without reading everything.

Two in three sentences give no evidence at all, which is a fact about how the reports were written.

11 quotes could not be checked because the site's robots.txt asks automated readers to stay away. 2 of the cited addresses are affected.

## Review

A review of this change after the measurements found 17 faults that matter, each reproduced and now fixed with its own test. The numbers above are from after those fixes. The worst: words found in a neighbouring link were credited to the cited source, a check switched on agent recording by creating its folder, and one malformed link stopped the whole check.

## What this does not show

- The quotes in A and B were picked by us, mostly in English. Set A was used to repair the older rules, and set B has now been looked at too, so neither is a fresh test any more.
- "Located" means the words are there. Nothing here checks whether they support the sentence.
- Reports by other vendors' models were not tested.
