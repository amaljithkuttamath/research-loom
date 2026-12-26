# Build order

One sequence across the six components. Each slice ends with something a person can use, a pass bar written before the work, and a condition that stops or redirects the build. Field, state and operation names are those of `records.md`. Part numbers in brackets refer to section 8 of each plan (section 9 in `04-records.md`).

No time estimates are given: none of the plans measured build effort.

Three rules for the whole sequence:
- A slice is not done until its pass bar is met on real runs, not scripted ones, wherever the bar says "real".
- Every real run from slice 2 onward adds its quotes to **set D** (agent-written quotes with hand labels) and its sentences to **proof-200**. Both sets are needed later and cost nothing extra to collect now.
- A number marked as a guess in a plan is replaced by a measured one in the slice named for it, or the feature it gates does not ship.

## Slice 1. The checker stops making false accusations

**Built 2026-12-26.** Results against the bar: `evals/checker/results.md`. Not met: set A located 132 of the 134 asked for, and the PDF pages were hand-marked in part. Brought forward from slice 3: arXiv and Europe PMC copies, because the bar was measured with them. Moved to slice 2: the per-host clock shared between processes, and the pypdf copy inside the plugin.

**Usable result:** `<name> check report.md` on any finished report gives the new states on the existing page. This also repairs the existing prototype: `audit.plain` and `audit.locate` missed 28 of 95 true quotes on HTML pages.

| Component | Needs |
|---|---|
| Sources [1, 2] | `net` (safe fetch), `html` (block-aware text, marker spans), `pdf` with per-page levels, `parts` |
| Proof [1] | `parse`, `match` with the four measured rules, `state`, `LABELS`; no "not found" verdict |
| Records [1] | store core behind the existing `Ledger` wrapper |
| Harnesses [1] | `ops.py`, `check` in Python and CLI |
| Experience [1] | `build_view`, the mark table, the plain `report` block |
| Engine | nothing |

**Pass bar:** on trial sets A and B, at least 134 and 125 true quotes located, at most 1 and 3 `not_located`, **zero** altered twins accepted including [74] against [77]; **zero of at least 40 clipped or changed numbers, signs, units and exponents accepted**, with misses on true quotes measured again under the stricter rule; each repaired fault is put back once and a named test must catch it; a sentence with a link but no quote is `source_only`, not "no evidence"; the 30-PDF fixture matches hand marks; the 30 benchmark and 24 trial reports reproduce hand results; net safety tests pass; the Ledger's 37 tests still pass.

**Stop or rethink:** if any altered quote is still accepted after one repair round, the marker rule is removed entirely and the 6 / 3 extra misses are accepted as `could_not_check`. If the split between Sources text and matcher rules cannot reach the frozen checker's numbers, keep the frozen checker's approach (rules applied to a copy of the text) and give up stable offsets for highlights.

## Slice 2. A real brief in Claude Code, with its page

