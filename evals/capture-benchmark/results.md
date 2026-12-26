# Results: it depends on the model

Run 2026-12-26 with Claude Code 2.1.358. 30 of 30 runs finished and wrote a report. The method was fixed beforehand in [protocol.md](protocol.md).

| Model alias | Cited links never opened | Median per report | Reports with at least one |
|---|---|---|---|
| haiku | **64 of 71 (90%)** | 100% | 10 of 10 |
| sonnet | 2 of 57 (4%) | 0% | 2 of 10 |
| opus | 0 of 60 (0%) | 0% | 0 of 10 |
| All | 66 of 188 (35%) | 0% | 12 of 30 |

The "All" row is an average of very different models. Do not quote it alone.

**Independent check:** none of the links counted as never opened appears as a WebFetch call in Claude Code's own transcripts. This tests that one label only, not the others.

**Quotes:** of 90 quotes checked, 52 were found in the cited source, 6 on a page naming the same paper, 13 only in an AI-written summary (12 of them haiku), 1 in a different source and 1 nowhere. 17 could not be checked, mostly because the agent read a PDF whose text Loom does not capture.

## Loom changed after the first scoring

The original scores are in [results-original.json](results-original.json), and the final ones in [results.json](results.json). Two labels were unfair to the agents:

- Papers read through Europe PMC but cited by PubMed or PMC address were not recognised. Fixing this changed 8 links. "Never opened" fell from 6 to 2 for sonnet and from 70 to 66 overall. Haiku and opus did not change.
- PDFs were described as returning "no readable text", although the agents had read downloaded copies. This changed wording, not counts.

## What this does not show

- It covers one harness, one vendor, one day and one run per cell.
- An unopened link does not make the claim beside it wrong. Search results also give the agent text.
- Several haiku reports said that they relied on search results. Loom does not detect such disclosures.
- The questions, labels and scoring were written by the tool's authors.
