# Step 2 results: real research runs

Run 2026-12-26 with Claude Code 2.1.358 on one cloud machine. Ten questions (`questions.txt`), each on Claude Haiku and Claude Sonnet, one run each: 20 runs. `run.py` starts them, `score.py` counts from Loom's records and Claude Code's log, never from what the agent says it did.

| Measure | Target | Haiku | Sonnet |
|---|---|---|---|
| Runs that end with a page | all | 10 of 10 | 10 of 10 |
| Loom used before the first answer | - | 10 of 10 | 10 of 10 |
| First message puts the recording question to the user | 8 of 10 | 10 of 10 | 10 of 10 |
| Quotes located in the cited source | - | 159 of 166 | 254 of 254 |
| Quotes called "not located" | 0 that a person can find | 0 | 0 |
| **Answer sentences with a quote of their own** | **60% on Sonnet** | 30 of 44 (68%) | **20 of 43 (47%), missed** |
| Runs that ended early | - | 0 | 0 |

The 7 quotes not located could not be checked: 6 on a site whose robots.txt asks automated readers to stay away, 1 on a page that links to a document Loom did not read.

**The missed target.** Most other Sonnet answer sentences are conclusions that point to sections with quotes (`[from Q1]`). They can be followed, but in two clicks. In three Sonnet runs no answer sentence has its own quote. 47% is above the 40% at which the plan says to rethink the method.

## A located quote can still be the wrong quote

We read 40 located sentences, 20 per model, drawn at random, against their quotes. This is one reading by the assistant that built Loom, not an independent one.

- **Haiku:** 1 of 20 quotes had nothing to do with its sentence, and about 3 more backed only part of it.
- **Sonnet:** none was wrong, and about 1 backed only part.

Outside that sample, one Haiku brief says a study "reports no first-year gain" and quotes: "Student achievement improved modestly in the first year". Loom marked it "Quote located", which is true and not enough. This is the largest known weakness.

## What earlier rounds found

Three rounds were run, and the version changed between them, so only the last is reported above.

1. **Two pilot runs.** Honest caveats were listed as "no evidence", and agents deleted them. The `[limit]` tag was added.
2. **Twenty runs.** In 4 of 10 Haiku runs the agent answered from search results without starting Loom; the command now says to start the run first. Haiku also put `[limit]` on findings it had not opened; code now refuses the clear cases. Answer sentences with a quote: Haiku 30 of 49, Sonnet 21 of 43.
3. **Six retests, then the final twenty.**

## What this does not show

- One run per question and model. Another day would give other numbers.
- The questions were chosen by us, and are in English.
- Whether the briefs are correct or complete. Nobody checked them against an expert answer or against an agent without Loom.
- Other vendors' models, Codex, and installing on claude.ai or in Cowork: not tested.
- The refusal of `[limit]` works on wording, only in English, and can be got around.
- What happens with recording switched on from the start: these runs answered the recording question last, or not at all.
