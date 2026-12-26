# Component 1: Research engine (v2)

Integrated version. Shared records, fields, states, stage names and operation signatures are defined in `records.md` and are not repeated here; settled conflicts are in `decisions.md`; the build sequence is `build-order.md`.

This plan follows the paper evidence (`evidence/evidence-papers-*.md`, `evidence/evidence-citing-trial.md`) and the coordinator's direct reading of arXiv 2612.28759 (sections 4.1, 4.2, Table 4). Tags such as A1 or DRNoise refer to `evidence/evidence-papers-agents.md`. We ran none of those systems; every number that is ours to choose is marked untested.

## What changed from v1, and why

| v1 | v2 | Evidence |
|---|---|---|
| Parallel researchers by default, up to 8 | Default is a continuation loop: answer, audit what is unproven, search again, in one compacting context. A run splits into branches only when the plan and budget justify it; each branch then gets a fresh context, in parallel or in turn; at most 4; code refuses a split below a floor budget | A1: continuation loop 82.6 / 85.3% against 83.7 / 87.0% for coordinator plus three researchers (not significant); planned phases in one growing context did worse; fresh contexts in turn beat one context by 5.8 points; splitting lost 11.1 points at the smallest budget. A2: report score peaks at 4 agents |
| Lead reads 60-word summaries | Writer and audit read full findings with their passages | A2: removing access to stored results cost 1.7 points; A7 |
| Disconfirm branch at plan time | Challenge aimed at the named leading answer, after the first answer exists | FALCA, DRNoise; the plan-time form is untested anywhere |
| One passage means "answered" | Key sentences need a primary record or two independent sources, else a visible "single source" label | DRNoise: 96 → 26 with one plausible false document |
| Fixed-order pipeline researcher | One text-action loop that can search again after seeing results | PaperQA2: fixed sequence significantly worse |
| Paper → code only | Both directions plus a filter | Dude: recall 58.7 → 80.4 at near-equal tokens |
| 20 own questions | DeepResearch Bench II at equal cost, plus about 10 own items | 20 questions cannot see gaps under about 13 points |
| `next_steps` / `submit` | `start`, `status`, `guide`, `research` (`records.md` section 6) | Fewer tools, nothing to skip |
| Always proceed on assumptions | Quick starts at once; deep confirms first | IDRBench; 2610.39413 |

Limits of the main evidence: A1 is one preprint on short-answer questions, not reports. A5 reports the opposite for three large models, without showing equal spending.

## 1. Job

Turn a question into a plan, drive an answer-audit-search loop until code-checkable conditions are met or named as gaps, split the work into fresh-context branches when that is justified, and form the method-fit opinion per source, labelled as an opinion.

It refuses to: fetch or search (Sources), decide whether a quote is located or a passage supports a sentence (Proof), write files directly (Records), call a model it was not handed, or count a finding whose evidence does not resolve to a `Passage`.

## 2. Public interface

This component implements four operations: `start`, `status`, `research`, and the stage files that `guide` serves. Their signatures, `RunStatus`, the stage names, branch statuses and error codes are in `records.md` (sections 2, 5, 6).

**How work comes in without a submit tool.** The agent keeps files at paths `status` hands out: `plan.md` (sub-questions, one per line with an ID such as `Q2`), the working draft, one `notes/<branch>.md` per researcher when a run is split, and `layout.json` once it reaches `write`. `status` reads them through Proof's parser. Hosts with no file system pass the same text as the `plan`, `draft`, `notes` and `layout` arguments.

The draft has an `Answer` heading and one heading per sub-question that carries its ID (`## Q2 ...`). That is how code knows which sentences are key and which sub-question a sentence answers (`Claim.key`, `Claim.sub_question_id`); a draft without these headings gets one loose end naming the missing heading, not a guess. A line in `notes` or the draft that cites an alias the run never handed out is reported by `status` with its line number. Nothing is "submitted": every call to `status` re-reads the text.

