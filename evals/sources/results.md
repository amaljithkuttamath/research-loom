# Finding the text, and retraction notices

Run 2026-12-26 on one cloud machine. Bars are from `docs/plan/build-order.md`, slice 3.

| Measure | Target | Result |
|---|---|---|
| True quotes located behind a cover page (45 pages, 27 sites, 90 quotes) | 80% | **85 of 90 (94%)** |
| The same quotes with one word changed, accepted | 0 | 0 of 90 |
| Quotes from an unrelated paper, accepted | 0 | 0 of 45 |
| Papers known to be retracted or under a concern, shown as such | 20 of 20 | 26 of 26 |
| Quotes written by agents in 20 real runs that Loom could not check | at most 15% | 4 of 354 (1%) |
| Those quotes called "not located" | at most 2% | 0 |
| False alarms of the number check | measured | see below |
| Earlier quote sets A and B | unchanged | 132 of 153 and 125 of 130, 0 altered quotes accepted |

## How the cover-page test works

`cover_pages.py` opens the pages in `cover_pages.txt`, takes two sentences from each linked PDF with another PDF reader, and cites the cover page for them. The page list was written down before the first run. Of about 90 addresses, 55 led to a PDF Loom could find. Ten were left out: 8 because the site refused the PDF, 2 because no clean sentences came out. The result therefore says nothing about sites that refuse Loom, or about PDFs whose link Loom did not see.

After the page list was first opened, two repository systems that name the PDF in their own way were added, and a "Download" link to another site now counts. Those changes were made on this list, so it is no longer an unseen test. On pages with several undeclared PDFs (4 pages, 8 quotes), 7 were located, so that rule stays.

The 5 misses: 4 "could not check", 1 "wording differs".

## Retractions

`retractions.py` draws papers at random. 20 come from Crossref's own notices, so they show that the lookup works, not that Crossref is complete. The other 6 were found through PubMed, and Crossref knew all 6. Four well-known papers without a notice were reported as "none recorded".

A page without a DOI or PubMed number is not looked up, and the page says so for that source. In 20 real runs that was 70 of 87 cited pages. arXiv papers are not looked up, because Crossref does not hold them. None of the 17 papers looked up in those runs had a notice.

## The number check

A number in a sentence that stands nowhere in the source is put on the list to fix. On 749 real sentences with a located quote the first version raised 21, all of them the year of a paper whose own text does not give it. Bare years are now skipped, and none was left. When one digit was changed in 303 sentences, it noticed 173 (57%): a wrong number often happens to stand elsewhere in a long paper. Compared with the quoted passage alone it noticed 275 (91%), but 31 of 749 good sentences were raised too, so that is only a note on the page.

## Open copies

OpenAlex was tried on 6 refused or failed papers with a DOI. It gave the full text of 3, one of which had no other copy, so it was added as a last resort. No key or email is sent. Unpaywall needs an email address and is not used. Crossref's links between a preprint and its published version were not tried.
