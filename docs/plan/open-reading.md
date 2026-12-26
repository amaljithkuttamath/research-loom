# Later: an open way to read research

The owner's goal, noted 2026-12-26: the page should grow into an open standard for how research is read, easy for anyone to use. **Not part of the first version.** Nothing here is designed or tested yet.

## The idea

A paper or brief travels with a small data file. The file says, for each sentence, which passage it rests on, where that passage stands, and what could not be checked. Any reader can show it: our page, a journal site, a browser extension, a note app. The look is free; the data is not.

## What we already have

- One plain record per report, `View` (`view_schema: 1`), from which the page is drawn. The page decides nothing.
- Each passage is stored as its exact words with the text before and after it.

## What exists already, so we do not invent it again

| Existing work | What it gives | What it leaves open |
|---|---|---|
| [arXiv HTML papers](https://info.arxiv.org/about/accessible_HTML.html), still called experimental | Papers as web pages, so a sentence can be pointed at | Aimed at access; carries no evidence links |
| [W3C Web Annotation selectors](https://www.w3.org/TR/selectors-states/) | A standard way to point at a passage: exact words, prefix, suffix. Nearly what our passages hold | Says where, not whether it was checked |
| [Micropublications](https://arxiv.org/abs/1305.3506) and [nanopublications](https://link.springer.com/article/10.1186/1753-6561-9-S5-A2) | Models for claims and their evidence | We have not found how widely they are used |

Read from search results and summaries, not in full. Read them properly before designing.

## Steps, each useful alone

1. **Now:** keep `View` free of anything only our page needs, and keep its version number honest.
2. **With export (slice 5):** write passages in the W3C selector form, if one afternoon's trial shows nothing is lost.
3. **After launch:** publish the format as a short document with examples and a checker, and open an arXiv HTML paper in the same page, with its own citations as the evidence rows.
4. **A standard only when a second, independent reader uses it.** Until then it is our file format, and we call it that.

**Stop or rethink:** if nobody outside this project reads or writes the file within a few months of publishing it, keep it as an export and stop calling it a standard.