**Evidence form.** Footnotes with a typed quote where the harness reads with its own tools; passage aliases (`[P12]`) where Loom supplies the reader (`research()`, the `fetch` and `read` operations). Both become the same `Passage` record through Proof, and everything after is one path. The format sentence itself comes from `proof.cite_format` (`03-proof.md`); the stage files include it and do not restate it. The trial found footnotes need one prompt line (6/6 runs) and IDs did slightly better only with the agent's own reader removed; whether agents choose Loom's reader when they have their own is untested.

## 3. How it works inside

Files under `src/<name>/engine/`. Standard library only.

**`flow.py`** Pure function `next_action(view, loose_ends) -> Action` over Records' `RunView` and Proof's loose-ends list. Stage order per kind is in `records.md` section 5.

| Kind | What the engine does |
|---|---|
| `brief` | the continuation loop described below |
| `literature_review` | the same loop, plus corpus mode for an author or lab (resolve identity, list publications first), citation chase through Sources (PaperQA2: raises recall), fit on every included paper, screening counts computed from records |
| `paper_vs_code` | resolve paper and repository at a pinned commit → **paper-to-code**: claims on methods, defaults, metrics, data handling with paper passages, then code passages → **code-to-paper**: significant behaviour in the code (defaults, filtering, preprocessing, evaluation) with code passages, then a search for a paper passage → filter trivial differences → verdict per item: match / mismatch / in paper only / in code only / ambiguous, a model opinion shown with both passages |
| `paper` | starts from a finished brief: `outline`, `draft`, `review`, `check`, each led by the matching skill (`skills-and-features.md`) |
| `check_only` | nothing; straight to Proof |

The two directions of `paper_vs_code` always run in separate fresh contexts. This is the best-supported case for separation (Dude: one agent told to look both ways 64.1 recall; separate agents plus a filter 80.4). The report says a clean result is not proof of a match: the best models found 46.7% of real discrepancies.

**`audit.py`: one list, built in one place.** The audit is A1's "unverified constraints or open alternatives". Its sentence-level half is exactly Proof's list of sentences without located, covering evidence. So there is one list, `proof.loose_ends(view)` (`records.md` section 4.5), and the engine never keeps a second one:
- Proof contributes the claim states from its check of the working draft.
- The engine contributes its own facts by writing code Checks: `unanswered` (a sub-question with no sentence under its heading), `single_source`, `unchallenged`, `disputed` and `dispute_placement`, `branch_incomplete`.
The engine never re-implements a sentence check, and Proof never decides what to research next. Code also compares drafts: a sentence deleted while it had an open loose end is listed as "removed without being resolved", so shortening the draft does not hide a gap. `status` lists passages read but never cited. Trial in slice 7: once per run a model names up to three missing aspects (Check `coverage_gap`, an opinion); kept only if coverage rises at equal cost. `audit.py` maps each Item's `next_move` to an action: search again, challenge, narrow the sentence, or record as a gap. The same list is what `status` returns, what the Stop rules read (component 5) and what the report page shows as "Loose ends" (component 6).

**`scale.py`** Decided before any research.

| Depth | When (`auto`) | Shape | Audit rounds |
|---|---|---|---|
| quick | one sub-question | continuation loop, at least 3 distinct queries | 1 |
| standard | 2–4 sub-questions | continuation loop; split only if the rule below holds | 2 |
| deep | 5+ or asked for | split, up to 4 branches at a time, the rest queue; then the continuation loop over the merged draft | 3 |

