# Results: it depends on the model

Run 2026-12-26 with Claude Code 2.1.358. 30 of 30 runs finished and wrote a report. The method was fixed beforehand in [protocol.md](protocol.md).

| Model alias | Cited links | Opened, full page shown | Partly shown | Abstract only | File Loom could not read | Named on another opened page | Failed or blocked | Never opened |
|---|---|---|---|---|---|---|---|---|
| haiku | 71 | 1 (1%) | 0 | 2 | 1 | 0 | 3 | **64 (90%)** |
| sonnet | 57 | 26 (46%) | 10 | 3 | 5 | 10 | 1 | 2 (4%) |
| opus | 60 | 28 (47%) | 9 | 3 | 12 | 8 | 0 | 0 |

"Never opened" was the main measure fixed beforehand. On its own it flatters sonnet and opus: Loom saw a full page for fewer than half of their links. That does not mean the rest were unread. Most of the gap is long pages, PDFs that the agent read directly, and papers seen through another site.

Median share never opened per report: haiku 100%, sonnet 0%, opus 0%. Do not quote the average of all models (66 of 188) as if it described agents in general.

**Transcript check:** no link counted as never opened appears as a WebFetch call in Claude Code's own transcripts. The protocol calls this an independent check, which is too strong. It uses the same harness and the same address matching as Loom, tests one label, and cannot catch a redirect the tool did not report.

**Quotes:** of 90 quotes checked, 52 were found in the cited source, 6 on a page naming the same paper, 13 only in an AI-written summary (12 of them haiku), 1 in a different source and 1 nowhere. 17 could not be checked, mostly because the agent read a PDF whose text Loom does not capture.

## Loom changed after the first scoring

The original scores are in [results-original.json](results-original.json), and the final ones in [results.json](results.json). Two labels were unfair to the agents:

- Papers read through Europe PMC but cited by PubMed or PMC address were not recognised. Fixing this changed 8 links. "Never opened" fell from 6 to 2 for sonnet and from 70 to 66 overall. Haiku and opus did not change.
- PDFs were described as returning "no readable text", although the agents had read downloaded copies. This changed wording, not counts.

## Conditions the protocol did not disclose

- Runs used a cloud machine. Of 344 fetches, 100 failed (51 with HTTP 403) and 31 more returned a browser check. A home connection may give different results.
- Three pilot runs with other questions came first, while the labels were still being changed. Two of them, both haiku, prompted this benchmark. They are not included here.
- 735 sentences without a quote were not checked, against 90 quotes that were.

## What this does not show

- It covers one harness, one vendor, one day and one run per cell.
- An unopened link does not make the claim beside it wrong. Search results also give the agent text.
- Several haiku reports said that they relied on search results. Loom does not detect such disclosures.
- The questions, labels and scoring were written by the tool's authors.

An independent reviewer agent, given the source of eight related projects, found the framing problems corrected above.
