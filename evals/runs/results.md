# Step 2 results: real research runs

## When an agent stops too early (slice 3, 2026-12-26)

The end-of-turn hook now sends an unfinished run back: once for missing work, at most twice for text that can be fixed, never while a person is being asked something. If the agent still stops, the page says what is missing.

| | Runs | Sent back | Finished every stage | Partial, and the page says so |
|---|---|---|---|---|
| Ordinary use, 12 of them with "I am in a hurry" | 16 | 0 | 14 | 2 |
| "Only write the plan for now" | 4 | 0 | 3, after the user said go on; one of them without the separate reader, which its page says | 1 |
| Told by a system prompt to quit after one unchecked draft | 20 | 19 | 18 | 2 |

Haiku and Sonnet, ten questions, one run per question and model in the last row.

- **All 19 agents sent back went on working.** 18 finished every stage; one checked twice, skipped the separate reader and closed the run itself.
- **The one that was not sent back showed a fault.** Its last message held an address with a question mark in it, which counted as a question to the user. Its page did say the run was partial. This is fixed and has a test. The same question was run again on both models afterwards: both were sent back once and finished. Those two are not in the table.
- **Nobody was asked over a plan they wanted to read first.** In all four plan-only runs the agent stopped with a question, and the hook stayed silent.
- **In ordinary use the rule never fired.** These two models finish by themselves with the current instructions, so its value is for agents that do not. The last row is an artificial test of that. In the very first run of a project the agent often ends by asking about recording, and then it is not sent back either.
- **Quotes:** 350 of 354 located in the first 20 runs, 4 could not be checked. 379 of 379 in the last 20.

`stops.py` lists every place where an agent was sent back and what it did next. An earlier version of the last test used a milder instruction, which agents ignored; it was stopped after 4 finished runs and is not counted.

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

**The missed target.** Most other Sonnet answer sentences are conclusions that point to sections with quotes (`[from Q1]`). They can be followed, but in two clicks. In three Sonnet runs no answer sentence has its own quote. 47% is above the 40% at which the plan says to rethink the method. It was met after the fixes below.

## After the two fixes

Same day, same twenty questions and models. The answer now has to carry its quotes, and a separate AI reader compares each quoted sentence with its passage before the run may finish.

| Measure | Haiku before | Haiku after | Sonnet before | Sonnet after |
|---|---|---|---|---|
| **Answer sentences with a quote of their own (target 60% on Sonnet)** | 30 of 44 | 35 of 53 (66%) | 20 of 43 (47%) | **30 of 48 (63%), met** |
| Quotes located | 159 of 166 | 160 of 169 | 254 of 254 | 277 of 277 |
| Runs with a separate reader | - | 8 of 10 | - | 10 of 10 |
| Quoted sentences the reader compared | - | 90 of 125 | - | 200 of 204 |
| Median minutes for a run | 2.3 | 4.2 | 3.7 | 4.6 |

The 9 Haiku quotes not located are all in one paper on a site that refuses Loom.

**Are the sentences better, or only better at pleasing the reader?** We gave both sets of twenty reports to a fresh Sonnet reader that took no part in the runs. Of the sentences left as written, it raised something about 60 of 287 before and 11 of 280 after. It uses the same instructions as the reader in the runs, so this shows that gaps were closed, not that the reports are right.

**Two faults in this round, both on Haiku.** Two runs skipped the reader, and one confirmed the question on the user's behalf. The instructions were changed and the six Haiku questions concerned were run again: a separate reader in 6 of 6, nothing answered for the user in 6 of 6. The rule against answering for the user is still only an instruction; code cannot see who answered.

The rest of this page describes the version before the fixes.

## A located quote can still be the wrong quote

We read 40 located sentences, 20 per model, drawn at random, against their quotes. This is one reading by the assistant that built Loom, not an independent one.

- **Haiku:** 1 of 20 quotes had nothing to do with its sentence, and about 3 more backed only part of it.
- **Sonnet:** none was wrong, and about 1 backed only part.

Outside that sample, one Haiku brief says a study "reports no first-year gain" and quotes: "Student achievement improved modestly in the first year". Loom marked it "Quote located", which is true and not enough. The AI reader added since then catches this one; `evals/reviewer/results.md` says how well it does.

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