**Built 2026-12-26.** Results: `evals/runs/results.md`. The first version missed one target (47% of Sonnet's answer sentences carried their own quote, against 60%); after a fix it is 63%. Not tested: claude.ai and Cowork. Brought forward from slice 8, because a real run quoted a passage that says the opposite: a small support check by a separate AI reader (`evals/reviewer/results.md`). Still for slice 8: people labelling 200 sentences, looking for better evidence, conflicts, and reading conclusions.

**Usable result:** three typed lines in Claude Code produce a researched brief and a page where each sentence opens to its passage or names its gap. This is the first slice that does research.

| Component | Needs |
|---|---|
| Engine [1] | `start`, `status` reading plan and draft files, the continuation loop (`flow`, `audit`, `answered`, `stop`), stage files `frame, plan, answer, audit, research, write, check`; quick and standard depth, no splitting |
| Proof [2] | typed-quote route, evidence rows, Report, `loose_ends`, `count_cited`, `cite_format` |
| Sources [3] | `adopt_event` (harness copies), so the end-of-turn offline check has text |
| Records [2] | writers and their rules, aliases, key-value store, consent field |
| Harnesses [2] | plugin with no `bin/`, hook entry, capture, heartbeat, consent asked once, Stop that checks and writes the Report but does not ask again |
| Experience [2] | first minute in Claude Code; page printed at the end; header lines |

**Pass bar:** 10 real questions on two models. Every run ends with a page. On the mid model at least 60% of sentences under `Answer` carry evidence (the citing trial got 44 of 59 with one prompt sentence; a long skill may do worse, which is what this measures). No `not_located` on a quote a person can find in a `full` source. The consent question reaches the user in at least 8 of 10 first runs. The plugin installs in Claude Code, claude.ai and Cowork, and what works on each is written down. Conformance level 0 (a hook's message reaches the model) passes first. **For each run, from records and never from the agent's account:** Loom called, plan present, audit rounds, searches after the first audit, ended partial.

**Stop or rethink:** if fewer than 40% of key sentences carry evidence on the mid model, footnotes inside a long skill do not work: move the alias route and Loom's own reader (slice 4) ahead and make them the default in Claude Code too. If agents do not keep the `Answer` and sub-question headings, drop heading-based mapping and have `status` ask for a one-line map instead. If the plugin cannot reach its own CLI without `bin/`, fall back to `uvx <name>` and say the plugin needs `uv`.

## Slice 3. Fewer "could not check", and asking for fixes

**Built 2026-12-26.** Results: `evals/sources/results.md` (linked PDFs, retractions, numbers) and `evals/runs/results.md` (stopping early). Every bar that was measured is met. Differences from the plan: OpenAlex is on as a last resort because it rescued a paper; Unpaywall and Crossref's version links are not built. Reports written outside a Loom run are not asked about. Conformance levels 1 to 3 are covered by scripted hook tests and real runs in Claude Code, not yet by the reusable `conformance.run`. Not measured from a home network.

**Usable result:** a quote that sits in a PDF linked from a landing page, or in another version of a paper, is located and says where. The agent is asked, at most twice, to fix what it can.

| Component | Needs |
|---|---|
| Sources [3b, 4, 6a] | Crossref retraction and concern lookup; linked PDFs (three tiers), versions through arXiv and Europe PMC, the other three providers behind the rescue count |
| Proof [3] | search order with `where`, number check, no-model closest passage |
| Harnesses [3] | Stop rules with asks; conformance levels 1 to 3 in Claude Code, scripted then real |
| Records, Engine, Experience | nothing new |

**Pass bar:** set L (40 landing pages): at least 80% of true quotes located where the PDF is reachable, zero twins or control quotes located, at most two extra fetches per miss at the median. First read of set D (at least 150 agent-written quotes by now): at most 2% of true quotes `not_located` where every part is `full`; zero twins accepted; `could_not_check` on true quotes at most 15% from a home network. Stop rules on 20 real report tasks: at least 80% of bad reports end fixed or honestly labelled, and no interview question is asked about. Unfinished-run rule over 20 real runs: at least 80% complete an audit round and the rest are marked partial. 20 of 20 known retractions and concerns shown on the page, or "could not check". Number-check false alarms measured on 100 sentences.

**Stop or rethink:** Sources' stop condition: if more than a quarter of true quotes on set D end `not_located` or `could_not_check` from a home network, or any false `located` survives one repair round, Loom stops claiming to re-check sources independently and says "located in what the agent was shown". If the Stop rules fail their bar, they stay in "check and write the Report, never ask" mode. If rule 4b (unfinished run) fails its bar, unfinished runs are marked partial without asking. Tier 3 of the landing rule is removed unless it rescues one in five of the remaining misses with zero control hits.

## Slice 4. No command line: Loom drives a model function, and LangChain

**Usable result:** `research("question", model=fn)` returns a report object that shows the page in a notebook. A LangChain app adds one middleware line and gets capture, a check and a page without the model calling anything. A no-shell MCP host can read a paper and check a report.

| Component | Needs |
|---|---|
| Engine [2] | `loop.py` text-action loop, context compaction, quick and standard depth |
| Sources [5] | scholarly search, `register_search`, the missing-provider path, `read` for agents |
| Proof [4] | alias route (`[P12]`) |
| Harnesses [4] | `LoomMiddleware` (capture, cite sentence, `after_agent`, `last_report`), `LoomCallback`, `check_node`, tools; MCP server with `check`, `fetch`, `read` |
| Experience [3] | notebook display, `save` |
| Records | temporary-folder fallback when no project is given |

**Pass bar:** conformance levels 0 to 3 pass for LangChain with a scripted model, including a fetch made inside a deepagents subagent. A retriever over five private files gives located quotes with no `describe`. A real small model completes a quick brief through `research()` and searches again after an audit in at least 8 of 10 runs. A real model in a LangChain agent with its own search tool and no Loom tools ends, after at most two asks, with evidence on at least half its sourced sentences. Search recall: merged known-item recall in the top ten at least 90% on 40 queries; a provider adding under two points is removed.

**Stop or rethink:** if small models break the text-action form in more than 2 of 10 runs after one retry, `research()` is documented as needing a mid-size model and the form is simplified before anything else is added to it. If the LangChain agent stays under half after two asks, the claim there drops to "records and checks; does not improve citing". If no model calls `<name>_check` unprompted on an MCP-only host, the claim there drops to "available".

## Slice 5. A small app, a demo, and the cost measured

**Usable result:** `<name> ui` opens a small local app: your runs, a run in progress with sources arriving, any report, and a box to check a report you already have. `uvx <name> demo` opens a real recorded report in seconds. Any run exports to one shareable file. We know what a report costs in each arm of the research test.

| Component | Needs |
|---|---|
| Engine [3] | step 0 of the test: 5 tasks, arms 1 (bare agent), 2 (Loom loop), 4 (hyperresearch, run locally, and one more research agent if the cost allows); cost and tool calls per report, per sub-question |
| Experience [4, 6a] | the app's first four screens (runs, run in progress, report, check a report), using the page's own renderer; bundled demo, clip, README top; `export` with the left-out list and the privacy test |
| Records [3, 4] | run listing, `changes`, worktree discovery; verify, prune, delete, scrub, report digest |

**Pass bar:** a run started in Claude Code appears in the app and updates within 3 seconds, with no project setting changed; demo page in under 15 seconds from one command on a clean machine. At least 8 of 10 notes left in the app reach the agent's next round. One public recorded report, with its measured time and cost, is linked above the install line. Export works as HTML, Markdown and BibTeX. Export of a fixture seeded with a secret, a home path and a shell command contains none of them. Step 0 yields budgets for the test and a measured tool-call count per sub-question to replace the 15-call guess. Five first users, unaided: at least three reach a click on a passage within two minutes.

**Stop or rethink:** Experience's test: if fewer than three of five reach a passage, or none sends the page on or asks to keep the tool, the first minute is redone before more is built. Nothing about research quality is concluded from 5 tasks. The one-day demand test, if the owner wants it, runs here.

## Slice 6. Disagreement, challenge and the comparison table

**Usable result:** when two sources disagree the report says so, both passages sit side by side, and the agent can lay the findings out as a comparison table.

| Component | Needs |
|---|---|
| Engine [4] | `challenge.py`, `disagreement` from notes, the `disputed` and `dispute_placement` Checks, the gate on finishing |
| Proof | `disagreement` and `disputed` in `state` and `loose_ends` |
| Experience [5] | Layout record handling, `layout.validate`, `comparison_table` block, fallback |
| Records | `set_layout` |
| Harnesses | `layout` argument on `status` and `report` |

**Pass bar:** a planted false summary is caught in a scripted run and in at least 4 of 6 real runs. Layout trial: three research types (a brief with a disagreement, a comparison of options, a literature review) on two models, five runs each: at least 80% of layouts valid by the second try; two people judge, without knowing the source, that the agent's layout is at least as clear as the plain report in most runs. An invalid layout always renders the fallback.

**Stop or rethink:** if agents' layouts are invalid or no clearer, the agent's choice is removed: code places a comparison table wherever a disagreement exists, and the layout record stays as an internal format. No further blocks are built until this passes. If challenge finds the planted error in fewer than half the real runs, it is kept only as a loose end ("leading answer not challenged") and the claim about catching false summaries is not made.

## Slice 7. Does the loop improve research? (step 1 of the test, arms 1, 2 and 4)

**Usable result:** a published answer, with failures, to whether Loom's loop gives better reports than a bare agent at equal cost.

| Component | Needs |
|---|---|
| Engine [5] | 40 CC BY tasks from DeepResearch Bench II, three arms at equal cost (1× and 2×), fixed scoring model, each task's source article blocked; about 10 own items |
| Sources | per-run block list |
| Others | nothing new |

**Pass bar:** the run completes and every run is published whatever it shows, for all runs and separately for those that followed the loop; the all-runs figure decides. Model calls made inside any tool count towards the budget. The design sees gaps of about 9 to 10 points only.

**Stop or rethink:** the engine's drop rule. If arm 2 is not ahead of arm 1 and the own items show no difference, run all 129 tasks (about 5 points) before deciding; if still not ahead, the engine is not improving research: ship Proof plus a thin prompt, say reports are better proven, not better, and skip slices 9 and 10 except paper-against-code. If arm 2 trails another research agent, copy the difference before adding anything.

## Slice 8. Reviewer opinions

**Usable result:** under each passage, a separate reviewer's opinion on whether it covers the whole sentence, with the reviewer's measured error rates beside it.

| Component | Needs |
|---|---|
| Proof [5, 6, 7] | reviewer prompt and schema, value derived from points, evidence loop, conflict look, conclusions, background, `reviewer_test`, scorecards |
| Harnesses [5] | `reviewer` callable, `--reviewer`, `review_tasks` and `submit_review`, the reviewer subagent |
| Experience | opinion box, scorecard line, "show unmeasured opinions" switch |
| People | two labellers for `proof-200` (owner decision 4) |

**Pass bar:** `proof-200` labelled by two people. Missed weak citations at most 20%, good citations flagged at most 20%, unclear at most 15%, repeat agreement at least 95%. People confirm or reject 50 loop recoveries.

**Stop or rethink:** Proof's test: if the reviewer fails both bars with every model tried, or people confirm fewer than half the recoveries, opinions are opt-in and labelled unmeasured, and the product ships passages, code checks and number checks only.

## Slice 9. Identity, retraction, method fit, review pass

**Usable result:** a retracted or non-existent reference is flagged from registries; each source the answer rests on carries a method-fit opinion.

| Component | Needs |
|---|---|
| Sources [6] | identity bake-off (`identity-120`), existence, match (retraction moved to slice 3) |
| Engine [6] | `fit.py`, review pass, each as an added arm on the slice 7 tasks |
| Experience | fit line |

**Pass bar:** `identity-120`: zero `no_record` under any injected failure; zero `retracted` on the corrections-only set; at least 19 of 20 retractions and 19 of 20 invented identifiers caught. Fit: two people label 40 sources; agreement between them and with the model is reported.

**Stop or rethink:** if the two people do not agree with each other on fit, the labels are cut to a free-text note. If the review pass adds cost and no measurable gain as an arm, it is removed.

## Slice 10. Fresh-context researchers, paper against code, literature review

**Usable result:** deep questions split across up to four researchers; a paper can be compared with its code in both directions; an author or lab can be reviewed.

| Component | Needs |
|---|---|
| Engine [7, 8] | `scale.py` with the measured floor, `branch.py`, `paper_vs_code`, `literature_review`; arm 3 (split) on the slice 7 tasks; step 2 if needed |
| Sources [7] | citation chase, code sources at a pinned commit |
| Harnesses | branch tagging of Events where the host allows it |
| Experience | branch list on the run screen; `paper_vs_code` block only if slice 6 passed |

**Pass bar:** result numbers: 40 from two real result sets, half altered; no altered value passes and at least 90% of true ones match. Screening counts equal the stored decisions. One real example of each kind; the SciCoQA sample, both directions against one. Arm 3 against arm 2 at equal cost.

**Stop or rethink:** if arm 3 does not beat arm 2, splitting is removed from `brief` and kept only for `paper_vs_code`, where the evidence for separation is strongest (64.1 against 80.4 recall).

## Slice 11. The other harnesses, and old projects

**Usable result:** Codex and MCP-only hosts pass the same conformance test; existing projects open in the new store.

| Component | Needs |
|---|---|
| Harnesses [6] | Codex adapter and install, remaining MCP tools, conformance level 4, real-model runs recorded |
| Records [5] | migration, with old "supported" kept as unreviewed legacy |

**Pass bar:** conformance passes in each harness named in the README. Migration fixtures rebuild identically, twice. "Harness agnostic" may be said after this slice and not before.

**Stop or rethink:** a harness that fails a level is listed with the level it reaches; it is not called supported.

## Slice 12. Rest of the app, packaging, launch

**Usable result:** the app's remaining screens (source, share preview, stored data); one version number; a gallery of real reports.

| Component | Needs |
|---|---|
| Experience [6b, 7, 8] | remaining app screens, packaging, Windows check, gallery, `docs/claims.md` |
| Records | 500-run timing test; index only if it demands one |

**Pass bar:** clean-machine installs on macOS, Linux and Windows. Every public sentence has a row in `docs/claims.md`. The page test from `evidence/evidence-papers-people.md` K (24 people, two layouts) if the owner wants a measured claim that the page helps people catch errors.

**Stop or rethink:** if U2 or U3 exceeds 100 ms at normal run size, or a lock loses a record on a cloud file system, the index (or SQLite as the truth) comes forward.

## Slices 13 and 14. Replication and experiments

Defined in `skills-and-features.md`, after launch. 14 is three parts: 14a runs one command and records it and does not need 13; 14b is one replication and needs 13; 14c is the change, measure, keep loop. The same file adds to earlier slices: slice 2 keeps all ten skills, swapping, several goals and resuming working; slice 5 adds a one-source summary; slice 10 adds checked paper drafts, paper critique, responses to reviewers and screening records.

## After launch. An open way to read research

The page and its data grow into an open format any reader can show: `open-reading.md`. Slice 5 prepares it by exporting passages in a standard form.

## What is deliberately late, and why

- Reviewer opinions (slice 8) come after the research test (slice 7) because the code states are what the first users need, and the reviewer cannot be shown by default until `proof-200` exists, which needs real reports to draw from.
- Splitting (slice 10) comes after the loop is tested alone, because the best evidence says one loop matches several researchers on strong models and splitting hurts at small budgets.
- Only the app's secondary screens wait for slice 12. The four main ones are in slice 5: the owner asked for a UI people work in, not just a results page, and Records gains the run listing and `changes` they need in the same slice.
