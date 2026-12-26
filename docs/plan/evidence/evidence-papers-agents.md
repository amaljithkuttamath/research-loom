# Evidence: what makes a research agent better

Tested against 01-research.md. Papers were opened as full PDFs from arXiv and the relevant sections and tables read; none was read cover to cover. Every quotation marked "Q" was string-matched against the PDF text. Peer review is stated only where the PDF or arXiv comment says so; otherwise "preprint, review status not found". Most 2026 work is preprints whose authors also built the winning system.

## Short answer

1. On current strong models, extra agents do not reliably improve accuracy at equal compute. They cut slow-tail latency and cost more. The most direct test (2612.28759, Dec 2026) says one well-built agent with an audit-and-continue loop matches a coordinator with three parallel researchers.
2. Weak or older models do gain from fresh contexts. At a SMALL budget, splitting hurts strong models badly.
3. The one report-writing comparison found (2609.19759, Deep Research Bench II) shows a small gain for a few subagents, but output tokens were about three times higher and no confidence intervals are given. Report writing at equal cost is still open.
4. What has better evidence than parallelism: an explicit check for unmet requirements, code-enforced completion criteria, attacking a named leading answer, citation chasing, and checking code-to-paper as well as paper-to-code.

## A. More agents against one agent

### A1. What Do Additional Agents Buy? A Controlled Comparison of Single- & Multi-Agent Systems (2026-12-17), arXiv 2612.28759v1. Preprint. Cambridge and Google Cloud AI Research. MOST IMPORTANT
- Models: Claude Sonnet and 5, Gemini 3.8 Flash, Qwen3-235B. Data: BrowseComp-Plus, WideSearch, others.
- Budget: matched model-call limits at 1x, 2x, 4x and matched optimisation effort. Not equal dollars: Q "the MAS costs 1.2 to 1.6 times as much as the continuation agent" (4.2, on Sonnet and Gemini).
- Q "no MAS outperforms running the same workflow in one context, provided the SAS uses the same test-time compute" (abstract; stated for the newest models).
- Table 4, BrowseComp-Plus, 368 queries (120 for Qwen), accuracy %, communicating MAS (coordinator + 3 parallel researchers) minus single agent:

| Budget | Sonnet | Gemini 3.8 Flash | Sonnet | Qwen3-235B |
|---|---|---|---|---|
| 1x | -11.1 [-15.5,-6.8] | -1.4 [-3.8,+1.1] | -10.1 [-14.1,-6.3] | +14.2 [+6.7,+21.7] |
| 2x | +1.1 [-1.9,+4.4] | -1.1 [-3.3,+1.1] | +3.3 [-0.3,+6.8] | +12.5 [+5.0,+20.0] |
| 4x | +1.6 [-1.6,+4.9] | -0.3 [-2.2,+1.6] | +5.4 [+1.9,+9.0] | +15.8 [+7.5,+24.2] |

- Q "splits 60 model calls across rounds and researchers, starving each context of verification turns and hurting accuracy" (4.2).
- The single "continuation agent": Q "it audits that answer for unverified constraints or open alternatives and runs follow-up search rounds until confident or out of budget" (4.2).
- When it does help: Q "fresh subagent contexts overcome early stopping in Sonnet and single-context accuracy plateaus in Qwen3-235B" (1).
- Latency: Q "the MAS's 90th-percentile latency is 0.68 to 0.88 times that of the SAS" (4.2).
- WideSearch, Table 5 (broad collection, where parallel should win): notebook-keeping single agent beat optimised A-MapReduce by 3.3 to 6.9 row-F1 points (the Gemini gap of 3.3 is not significant), at about a third of the cost on frontier models.
- Unfair baselines: an engineered parallel MAS beat a PLAIN single agent on Sonnet; after the single agent was tuned too, the gap vanished (3; Table 2).
- Limits: short verifiable answers and tables, not long reports. Authors hand-built the winning single agents and discuss this risk in a footnote.

