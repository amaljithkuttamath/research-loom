# Research Loom: the full plan

Status: proposed. Nothing in this plan is built, and nothing will be until it is approved. The capture prototype already in `src/loom_capture/` came first; this plan repairs and replaces parts of it.

## In one page

**What it is.** A research system that runs inside the agent you already use. You ask a question. It researches, looks for what is still weak, searches again, and hands you a report where each sentence opens to the words it came from, or says plainly what is missing.

**Who it is for first.** People who let an agent do research that goes out under their own name: research engineers, graduate students, analysts. Next, developers building research agents.

**What makes it different.** Other tools also research and check citations, some inside the same agents. We did not find these four together in the 16 projects we [compared](comparison.md): the check does not depend on the agent remembering to run it, each sentence is checked against the source it cites, the gaps choose the next search, and the page says why something could not be checked. None of this is built yet.

**What it will not claim.** That a report is true. Code can show that quoted words are in a source. Whether they support the sentence is a judgement, so it is shown as an opinion or left to you.

## What happens when you ask a question

1. **Agree the question.** Quick questions start at once. Standard ones ask only if the scope is unclear. Deep ones confirm with you first.
2. **Draft an answer** from a first round of reading.
3. **List the loose ends:** sentences with no evidence, parts of the question not answered, key claims resting on one source, sources that disagree.
4. **Search for exactly those** and update the draft. Repeat until the list is clear, the budget is spent, or searching stops helping.
5. **Challenge the leading answer** by looking for evidence against it.
6. **Check.** Loom opens the cited sources itself and looks for the words.
7. **Show it.** The agent picks a layout. Code fills in the evidence and the loose ends.

## How the six parts connect

```mermaid
flowchart TD
  H["5. Harnesses<br/>Claude Code, Codex, LangChain, MCP, Python"] --> E["1. Research engine<br/>decides what to do next"]
  E --> S["2. Sources<br/>find, open and read pages and PDFs"]
  S --> P["3. Proof<br/>ties sentences to passages"]
  P -- "loose ends to work on" --> E
  P --> X["6. Experience<br/>report page, app, sharing"]
  R[("4. Records<br/>one store for every part")]
  E --- R
  S --- R
  P --- R
  R --- X
```

| Part | Its job | How it works | What could go wrong |
|---|---|---|---|
| [1. Research engine](01-research.md) | Run the research | One loop by default. Up to four separate researchers when a question truly splits and the budget allows. Also literature reviews, and paper against code | The loop may be no better than a good agent left alone. Step 7 tests that |
| [2. Sources](02-sources.md) | Get the real text | Reads web pages and PDFs, follows a paper's PDF link once, tries other versions, checks for retractions, and records which pages it could not read | Sites refuse automated readers. In our cloud benchmark 100 of 344 fetches failed |
| [3. Proof](03-proof.md) | Tie sentences to passages | Code decides whether quoted words are there. A separate reviewer model may say whether they cover the sentence, marked as its opinion | Agents may not cite well enough to check |
| [4. Records](04-records.md) | Keep everything | Plain files, tested with 8 programs writing at once and none of 2,000 records lost. An index is added only if big projects get slow | Cloud-synced folders and Windows are untested |
| [5. Harnesses](05-harnesses.md) | Work anywhere | Every operation is defined once in Python. The command line, MCP, plugin and LangChain versions are generated from it | Most of this has run only once, or with scripted models |
| [6. Experience](06-experience.md) | Make it easy to use and pass on | The report page, a small local app, one shareable file, a one-command demo | Nobody outside this project has tried it |

## Where there is no command line

- **LangChain with your own agent:** one line of middleware records what the tools returned, asks for citations, checks the answer and gives you the page. The model never has to call Loom. This gives you proof, not better research.
- **Any Python program:** `research("question", model=...)` runs the whole loop.
- **MCP apps:** the agent gets search, read and check tools. Loom cannot force it to use them.

## Fixed backend, flexible view

The backend is the same for every kind of research, and code alone decides what is backed up. The agent chooses how to lay it out. It starts with two layouts, a written report and a comparison table, and others wait until agents prove they choose well.

The agent cannot hide a problem: every claim must appear somewhere, and the loose-ends list is always added. A broken layout falls back to the plain report.

One limit: code cannot tell that two sources disagree. A model or a person raises that. Code then makes sure both sides are shown together.

![Mockup of the report page, with threads from each sentence to its source](mockup.png)

*Mockup, not a working app. The sources and passages are from a real test report, shortened. The loose ends are examples.*

## Your ten skills

They all stay, under the same names, and you can still swap any of them for your own. A skill says how to do a stage; code decides what counts as evidence. [Where each skill and feature goes](skills-and-features.md).