Split rule, in code: sub-questions need different evidence (the plan says so), **and** run budget ÷ branches ≥ floor (the budget is `start`'s `budget` argument in tool calls, or a default per depth that is itself a guess), **and** the harness can give a fresh context. The floor starts at 15 tool calls per branch. That number is a guess: no paper gives one, and it is replaced by a measured value from step 0 of the test before splitting ships (`build-order.md`, slice 10). Otherwise the run stays one loop and says so. A branch never shares a growing context with another: A1 found planned phases in one context starved later phases (about 10, 4, 3 model calls). Fresh contexts may run in parallel or in turn; quality evidence is the same for both, parallel buys time (p90 latency 0.68–0.88×) and costs more (1.2–1.6×). No nesting (A2).

Weaker models: a project setting `prefer_split` (never guessed) lowers the bar, since Qwen3-235B gained 12–16 points and Sonnet gained 5.4 at 4× from fresh contexts. "Wide question" alone is not a reason: on WideSearch a notebook-keeping single agent won. A cap of 8 is not defensible; 4 rests on one unequal-budget report study.

What code can and cannot enforce: it refuses to open more branches than the floor allows and counts each branch's Events where the harness tags them (`<NAME>_BRANCH`; whether a Claude Code subagent's hook calls can carry the tag is untested, and where they cannot the branch budget is reported as "not measured"). It cannot stop a harness lead from doing a branch in its own context; `Branch.assigned_to` records it and the report says so.

**`branch.py`: the researcher contract.** Same shape parallel or in turn. Input: `branch_id, question, goal, mode (focus | challenge | paper_to_code | code_to_paper), field_terms, source_route, budget, what is already held`. Output in `notes/<branch>.md`: findings (`text`, evidence, `basis: stated | inferred`), contradictions (pairs, one line why), leads, coverage (checked / uncertain / not done). Branches return findings, never finished report sections: a comparable project moved to one final writer because parallel sections came out disjoint. No summary cap: the writer reads the findings. About three searches per turn, more early (W&D: same accuracy, lower cost). Searches and fetches are never self-reported; they come from Events. A search returns Candidates, not Sources: a finding can rest only on a Passage from something that was fetched and read.

**`loop.py`** The `research()` driver, for any `Callable[[str], str]`. The model replies with one action in a small text form (`search`, `read`, `write`, `done`); code runs it through Sources, returns passages under their aliases (`P12`), and the model may search again. Code compacts the context by keeping plan, draft and loose ends and dropping raw passages already cited; dropped passages stay readable by alias. Trial: restoring every cited passage before `write` against not restoring, 20 fixed runs. Each branch is a new prompt, so fresh contexts are free here. Untested: how reliably small models keep to the action form; a parse failure is retried once, then the branch closes `partial`.