### A2. When to Use Subagents (2026), arXiv 2609.19759v3. Preprint. BEST EVIDENCE FOR SUBAGENTS IN REPORT WRITING
- DeepSeek-V4-Pro and GPT-5.6 Luna, all in Codex CLI; at most 4 agents, no nesting.
- Deep Research Bench II total score (Tables 1, 2; aggregate input/output tokens):

| | DeepSeek-V4-Pro | GPT-5.6 Luna |
|---|---|---|
| Single agent | 51.49 (2,805M/7M) | 52.75 (3,023M/9M; printed "3.023M") |
| TDAG | 54.43 (3,895M/23M) | 54.18 (3,404M/26M) |
| DynTaskMAS | 53.44 (3,240M/21M) | 54.05 (3,250M/25M) |
| GoA | 48.40 (3,816M/23M) | 50.92 (3,672M/25M) |
| SAIGE (theirs) | 55.23 (2,745M/20M) | 55.67 (2,891M/25M) |

- Q "on Deep Research Bench II and AgentIF-OneDay, decomposition appears more beneficial" (5.2). Gain +0.7 to +3.7, but one multi-agent design scored worse. Budgets NOT equal: SAIGE has slightly less input but about 3x output. No intervals or repeats reported in the tables.
- Agent count (Table 3): 2 agents 51.18, 3: 54.95, 4: 55.23, 5: 52.94, 6: 53.74, with input tokens more than doubling from 4 to 6. Q "performance generally peaks at Nmax = 4". Q "increasing the agent budget or deepening the recursion level does not consistently improve task performance" (5.4).
- A plan fixed in advance is fine for reports: Q "the performance of Static Topology remains close to that of our full SAIGE model across varying agent counts" (54.98 against 55.23).
- Removing agents' ability to pull each other's stored results on demand: 55.23 to 53.54 (Table 3).

### A3. Single-Agent LLMs Outperform Multi-Agent Systems on Multi-Hop Reasoning Under Equal Thinking Token Budgets (2026), arXiv 2604.02460v2. Under review
- Qwen3-30B, DeepSeek-R1-70B, Gemini 2.5 Flash/Pro; FRAMES and MuSiQue. Equal THINKING tokens (100 to 10,000).
- Q "SAS consistently match or outperform MAS on multi-hop reasoning tasks when reasoning tokens are held constant" (abstract, Table 1). 1,000-token average: single 0.418; multi-agent variants 0.333 to 0.388. At 10,000 the best are level (0.426 against 0.423).
- Limits: multi-hop QA, no long live search. Gemini budget control was faulty (their own finding). Structured multi-agent did better when context was heavily corrupted (5.3).

### A4. Towards a Science of Scaling Agent Systems (v1 2025, v3 2026), arXiv 2512.08296. Preprint. Google and others
- 260 configurations, iterations or reasoning tokens reported as matched (mean 4,800 tokens per trial).
- Q "Decentralized achieves +9.2% (0.347 vs. SAS 0.318), with Centralized essentially flat at +0.2%" (4.2, BrowseComp-Plus). Independent agents: -35% (Figure 2 caption).
- Loom's design is the "centralised" shape: flat here. Very small token budgets by today's standards.

### A5. From Delegation to Coordination: Learning Efficient Multi-Agent Deep Research (2026), arXiv 2611.17041v1. Preprint. Ant Group. COUNTER-EVIDENCE
- Table 2, BrowseComp, "matched runs under the same budget", without/with swarm: Qwen3.8-Max 63.2/72.3; DeepSeek V4 Pro 67.4/75.3; V4 Flash 65.2/71.2; Ling-3-Flash 59.0/58.0; Ling trained for delegation 66.5/73.5.
- Q "Enabling the swarm changes the base Ling model's accuracy from 59.0% to 58.0%, whereas LEAD-RL improves from 66.5% to 73.5%" (4.3).
- Three large untrained models gained 6 to 9 points. This conflicts with A1. Likely reason (my inference): the no-swarm arm is not shown to have a compaction or continue-and-audit loop, and its token use is not reported, so "same budget" may be a ceiling rather than equal spending.