## What a reader can see beside a sentence

| Label | Meaning |
|---|---|
| Quote located | The words are in the source, or in a named copy of it |
| Wording differs | Close, but not the same. The nearest passage is shown |
| Not located in the text retrieved | Loom read all the text it had and did not see the words. Not an accusation |
| Could not check | Blocked, unreadable or offline, with the reason |
| No evidence given | The writer cited nothing |
| Cites a source, but not which words | There is a link and no quote. The closest passage is shown |
| Sources disagree | Both passages, side by side |

Nothing is called "verified" and there is no overall score.

## Build order

Every step ends with something usable, a test it must pass, and a reason to stop or change course. Details are in [build-order.md](build-order.md).

| Step | What you can use | What would change the plan |
|---|---|---|
| 1 | A checker that stops wrongly accusing real quotes | An altered quote still gets through |
| 2 | **Real research in Claude Code, with its page.** All ten skills still work and can be swapped | Fewer than 40% of key sentences carry evidence |
| 3 | Quotes found inside linked PDFs; retraction warnings; the agent is asked to fix gaps, and asked once if it stops before the research is done | More than a quarter of real quotes cannot be located or checked |
| 4 | **LangChain, plain Python and MCP** | Small models cannot follow the loop |
| 5 | **A small app where you can steer a run, a demo and a shareable file**; a summary of one paper | Fewer than 3 of 5 new users reach a source in two minutes |
| 6 | Disagreements side by side; comparison table | Agents choose poor layouts |
| 7 | **A published test: Loom against a plain agent and another research agent, at equal cost** | Loom is not ahead of the plain agent |
| 8 | A reviewer's opinion on whether the source covers the sentence | It is wrong too often |
| 9 | Invented references caught; does the study's method fit your question | People cannot agree on fit |
| 10 | Parallel researchers, literature review, paper against code, checked paper drafts with result numbers recomputed, critique of a paper | Splitting does not beat one loop |
| 11 | Codex, and old Loom projects | A harness fails the shared test |
| 12 | The rest of the app, packaging, launch | |
| 13 | Replication plans and training recipes, nothing run | No better than a plain agent's plan |
| 14 | Running experiments in isolation, with your approval | Runs cannot be isolated, or numbers do not trace to outputs |

A small public trial could follow step 5. A claim about better research has to wait for step 7, and "works with any harness" for step 11.

**The biggest question is step 7.** If the loop does not beat a plain agent at the same cost, Loom ships as proof plus a simple prompt, and says its reports are better proven, not better researched.

## What is known, and what is a guess

**Measured by us, on small tests:**
- With the repaired rules, 125 of 130 real quotes on fresh pages were located and 3 were missed. 1 of 342 altered or invented quotes was accepted, but that set held no clipped numbers, signs or units. On 7 of those the checker accepted all 7. Step 1 has to fix that.
- One added sentence in the prompt got agents to write footnotes in 6 of 6 runs.
- Asking the agent to fix a bad report worked once in Claude Code.

**From papers, not repeated by us:** one looping agent does about as well as a team on strong models, and showing passages beside the text helps people catch errors.

**Still a guess:** whether the loop improves research, whether agents choose good layouts, whether the rules for asking the agent to fix things hold up, whether method-fit labels are useful, and whether readers understand the labels. Almost everything was tested on English text only.

The full list, with the step that tests each guess, is in [decisions.md](decisions.md).

## Decisions for the owner

| Decision | Recommendation |
|---|---|
| 1. Name | Keep "Research Loom" for now, with `research-loom` as the package and `rloom` as the command. Trademarks were not checked |
| 2. Recording what the agent's tools return | Ask once per project |
| 3. A one-day public demand test | After step 5. The owner posts it, or it does not happen |
| 4. Who labels about 200 sentences for the reviewer test | The owner and one early user, roughly a day each |
| 5. Sending a contact email to paper services | Off unless someone turns it on |
| 6. Running claimcite, an outside tool, in a sandbox to compare it | Yes |
| 7. Spending limit for the step 7 test | Decide after step 5 measures the cost |
| 8. Replication and experiments | In scope, after launch |
| 9. Confirming the question before searching | Only for deep runs, with a setting to always confirm |

Only 1, 2 and 9 matter before step 2. Defaults taken without asking are listed at the end of section 4 in [decisions.md](decisions.md).

## The detail

[Skills and features](skills-and-features.md) · [Comparison with 16 projects](comparison.md) · [Shared records and states](records.md) · [Decisions and conflicts settled](decisions.md) · [Build order](build-order.md) · [Evidence](evidence/)
