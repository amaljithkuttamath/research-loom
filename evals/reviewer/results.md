# How good is the AI reader?

Run 2026-12-26 with `run.py` on the 338 sentences with a located quote from the twenty final runs of step 2. Code altered 51 of them so that they no longer fit their passage (a number changed, or a direction word turned round). The reader gets the prompt the product uses, and one attempt.

| | Haiku | Sonnet |
|---|---|---|
| Altered sentences passed as covered | 0 of 51 | 0 of 51 |
| Altered sentences with no usable answer | 6 | 2 |
| Untouched: no concern | 178 of 287 | 224 of 287 |
| Untouched: questioned (conflict, or no support) | 3 | 4 |
| Untouched: a detail the quote does not show | 84 | 56 |
| Untouched: no usable answer | 22 | 3 |

In a real run an unusable answer is refused with the reason, and the reader can correct it.

**The four sentences Sonnet questioned**, read by the assistant that built this: three were right (the "no first-year gain" sentence, a quote about something else, a sign said to flip that did not) and one was a false alarm.

**The 56 details** are mostly true statements about this one quote and small in effect: "in Norway" or "77 units" stands elsewhere in the source. Some matter, such as a brief citing one meta-analysis for "two meta-analyses". So the page shows them as a quiet note, and only the first kind gets a question mark.

## The first version was worse

It marked names such as "A 2024 meta-analysis" as unsupported, and many of its answers were unusable (Haiku 78 of 338, Sonnet 29). The prompt now has a separate, neutral status for words that only name the source. The table is measured on the same sentences the prompt was corrected on, so expect somewhat worse on new ones.

## What this does not show

- Altered sentences are easier to catch than the mistakes a writer makes.
- Nobody but the builder has judged the flags. How many real mistakes were missed is unknown.
- The plan asks for 200 sentences labelled by two people before opinions are shown without a warning. That has not been done, so the page says it is an opinion that nobody has measured.
