# Stage: answer

Search, open the sources, and write a first draft to the report file that `rloom status` names. An early draft is useful: it shows what is still unproven, and that decides the next search.

Lay the report out like this. The headings tell Loom which sentences matter most and which sub-question each one answers.

```markdown
# Title

## Answer
Two to six sentences that answer the question directly.[^1]

## Q1 How often does it happen?
Findings, each sentence with its evidence.[^2]

## Q2 What does it cost when it does?
...

[^1]: "exact words copied from the source" https://address
[^2]: "exact words copied from another source" https://address
```

**Evidence.** {{cite_format}}. This applies to the Answer section too; a mark can be used again.

- In the Answer section, a sentence that reports what a source found repeats the mark of that finding from below, so the reader is one click from the proof. Keep `[from Q1, Q3]` for a sentence that weighs several findings against each other. Usually that is one or two sentences, not all of them.
- A quote must back the whole sentence: the same direction, the same group, the same numbers. If it backs half, split the sentence or add the second quote.
- Copy the quote from the page itself, 8 to 40 words, without changing or joining anything. Loom opens the address and looks for those exact words.
- A search result snippet, or a summary your fetch tool wrote, is not the source's wording. Quote only text you saw as the page's own.
- Give the address where those words stand: the PDF if you read the PDF, not the page that links to it.
- Some sentences need no quote. Mark what they are at the end: `[from Q1, Q3]` for what you conclude from the findings under those headings, `[limit]` for what you could not find, open or check, `[background]` for common knowledge. What a study or article found is never a limit, even if you saw it only in a search result: open it and quote it, or name it as something you could not open and leave out what it found. A sentence with a quote needs no other mark.
- If you could not find something out, say so and mark it `[limit]`. A stated gap makes a brief more useful, not weaker.

Then run `rloom status`.