### A6. Argus: Evidence Assembly for Scalable Deep Research Agents (2026), arXiv 2605.16217v3. Preprint. NOT equal budget
- Table 1 BrowseComp: raw searcher 55.0; one searcher plus verify-and-dispatch loop 62.2; parallel 74.5; 86.2 with 64 searchers at 25.6M tokens per question.
- Parallel answers are pieces of evidence Q "which parallel rollouts often duplicate rather than complete" (abstract).
- Lesson: a loop that checks a shared evidence graph and dispatches for named gaps adds value even with one searcher. The navigator is a trained model, so the gain may not carry to prompts.

### A7. Decomposition Buys Integrity, Not Yield (2026), arXiv 2609.17464v1. Single author, preprint; model fitted to public traces
- 600 production deep-research traces. Q "a two-tier system keeps 57.1% of the findings a flat agent keeps" (4.2; a model extrapolation, not a head-to-head test).
- Q "delegation does not respond to a filling context" (abstract): agents delegate as an opening move, not because they need it.
- Weight lightly, but it agrees with A1 on handoff loss.

### A8. Others
- Why Do Multi-Agent LLM Systems Fail? (2025), arXiv 2503.13657v3, 1,600+ traces: Q "their performance gains on popular benchmarks are often minimal". Failure groups: design, misalignment between agents, verification. Mostly coding, maths and general tasks with older models.
- PACE (2026), arXiv 2611.17610v2, single author, audit of 9 studies: Q "53 of the 123 paired contrasts that beat a greedy pass become nonpositive against the sampled baseline". Lesson: a one-shot bare agent is not a fair opponent.
- Lost in the Maze / SLIM (COLM 2026), arXiv 2510.18939v2: a simple search/browse/summarise single agent got 56% on BrowseComp with o3, 8 points over open frameworks (including multi-agent ones), with 4 to 6 times fewer tool calls. Compared under similar cost in part of the analysis.
- LiveResearchBench (ICLR 2026), arXiv 2510.14240v5: Q "multi-agent deep research systems (69.5) outperform both single-agent web (62.8) and single-agent deep research". NOT controlled: different products, models and budgets.
- W&D (2026), arXiv 2602.07359, Salesforce: parallel TOOL CALLS inside one agent. Q "parallel tool calling with 3 tool calls per turn, the model achieves 68% accuracy with a cost of $65.7", against 66% for $102.5 with one call per turn (first 100 BrowseComp questions; 2 points is noise, the cost saving is the finding). Many calls early then fewer: 74 against 68 constant (Table 3).