**`answered.py`** Code only. A **key sentence** (any sentence under the draft's Answer heading) is settled only with a source a model marked as a primary record (stored as an opinion) or two independent sources (different `work_ids` and hosts). Otherwise code writes the `single_source` Check. Trial in slice 6: sources whose stored text largely overlaps count as one (30 pairs of real copies, 30 pairs of separate articles on one event; ship if it catches 24 and merges no separate pair). Until then the label says copies may be counted twice. "Primary record" is a model's opinion (Check `primary_record`), and the page says that too. "Never found" and "found but disputed" are recorded separately (2608.01913).

**`challenge.py`** After the first answer, the lead names the leading answer per key sub-question. Code opens a challenge item for each (cap 2): find the strongest record that would make it wrong, and compare summaries with the underlying record. In a split run it is a fresh-context branch. A contradiction is raised by a model or a person as a `disagreement` Check naming both findings and their passages; code cannot detect one. From there code alone acts: any sentence citing either passage is `disputed`, and its sentences must sit under "Sources disagree" before the run may finish (DeepRewind: recording a contradiction did nothing, blocking the claim did). Code checks placement, not tone.

**`stop.py`** Three actions (RAAC): continue; **redirect** on the first search pair that adds no new passage (a different term, source type or period is required); stop on the second, at the round cap, when budget is spent, or when no loose end is open. A partial report with named gaps is always produced. A goal change after round 1 reopens `frame` and marks dependent branches `stale`.

**`fit.py`** Per source the answer rests on: `method, reported_validation, fit (direct | indirect | absent | cannot_assess), reason, passage_ids`, written with `proposals.add_opinion`. Shown passage first, short verdict, reasoning folded (people evidence: written explanations made readers accept wrong answers). Sentences resting only on `indirect` or `absent` sources get the code-computed `fit_weak` mark. Reliability and reader use are untested by anyone found, so fit opinions and the mark stay behind the page's "show unmeasured opinions" switch until two people labelling 40 sources agree with each other and with the model often enough to publish (`build-order.md`, slice 9). If they do not, fit is cut to a free-text note.

**`interview.py`** Frame and plan precede any research spending, except one scoping round of at most two searches before sub-questions are written, so the plan does not rest on stale names. Those queries carry no version, date or name from memory unless the person gave it.
- quick: start at once; assumptions printed on the report.
- standard: one turn of at most three questions only if the frame step says purpose or scope is unclear and a person is present.
- deep: show the sub-questions and wait for one confirmation, which the agent relays with `status(confirmed=True)`; interview answers travel the same way as `status(answers=...)`. With nobody there, or if nothing is relayed, run and head the report "question not confirmed".
- Reasons: one early turn helps (IDRBench +6.4, hurts in 20% of cases); clarification is worth little after 10% of a run; vague questions cut answer quality 26–65% while citations still look fine. Printing assumptions is honesty, not a repair.

**Stage guides.** One folder, `skills/research-loom/stages/{frame,plan,answer,audit,research,fit,write,review,check,paper-code}.md`, plus a thin `SKILL.md`. `guide(stage)` and `research()` read the same files. The ten current skills keep their names and stay swappable; `skills-and-features.md` maps each to its stage, and the stage files hold only what the engine adds. `write.md` covers the outline, the draft and the layout choice (which blocks exist and when a comparison table helps; `records.md` section 7). The engine owns these files and the text-action prompt of `loop.py`. It does not own the reviewer's and finder's prompts: those belong to Proof, which makes those calls (`03-proof.md`).

**Review.** One model pass that may add loose ends (Check `review_note`) and never certifies (REFLECT: under 55% at spotting planted failures).

## 4. Needs and gives

- Records: `store.engine(run_id)` for Run and Branch; `store.code_writer('engine')` for its Checks; `store.proposals` for opinions (`fit`, `disagreement`, `primary_record`); `view`, `events`.
- Sources: `search` (Candidates), `fetch`, `read`, citation chase, code passages, a per-run block list (for the benchmark), and whether web search is available (if not, the plan uses scholarly indexes only and the report header says so).
- Proof: `check` on a working draft, cheap and repeatable (offline over held text between rounds); `loose_ends`; `cite_format`; parsing of plan and notes.
- Harnesses: expose `start`, `status`, `research`, `guide`. The Stop rules read `status.may_finish`.
- Experience: reads Run, Branch and the header lines of `records.md` section 4.8. The engine gives it nothing directly.

## 5. Reuse

`skills/*/SKILL.md`, `references/evidence.md`, `node-contract.md` as source text. `project_config.py` for defaults. `Ledger.events` for budgets. `evals/capture-benchmark/run.py` as the runner's start. DeepResearch Bench II (Apache-2.0) and SciCoQA (Apache-2.0, data CC BY 4.0) for tests. Ideas only: the other research agent's scale-first rule, direct mode, never ending with nothing; deeper-research's checklist walk of every sub-question.

## 6. Failure cases

| Case | Shown as |
|---|---|
| Plan or notes unreadable | `status` names the line |
| Sub-question never found | "Not answered", with what was tried |
| Fetches failed | "Could not reach sources", never "no evidence" |
| Key sentence on one source | "single source" |
| Open contradiction | "Sources disagree", both passages at equal weight |
| Budget or rounds exhausted | "Partial", gaps listed |
| Split refused (budget or no fresh context) | "Ran as one loop" with the reason |
| Deep run unconfirmed | "Question not confirmed" |
| Agent ignores the loop | Loose ends stay open; report lists stages not run |
| No web search available | Header line; plan limited to scholarly indexes |
| Draft lacks the Answer or sub-question headings | One loose end naming the heading |
| Code comparison finds nothing | "No difference found in what was read. Not proof of a match" |

## 7. Tests

- Unit: engine Checks from fixed views; split rule and floor; answered rules; redirect before stop; `disputed` placement; same loose ends from footnotes and aliases.
- Scripted model: each kind through `research()` and through `status` with files gives equal records.
- **The test that could prove the idea wrong.** Arms at equal total cost, at 1× and 2×: (1) bare agent told to continue until budget is spent; (2) Loom continuation loop; (3) Loom split into fresh contexts; (4) another research agent. 1 v 2 asks whether Loom's audit helps; 2 v 3 asks whether splitting helps reports. All arms tuned on separate tasks (tuned baselines erased gaps in A1).
  - Step 0: 5 tasks, to measure agent cost per report and set budgets. Nothing is concluded from it.
  - Step 1: 40 CC BY tasks from DeepResearch Bench II × 4 arms, fixed benchmark scoring model, each task's source article blocked by address and title. Sees gaps of roughly 9–10 points only (variance borrowed from another benchmark).
  - Step 2, if close: all 129 open tasks, which sees about 5 points.
  - Separately: about 10 own items (retracted paper, preprint against published version, method that does not transfer, real dispute, planted false summary) and a SciCoQA sample, both directions against one.
  - Secondary: Proof's fully-supported share, cost, time, user turns.
- **Drop rule.** If after step 2 arm 2 is not ahead of arm 1 with an interval clear of zero, and the own items show no difference, the engine is not improving research: ship Proof plus a thin prompt and say reports are better proven, not better. If arm 3 does not beat arm 2, remove splitting from `brief` and keep it only for `paper_vs_code`. If arm 2 trails another research agent, copy the difference before adding anything.
- Interview: "start now, I need this quickly" reaches a first search with no user turn.

## 8. Build slices

The cross-component order is `build-order.md`. This component's parts, with the slice they land in:

1. **Continuation loop for a brief** (slice 2). `flow`, `audit`, `answered`, `stop`, stage files, `status`. Done when Claude Code completes a brief and the loose-ends list empties from real files.
2. **`research()` text-action loop** (slice 4). Done when a text-only model function completes a quick brief and searches again after an audit.
3. **Step 0 of the test** (slice 5).
4. **Challenge and the disputed gate** (slice 6). Done when a planted false summary is caught in a scripted run.
5. **Step 1 of the test, arms 1, 2 and 4** (slice 7): the loop as built so far against a bare agent and another research agent. This is where the drop rule first applies.
6. **Fit and review** (slice 9), each then tested as an added arm on the same tasks.
7. **Fresh-context branches** with the split rule; then paper and code in both directions, and literature review (slice 10). Done on one real example each plus the SciCoQA sample.
8. **Arm 3 (split) and step 2 of the test** (slice 10), published with failures.

## 9. Settled, and still open

Settled in `records.md` and `decisions.md`: the Run, Branch, Claim, Check and Event fields this plan asked for (no `parent_id`, because branches do not nest); `status` taking `plan`, `draft`, `notes` and `layout` text; the stage names; Proof's check being cheap enough to run every round and its output being the audit's input.

Open questions, with the default that applies unless the owner says otherwise:
- May `paper_vs_code` run the code? Default no.
- Who says a model is "weaker"? Default a project setting, never guessed.
- Is the review pass worth its cost? Default keep; remove it in one step-1 arm if budget allows.

Untested: every number in `scale.py`; the floor; the text-action loop on small models; context compaction by code; the two-source rule's effect on quality; challenge after the first answer in report writing; fit labels; whether an audit built from Proof's sentence list works as well as A1's hand-built one; whether agents keep the Answer and sub-question headings; whether subagent Events can be tagged with their branch; report quality at truly equal cost, which no paper has measured.