### Vendor claim, not a paper
Anthropic engineering post, June 2025 (https://www.anthropic.com/engineering/multi-agent-research-system), read through a fetch tool, wording not string-checked: 90.2% better than single-agent Opus on an INTERNAL eval; about 15x the tokens of chat; token usage alone explains 80% of BrowseComp variance. Its scaling rule (1 agent; 2-4; more than 10) resembles Loom's table. No equal-budget arm is described in what we read.

## B. Clarifying questions

- **IDRBench** (2026), arXiv 2601.06676v3, preprint. 100 tasks, 7 models, simulated user. Interactive beat autonomous by 6.39 points of alignment [5.09, 7.82]. Q "interaction improves performance in 74.4% of cases but degrades it in 19.9%". Q "Planning is the strongest single-stage setting for both models, and All is highest overall" (4.5, Table 4: Gemini 73.71 none, 75.78 planning only, 78.39 all). Planning allowed one turn. Limits: the simulated user sees the private target context, gains measure similarity to a target report, and stage budgets differ. Human check: 2 people, 10 tasks. Interactive runs usually cost more (Table 1).
- **Ask Early, Ask Late, Ask Right** (2026), arXiv 2605.07937v1, PwC, preprint, 6,000+ runs, mostly workflow and coding tasks. Q "goal clarification loses nearly all value after 10% of execution".
- **How Specific Do I Need to Be?** (2026), arXiv 2610.39413v1, preprint. DR Tulu-8B, GPT-5.4 with tools, Tongyi-DR on three benchmarks. Fully vague queries cut answer quality 25.8% to 64.8% (Table 3), while citation precision hardly moved: **a well-cited report can answer the wrong question**. Q "Assume runs exhibit larger answer-quality losses than Unaware runs in three of the four conditions" (6). This is a correlation; the authors say harder ambiguity may explain it.
- Reading for Loom: one early turn is right. Printing assumptions is honest but is not shown to repair quality. Nobody tested "three questions" or "with recommended answers".

## C. Seeking opposing evidence

- **DRNoise** (2026), arXiv 2607.17291v2, preprint. 100 tasks, one false but plausible document added. Table 2 clean/noisy: Gemini 3.5 Flash 96.3/26.0, GPT-5.4 81.7/15.7, DeepSeek V4 Flash 88.7/1.0. Q "mean search calls decrease from 7.1 to 4.5 and complete-route coverage falls from 45% to 16%" (Table 4): **agents stop at the first direct answer**. Q "Generic verification prompts reduce but do not close this gap" (Figure 3, GPT-5.4: 12% to 28%; 64-67% with guidance naming summary-against-record). A second framework (MiroFlow) also fell, 70 to 22.
- **FALCA** (2026), arXiv 2610.28361, preprint. A separate falsifier attacks the CURRENT candidate. Untrained Qwen3.5-4B: Q "its average score increases from 51.8 to 55.5" (4.2; GAIA fell 65.0 to 62.1, budgets for this contrast not stated equal). Trained, same inference budget: 64.7 against 52.8 without it (Figure 3). Q "merely introducing a Falsifier is insufficient to fully realize the benefits of falsification". Small models, short answers.
- **DeepRewind** (2026), arXiv 2609.36344v1, preprint. Four models on DRBench and LiveDRBench; about +3.6 recall and +3.1 precision for 6.5% more input tokens. Q "Graph construction and world-model prediction alone have limited effect when they do not alter the agent's decisions" (Appendix C, Table 4). **Recording a contradiction does nothing; blocking the claim until it is dealt with does.**
- **Search Shapes Conclusions** (2026), arXiv 2609.39026v1, preprint: ranking supporting papers first or opposing papers first shifts what an agent reads. It corrects the estimate statistically; it does not test a disconfirming branch.
- **PaperQA2 / ContraCrow** (2024), arXiv 2409.13740: contradiction detection 73% accuracy, 88% precision on its own test; human experts validated 70% of flagged contradictions.
- No paper found tests Loom's exact form: a disconfirming branch launched at plan time, before a leading answer exists.

## D. Stopping and follow-up

- **Don't Stop Early** (ACL Industry 2026), arXiv 2604.24978v1, Salesforce. Removing explicit completion criteria: Q "HAA falls from 82.09 to 73.67 and coverage from 4.31 to 4.02", with public searches 327 to 224 (Table 3). Removing the outline: HAA 67.30. Steps without the dependency plan: 76.40 and 222 minutes against 47. One internal sales task; NOT equal budget.
- **Diagnosing Search Behavior and Failure Modes** (2026), arXiv 2608.01913v1, preprint. Six agents, BrowseComp-Plus. Q "search effort and answer quality are only weakly aligned"; Q "only 6-23% of episodes are productive" (gold evidence). Two different failures: evidence never found (51.6-64.1% of errors in five of six agents), needing new queries; evidence found but misused, needing stopping.
- **RAAC: When Deep Research Agents Stagnate** (2026), arXiv 2608.15191v1 (a search snippet says EMNLP 2026; not confirmed in the PDF). Outside controller using document novelty and requirement coverage, with THREE actions: continue, intervene, stop. the authors report an average 33% reduction in search calls; Q "while stopping does not prematurely terminate productive iterations". Closest support for Loom's code-side stop rule. Its controller is a model prompted with signals, not pure code.
- **HALT** (2026), arXiv 2608.02009v3, preprint: Q "HALT stops only when cumulative evidence supports each required claim". 3B/7B models, closed multi-hop QA. Works far less well in open search, where it mostly abstains.
- **DeepSearchQA** (2026), arXiv 2601.20975v1, Google DeepMind: both stopping early and padding are named failures. Running one agent more times raised fully correct from 67.18% to 85.71% (n=8), another reason to give the bare arm equal compute.

## E. Outline, writing, review, reading

- **STORM** (2024), arXiv 2402.14207: removing the outline stage cut ROUGE-1 45.82 to 26.77 and coverage 4.88 to 4.37 (Table 2). Old models.
- **AgentCPM-Report** (2026), arXiv 2602.06540v1, preprint: Q "WARP consistently outperforms the Plan-then-write paradigm across all metrics", but only 50.72 against 49.90 for an untrained 235B model (Table 3), no intervals. Letting the draft reopen research helps slightly at most.
- **OpenScholar** (2024 preprint), arXiv 2411.14199, Figure 4a: self-feedback for GPT-4o raised correctness 55.1 to 57.7 and citation F1 31.0 to 39.5; for its 8B model citation F1 was better WITHOUT feedback (50.2 against 47.9).
- **PaperQA2** (2024), arXiv 2409.13740 (3): fixed sequence against agent, Q "The non-agentic system had significantly lower accuracy (t(3.7) = 3.41, p = 0.015)", attributed to the agent changing its searches after seeing results. Citation chasing Q "significantly increased DOI recall (t(3) = 3.4, p = 0.022)"; its accuracy gain was p = 0.069. Three runs, older models, vendor of the product.
- **REFLECT** (2026), arXiv 2605.19196v1, preprint: Q "even the best-performing models achieve overall accuracies below 55%" at spotting planted failures in research traces, worst on evidence verification. So a model reviewer should add gaps, not certify.

## F. Paper against code

- **SciCoQA** (ACL 2026), arXiv 2601.12910v3: 635 discrepancies (92 real, 543 synthetic), 22 models. Best models Q "detect only 46.7% of real-world discrepancies". Hardest type: things the code does that the paper omits.
- **Dude** (EMNLP 2026 Main), arXiv 2609.03416v2, Table 2, GPT-5.4 on SciCoQA, recall/precision/tokens: one agent 58.70/91.53/0.71M; one agent told to look both ways 64.13/84.29/0.75M; several agents both ways without filtering 75.00/74.19/1.04M; Dude 80.43/93.67/0.76M. Near-equal tokens. Q "prompting a single-agent LLM is insufficient to perform effective dual-detection". This is the strongest case for specialised agents found, and it is about looking from both directions plus a filter.
- **Loom's plan extracts claims from the paper only**, so it structurally misses paper omissions.

## G. Method fit, reviews, retraction

- **SciConBench** (NeurIPS 2026 Evaluations and Datasets), arXiv 2606.11337v2: best clean-room F1 0.337. Q "models often invert treatment effects, mischaracterize evidence quality". Q "agents actively exploit open-web access to retrieve the ground-truth CDSR conclusion", even when told not to. Judge validated on expert labels (macro F1 0.837 and 0.868).
- No study found of an LLM rating whether a method fits a specific question (GRADE "indirectness") inside a research agent. One relevant study of LLMs on evidence-appraisal tools (Woelfle et al., medRxiv 2024.04.21.24306137) could not be opened (403), so it is not relied on.
- **Do Large Language Models know Which Published Articles have been Retracted?** (Thelwall, 2026), arXiv 2604.16872: from titles and abstracts, offline LLMs said a retracted article was not retracted in over 80% of cases. Supports a code lookup, not model judgement.

## H. Verdict on each choice in 01-research.md

| Choice | Verdict | Evidence |
|---|---|---|
| Parallel researchers raise quality | Contradicted for strong models on short answers; small unequal-budget support for reports | A1, A3, A4 / A2, A5 |
| Quick question: 0 researchers | Supported | A1, A2 |
| 2-4 researchers, standard | Tentative support on reports, if budget is ample | A2; A1 at 1x is a warning |
| Up to 8 branches, deep | Contradicted | A2 peak at 4 |
| No nested researchers | Supported | A2 |
| 12 calls per branch | Untested; small split budgets hurt | A1 |
| Lead reads 60-word summaries | At odds with evidence on handoff loss | A1, A2 (retrieval off), A7 |
| Gap review and follow-up rounds | Supported as a mechanism; one context does it as well on strong models | A1, A6, D |
| Code decides stopping | Supported in direction; exact rules untested | D |
| Stop when each sub-question has one passage | Risky | DRNoise |
| Two dry searches then stop | Signal supported; should redirect first | RAAC, 2608.01913 |
| At most one early interview turn | Supported | B |
| Three questions; recommended answers | Untested | - |
| Proceed on printed assumptions | Not shown to help; weak negative signal | 2610.39413 |
| Disconfirm branch at plan time | Untested; attacking a named answer is supported | C |
| Contradiction becomes a branch | Partly supported, if it also blocks the claim | DeepRewind |
| Pipeline (fixed-order) researcher | Contradicted | PaperQA2 |
| Citation chase | Supported for recall | PaperQA2 |
| Model review step | Mixed | OpenScholar / REFLECT |
| Paper-only claim extraction for code comparison | Contradicted | F |
| Method-fit labels | Untested | G |
| Method-fit shown as opinion, retraction by code | Supported in principle | G |

## I. Recommended changes (inferences from the above)

1. **Make one-context audit-and-continue the default executor on strong models.** Keep all of Loom's gates (plan, code-counted budget, gap list, stop rules); run branches in one compacting context with a notebook. Offer parallel as "faster, costs more", and as the default for weaker models. Because `submit` is order-independent, this is a scheduling default, not a redesign.
2. **Cap at 4 researchers** including disconfirm and breadth. Extra sub-questions queue.
3. **Split only when each branch keeps a floor budget**; if total budget divided by branches falls below it, run fewer branches. The floor must be measured; no paper gives a number for tool calls.
4. **Give writer and gap review the full findings with passages on demand**, not only summaries.
5. **Move disconfirm after round 1 and aim it at the leading answers.** A sentence with an open contradiction cannot be written as settled. Code can enforce this.
6. **Tighten "answered".** For sentences the answer rests on, need a primary record or two independent sources, or label "single source". A summary contradicting underlying records stays open.
7. **Three actions, not two: continue, redirect, stop.** On the first dry spell require a different query angle; stop on the second. Record "never found" separately from "found but disputed".
8. **Interview:** keep one turn. If scope or purpose is truly unclear, wait for an answer where someone is there; otherwise continue and mark it. A goal change arriving after round 1 should reopen framing, not patch the plan.
9. **Paper against code:** add a code-to-paper pass that lists significant behaviour with no paper passage, then a filter for trivial differences. Say in the UI that a clean result is not proof of a match.
10. **Pipeline researcher:** allow at least one re-query after seeing results; show that it is the weaker mode.
11. **Batch searches inside one agent** (about 3 at once, more early), which cut cost in W&D.

## J. The test

**Problem with 20 questions.** SciConBench reports paired-difference variance 0.0457 (Appendix G). Using it, my calculation of the smallest gap detectable at 80% power: 20 questions 0.134 F1, 40: 0.095, 60: 0.077, 100: 0.060, 132: 0.052, 268: 0.037 (their figure). Gains in the best report study were 0.7 to 3.7 points on a 100-point scale. Twenty questions cannot see that. Repeats reduce run noise, not question variety. The variance is from another metric and domain, so treat it as a guide.

**Arms, all at equal total dollars or tokens, with 1x and 2x budgets reported:** (1) bare agent with continue-until-budget; (2) Loom gates in one context; (3) Loom gates in parallel; (4) another research agent. Arm 2 against 3 answers "do agents help"; arm 1 against 2 answers "does Loom's process help". The present plan mixes these up. Tune all arms on separate questions.

**Reuse:**

| Benchmark | Use | Size | Licence (checked) | Cost |
|---|---|---|---|---|
| **DeepResearch Bench II** (2601.08536) | MAIN: whole reports | 132 tasks, 9,430 yes/no rubrics from expert reports | Code Apache-2.0; data 129 CC BY 4.0, 2 CC BY-NC, 1 CC0 (README) | Judge about $0.25 per report in the paper (Gemini 2.5 Pro, since replaced as default). Agent side: a single agent used 2,805M input tokens in total in A2, about 21M per task if that is the sum over 132, probably mostly cached |
| **SciCoQA** (2601.12910) | Paper against code | 92 real + 543 synthetic | Code Apache-2.0, data CC BY 4.0 | about 0.5-0.7M tokens average per run unit in Dude |
| **DRNoise** (2607.17291) | False-source trap | 100 tasks, clean/noisy pairs | NO licence file found: ask the authors first | Dense index needs a CUDA GPU; also needs its own local corpus, so it tests the engine and not Loom's web fetching |
| **SciConBench** (2606.11337) | Literature-review conclusions | 9,210; use post-cutoff ones | Code MIT; conclusions remain Cochrane/Wiley copyright, dataset gated | About $0.13 (gpt-5.1) to $0.91 (Sonnet) per query clean-room; full 268 about $35 to $244 |
| BrowseComp-Plus (2508.06600) | Cheap repeatable search check | 830 questions, 100,195 fixed docs | MIT tag on Hugging Face | Table 8: about $90 to $836 per 830-question run on 2025 models; $0.45-3.08 per question for A1 systems |
| DRACO (2602.11685) | Alternative for reports | 100 tasks, 3,934 criteria | MIT tag | Not stated; owned by Perplexity, live web |

**Recommendation:** 40 CC BY tasks from DeepResearch Bench II x 4 arms = 160 reports, judging roughly $40 at the paper's rate, agent cost to be measured on 5 tasks first. This sees only differences near 9-10 points; extend to all 129 if the first 40 look close. Block each task's source article in Sources, by address and title: the paper found prompt-only blocking leaked. Fix the judge; on 10 human-labelled reports GPT-5.5 had 91.19% agreement and a Claude judge 83.33% (README).

**Still write ourselves, about 10 items, reported separately:** retracted paper, preprint against published version, method that does not transfer, real unsettled dispute. No agent benchmark covering these was found.

## K. What nobody has tested, as far as found

- Report quality at truly equal TOTAL cost: one context against parallel researchers.
- Loom's own claim: whether code gates and stored passages make reports better, not just easier to check.
- A disconfirming branch launched before a leading answer exists, against one launched after.
- Three questions against one or five; whether recommended answers help; real users at any useful scale.
- Whether readers use a method-fit label, or whether models give it reliably for a specific question.
- Agents handling retracted papers and preprint/published differences in full reports.
- Any fixed stop rule such as "two dry searches" in open-web report writing.
- All of this through a prompt-following harness where the lead agent may ignore the loop.

## L. Limits of this search

arXiv-heavy, a limited number of searches, English only. Several winning-system papers have no independent replication. We ran none of these systems or benchmarks. DR3-Eval (2604.14683, fixed corpus with distractors) was opened only at the abstract; treat as ABSTRACT ONLY. Seen in search results but not opened or not used as evidence: M-GRPO 2511.13288, InteractComp 2510.24668. SearchSwarm 2606.09730 and WebSwarm 2607.08662 were only keyword-skimmed; both are trained or purpose-built systems reporting their own wins.
