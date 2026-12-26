# Can a model judge whether a source supports a claim? Paper evidence for component 3 (Proof)

Read 26 Dec 2026. "Read" means I opened the PDF or full text and checked the passage or table quoted; I did not read every appendix. Line-break hyphens in quotes are joined. "Not stated" means the arXiv page lists no venue; it does not mean the paper was rejected.

## Short answer
1. A model reviewer is good enough to **sort citations for a person to look at**, not to certify them.
2. It does best on wrong or missing facts, and worst on overstatement, partial support, and scope or qualifier errors.
3. Judges raise many false alarms. On the closest benchmark to ours, they rejected 18-47% of citations that were really supported.
4. High scores come mostly from planted errors. On naturally occurring quotation errors in real papers, detection is far weaker (GPT-4 F1 of 0.09 in one study; 51% caught in another). Both used 2023-24 models. I found no result for 2026 models on naturally occurring errors.
5. A majority vote of several models is not independent confirmation.

## A. Verdict on arXiv 2605.06635: TRUE AS A REPORTED RESULT, WEAK AS A FACT ABOUT THE WORLD
*Cited but Not Verified: Parsing and Evaluating Source Attribution in LLM Deep Research Agents*, Onweller et al. (PwC), v1, 7 May 2026. Header says "Preprint"; no venue stated. PDF read in full.

- **Abstract, exact:** "Our results reveal that even the strongest frontier models maintain link validity above 94% and relevance above 80%, yet achieve only 39–77% factual accuracy, while fewer than half of open-source models successfully generate cited reports in a one-shot setting."
- **Table 1 agrees, for the 11 closed models only.** Links 94.1% (Gemini 3.1 Pro) to 100% (GPT-5.4). Fact Check 38.9% (GPT-5 Mini) to 76.8% (Claude Opus). Across all 14 models, Fact Check starts at 24.4% (OSS-120B) and two models have links near 81-84%. Section 4.1 says "12 of 14 exceed 94% on Link Works".
- **Method (3.1-3.4):** 130 queries from DeepResearch Bench and BrowseComp. A Markdown parser extracts sentence-citation pairs, the page is fetched, and one model prompt gives 1 or 0.
- **What "fact check" means (3.3.3):** "a binary score of 1 if the facts are supported or consistent and 0 if they are contradicted, absent, or uncertain." So a 0 is NOT "false"; it includes "could not tell".
- **Limits**
  - The judge model is never named in the paper.
  - Human check is only "manual review of 50–100 LLM judgments" (3.3.3), with no agreement or error rate given.
  - The parser gives a citation at the end of a passage to "all preceding uncited sentences in that passage" (3.2). That could lower scores for sentences the author never meant to cite.
  - Relevance used source text "truncated to 5,000 characters" (3.3.2). Whether Fact Check was also truncated is not stated.
  - How blocked or failed pages enter the Fact Check score is not stated.
  - No confidence intervals. The authors admit possible judge bias and changing web pages (section 5).
  - The often-quoted "42% drop" from 2 to 150 tool calls is the mean of a 62-point and a 22-point fall in two models (Tables 2-3). It is percentage points, not a relative fall, and there are only two models.
- **A follow-up by an overlapping PwC team (2607.08700, below) found judges on this task mostly over-reject.** It did not re-score the 39-77%, but that figure may therefore understate true support. This is my inference.
- **Safe wording:** "In one 2026 preprint, an unnamed model judge marked 39-77% of citations from 11 commercial models as supported; unsupported included 'could not tell'."
- **Unsafe wording:** "only 39-77% of claims are true", or "23-61% of citations are wrong".

## B. Closest evidence to Loom's reviewer

### B1. Do You Need a Frontier Model as a Citation Verifier? (2026, arXiv 2607.08700). Preprint, venue not stated. Read.
- **Data:** 624 sentence-citation pairs, 25 topics, about 60% deliberately edited; 1,248 human-reviewed decisions. 8 judges from Anthropic, Google and OpenAI.
- **Table 2, factual support:** F1 0.649-0.750, kappa 0.580-0.701. "On factual support every interval overlaps, so no model is statistically distinguishable on that dimension."
- **5.1:** "On factual support, false negative rates vary from 0.183 (GPT-5.4-mini) to 0.470 (GPT-OSS-120B), indicating that most judges reject a substantial fraction of genuinely supported citations." (Here a false negative is a good citation rejected.)
- **5.2:** "Detection is uniformly high, from roughly 86% for the subtlest edits (wrong attribution, minimization, and partial truth) to near 100% for negations and semantic drift". So missing "not" is easy when planted.
- **4.3:** on hard cases, "no single labeling judge reliably matched the human label", 43-67% agreement on factual support.
- **5.3:** "Judge cost per decision spans a 49× range across the 8 models ... and cost does not predict accuracy."
- **Limits:** "limited to a single adversarial document". Only 18.4% of pairs were truly supported, which is unlike normal use. Labels began as a vote of six models, two of which were later tested. Results depend on one prompt. No public data link found in the paper.

### B2. Evaluating and Guarding Citation Faithfulness in Agentic Scientific Synthesis (2026, arXiv 2607.20527). Marked "Manuscript submitted to ACM"; acceptance not stated. Read.
- **Intro:** "the same agent outputs score about 3% to about 18% unsupported across five gold-validated verifiers".
- **5.4:** "60 to 80% of the citations one verifier flags, another calls supported."
- **Table 2 (SciFact, n=208), recall on supported / specificity:** AttrScore-3B 0.90/0.54; GPT-4o 0.46/0.92; DeBERTa-NLI 0.25/0.97. You choose which error to make.
- **5.2:** AUC overlaps (AttrScore-3B 0.88, DeBERTa 0.90, GPT-4o 0.87): "a strict frontier judge such as GPT-4o buys no separation advantage over the local 3B model."
- **Calibration does not carry over by itself (5.5):** a threshold set on easy negatives to catch 90% "catches only 37% of the harder human-labeled negatives".
- **Input rule (7):** "truncating the passage to a fixed prefix, a tempting shortcut, inflates the apparent unsupported rate severalfold and must be avoided."
- **Support is not truth (5.8):** kappa 0.02 on PubMedQA conclusions. "the verifier checks whether a passage supports a claim, not whether a conclusion is correct."
- **Useful pattern:** on a flag, use BM25 to propose another passage (right first time 69%), then re-check. BM25 cannot tell support from contradiction.
- Paper states the kit is MIT licensed: github.com/GooTec/citation-guard. I did not open the repository.

### B3. How Are Citations Wrong? / VeriCite (Nov 2026, arXiv 2611.38957). Venue not stated. Read.
- **Data:** 1,453 citations, 9 error types plus Correct; NLP/ML papers; errors mostly made by annotators. 8 models including GPT-6.1-sol and Sonnet.
- **Table 3:** supported/not supported, average macro-F1 94.53 with reasoning on. Naming the exact error, 53.54.
- **5.4, "Hard tier (Average macro-F1 < 0.5)":** Entity Error (0.39–0.55), Over-Generalization (0.28–0.53), Over-Specific (0.17–0.52), Partial Evidence (0.19–0.43), and Tortured Phrase (0.26–0.82).
- **Models silently repair mistakes (5.4):** "models tend to auto-correct the tortured phrase or entity error before judging the citation."
- Reasoning before the answer raised ten-way macro-F1 by 13.0 points on average, but not for every model.
- **Humans:** kappa 0.763 on 15 samples and 0.634 on 49. Small.
- **Limits:** short evidence passage already supplied; artificial errors; the authors call the binary score only a "diagnostic".
- The paper says the dataset is released, but I found no link or licence in the PDF and none on Hugging Face.

### B4. When Verification Fails: How Compositionally Infeasible Claims Escape Rejection (2026, arXiv 2604.10990). "Preprint. Under review." Read, main tables checked.
- **Abstract:** "models that otherwise saturate existing benchmarks consistently over-accept these claims". They check the most obvious part and stop.
- **Data:** clinical-trial text, science tables and charts; about 200 validated hard negatives per domain, including qualifier omission and scope/population shifts. 8 models.
- **Table 1, rejection of bad claims, normal then hard:** Gemini-3.0-Flash 86.6 to 73.9 on trials and 87.3 to 60.6 on charts; GPT-5.4 94.1 to 88.7 on trials; Sonnet 91.6 to 86.2 on trials.
- Correct claims were also rejected often: GPT-5.4 accepted 80.2% of true trial claims, Sonnet 75.7%.
- **Prompting is not a cure (abstract):** "strategy guidance alone cannot overcome" the bottleneck. Stricter prompts trade missed errors for false alarms.

## C. Naturally occurring errors: the strongest evidence against trusting a judge

### C1. Assessing citation integrity in biomedical publications (Sarol et al., 2024, Bioinformatics 40(7), doi 10.1093/bioinformatics/btae420). Peer reviewed. Full text read; the article carries a correction notice that I did not trace.
- 3,063 citations, 39.18% with an error by their definition. 13.61% of all citations are the minor "ETIQUETTE" class, so do not quote 39% as "wrong facts". Major errors: 18.02%.
- **Expert agreement is low (3.2):** "accuracy labels: 0.18–0.31" kappa.
- **Table 4:** GPT-4 F1 on NOT_ACCURATE = **0.09**, against 0.80 on ACCURATE. Even with gold evidence, the best trained model reaches 0.57.
- **Abstract:** "Citation quotation errors are often subtle, and it is currently challenging for NLP models to identify erroneous citations."

### C2. Same group, Peer Review Congress 2025 abstract. ONLY AN ABSTRACT EXISTS/READ.
Best model (Gemini 1.5 Pro) "obtaining an accuracy of 69%". Giving the whole article "only identified 25% (55 of 220) of the erroneous citations and the 3-step procedure identified 51% (113 of 220)". The steps were find the sentence, retrieve then rerank passages, judge. **Supports passing chosen passages rather than a whole paper.**

### C3. Detecting Reference Errors in Scientific Literature with LLMs (Zhang and Abernethy, AMIA Annu Symp Proc, arXiv 2411.06101). Read.
250 expert-labelled pairs; 112 unsupported. Best overall accuracy 70.0%. GPT-4 class models caught 84-92% of unsupported pairs, but accepted only 14-63% of fully supported ones. It notes: "LLMs were 'confused' by the ambiguity in the span of the part to be verified" when a sentence contained several claims. Older models.
C1 and C3 fail in opposite directions. The error rate depends heavily on label rules, prompt and data, so nobody's published rate can be shown as Loom's rate.

## D. The favourable evidence

### D1. SourceCheckup (Wu et al., 2025, Nature Communications 16:3615; arXiv 2402.02008). Peer reviewed. Full text read.
- **Results:** "88.7% agreement between the Source Verification model and the doctor consensus and an 86.1% average inter-doctor agreement rate" (400 pairs, three doctors, GPT-4o).
- Of 110 GPT-4o (RAG) statements marked unsupported, doctors agreed on 105 ("95.8%", as printed; 105/110 is 95.5%).
- Judge family: Claude Sonnet agreed with doctors 87.0%, not significantly different from GPT-4o.
- **Limits:** medical web pages, simple generated statements, older models, raw agreement rather than kappa.

### D2. DeepFact (Huang et al., ACL 2026 long paper 1586). Peer reviewed. Main text read.
- **Task differs:** it checks claims against the wider literature, not just the cited passage.
- **4.3:** PhD experts working alone "achieved only 60.8% micro-gold accuracy"; after auditing model verdicts with evidence, 90.9%.
- **Table 1:** experts were misled by a wrong agent in 2.8% of flows, resisted it in 13.3%.
- Verifier accuracy 83.4%, about $1.16 a claim ungrouped and $0.21-0.30 grouped, for 5-8 points less accuracy.
- **Lesson:** show evidence and invite dispute; keep labels revisable.

### D3. Verifying the Verifiers (COLM 2025, arXiv 2506.13342). Peer reviewed. Read.
"at least 9.1% of the examples in our initial data collection were ambiguous, and 6.6% were mislabeled" (14 benchmarks). Few-shot examples helped 12 of 13 models; best macro-F1 88.7 (o1). MiniCheck 7B lags on multi-step reasoning. **An "unclear" label reflects a real property of the task.**

### D4. DeepSciVerify (2026, arXiv 2605.27710). Venue not stated. Read.
- Abstract first; read full text only when unclear: 86.7 Micro-F1, against 82.2 for the best abstract-only model. Test set is only 91 items, and contradictions were machine-made.
- **6.2:** of true "not enough information" cases, Claude Sonnet called 34% supported. GPT-5.4 called 33% of supported cases "not enough information". Models differ in when they say "unclear".
- Early exit on an abstract cannot notice that the body limits or contradicts it. Loom should not copy that part. This is my inference.

## E. Splitting claims
- **Decomposition Dilemmas (NAACL 2025, arXiv 2411.02400), read:** "Current popular LLM-driven decomposition methods struggle to consistently improve fact-checking performance across varying input granularities and verifier strengths." Splitting drops context or over-fragments; GPT-4o-mini fell from 71.56 to 54.34 F1 with the finest split (Table 3).
- **MiniCheck (EMNLP 2024, 2404.10774):** decomposition "is not necessary to achieve this high performance".
- **Use:** judge the whole sentence, and have the judge list which parts are covered. Do not replace the sentence with free-standing fragments.

## F. Own-family bias
| Paper | Finding | Limits |
|---|---|---|
| Self-Preference in Medical LLM Evaluation (2611.18616), venue not stated | "all eight judges favored their own answers"; +1.22 rank positions pooled. Hiding names did not remove it | Ranking answers, not checking support |
| Who Judges Matters (2609.17857), venue not stated | same-family lift "3.4–8.4 percentage points" | Pairwise preference; four older open families |
| Do LLM Evaluators Prefer Themselves for a Reason? (2504.03846), venue not stated | "Harmful self-preference persists when evaluator models err as generators"; long reasoning reduces it | Mostly choosing between answers |
| Are LLM Evaluators Really Narcissists? (2601.22548), ICML 2026 | "only 51% of examples in previous findings retain statistical significance" after a fair baseline | So the effect is often overstated |
| Chain-of-Models (2607.28636), work in progress | other-family auditor lifted accuracy 0.822 to 0.844 on a mix of four planted biases; some pairings were weak | Not citation checking |

**Conclusion:** a separate context and preferably another family is a sensible precaution. Nobody I found has measured own-family bias for "does this passage support this sentence". SourceCheckup is mild evidence that family matters little there. Do not claim that a second family makes the check independent.

## G. More judges, or debate
- **Nine Judges, Two Effective Votes (2605.29800), venue not stated, read:** nine models from seven families give "about 2 independent votes' worth of information"; "the best single judge matches or outperforms the full panel across all conditions". Entailment data, close to our task.
- **When Majority Vote Hurts (2612.11523), accepted AAAI-27, read:** a frozen single judge beat the five-vendor majority by 0.110 balanced accuracy; "Panels therefore need labeled auditing rather than trust in agreement." Agent traces, not citations. An open-weight panel showed almost no gap, so this is not universal.
- **Contrary evidence, DebateCV (WWW 2026, 2507.19090), read:** a trained debate system beat earlier methods by 2.6-5.8% (abstract figure). But **debate without its special training was worse** than one GPT-4o prompt (Table 1: 78.8 against 81.6 with gold evidence). Plain majority gained at most 0.6 points for GPT-4o.
- **Use:** one judge by default. A second, different-family judge only on flagged or high-stakes sentences, to route to "unclear", never to certify.

## H. What people do with labels
- **LLMs Help Humans Verify Truthfulness, Except When They Are Convincingly Wrong (NAACL 2024, 2310.12558), read:** users had "below-random accuracy when the explanations are wrong"; 74% accuracy with explanations against 73% with passages.
- **Fact-checking information from LLMs can decrease headline discernment (2308.10800), main text partly read:** it "increases beliefs in false headlines that it is unsure about". So "unclear" can itself be misread.
- **AI labels user study (CHI 2026, 2505.22845), partly read:** describes the implied truth effect, "users trust unlabeled content more, as they assume that it passed a fact check". Its own data are about labels on AI images, not proof labels.
- None tested citation-support labels in research reports.

**The UI must not imply:**
1. that "supported" means "true", or that the paper itself is sound;
2. that an unlabelled sentence passed;
3. that a model opinion is the same kind of thing as code finding the quote (no shared tick or colour);
4. that "not supported" means "false", "unclear" means "probably fine", or "could not check" means either;
5. that two models agreeing is independent proof, or that model confidence is a probability;
6. that one "87% supported" score is comparable between reports, models or judge versions.
Show the passage first, then the opinion and the exact words in dispute.

## I. Recommended way to run it
1. **Code first:** source fetched, complete enough, quote present, numbers and names compared where exact. Anything missing becomes `could_not_check`; do not call the judge.
2. **Inputs:** the exact sentence plus enough report context to resolve "it" or "this"; full cited passage with neighbours, title, section, and whether only an abstract was read. Never a silent cut. Do not include the writer's reasoning or its model name.
3. **Ask for parts before verdict:** list each condition (who, how many, direction, population, comparison, strength, cause, certainty), quote the words covering it, name what is missing. Then the verdict. B4 suggests this shifts mistakes rather than removing them, so measure it.
4. **Labels:** `supported`, `partly supported`, `not supported by this passage`, `contradicted`, `unclear`. Separate `could_not_check` for missing text. The error type (overstated, wrong group, cause from correlation...) is a hint only, given ten-way macro-F1 near 54.
5. **Say "unclear"** when the needed text is outside the passage, a condition cannot be matched to quoted words, words have two fair readings, or two judges differ. Do not use self-reported confidence alone.
6. **Before saying "not supported":** search the same source for a better passage, then re-check. This separates a bad pointer from a bad claim.
7. **Abstract against body:** if the abstract supports it, still look for limits in the body on key claims. If only the abstract was available, say so.
8. **Record** model, version, prompt version, passage hashes and time. Expect scores to move when any changes.
9. **Calibrate** on about 200+ hand-labelled sentences from Loom's own reports. B2's quoted gap closed "by a calibration size of about 200" for its method; hard cases must be included. Report missed errors and false alarms separately.

Steps 3, 5, 6 and 7 are design choices informed by the papers, not a tested bundle.

## J. Reusable data and small checkers
Licences are from Hugging Face cards or the papers, checked 26 Dec 2026. GitHub was not accessible from this session for these repositories, so **repository licences are unchecked**.

| Item | Use | Licence |
|---|---|---|
| MiniCheck-Flan-T5-Large (0.8B) | Cheap yes/no pre-check; 74.7 average balanced accuracy, equal to GPT-4 class in its paper (2024) | MIT |
| MiniCheck-DeBERTa-v3-Large (0.4B) | Smaller version | MIT |
| Bespoke-MiniCheck-7B | Stronger; up to 32K tokens | **No licence on card: ask first** |
| AttrScore flan-t5-xl / xxl | High recall on supported, only 0.54 specificity | Apache-2.0 |
| ClearCheck-8B | Verifier with multi-step training | Apache-2.0 on card; check base-model terms |
| Med-V1 (3B, 2603.05308) | Biomedical, 5-point agreement scale; authors report results comparable to GPT-5 | Not checked |
| ClearFacts / GrayFacts | Cleaned test set plus ambiguous cases. **Best start**, and Gray tests "unclear" | MIT |
| AttributionBench | Mixed attribution data | Apache-2.0 on card; parts may keep source terms |
| SciFact | 1,409 expert-written claims against abstracts; label kappa 0.75 | CC BY-NC 2.0 (**non-commercial**) |
| LLM-AggreFact | Broad test set | CC BY-ND 4.0, access gated |
| Citation-Integrity (Sarol) | **Real** biomedical citation errors | Paper CC BY; data licence unchecked |
| ReferenceErrorDetection (Zhang) | 250 real pairs | Unchecked |
| SourceCheckup | Doctor labels | Paper CC BY-NC-ND; data licence unchecked |
| MisciteBench (2601.16993) | Scope and evidence-strength types; 6,350 model-made miscitations, expert-validated | No link found |

**Trap (2606.12854, BioNLP workshop at ACL 2026, read in part):** in SciFact "All 243 NEI training examples have empty evidence fields", so models learn to spot emptiness rather than judge. Do not tune "unclear" on it alone.
MisciteBench reports 92-97% for frontier models with full text (Table 1), but its metric is Acc-pass@3 and it holds only planted miscitations, so it says little about false alarms.

## K. What I did not find tested by anyone
1. A 2026 frontier judge on naturally occurring overstatement, wrong population, or correlation-as-cause in LLM research reports, with rates per type.
2. Own-family bias on the narrow support question.
3. Abstract against body as its own error type, with a measured catch rate.
4. Whether a "model opinion" label is understood by report readers, or makes unlabelled sentences look safe.
5. The combination Loom wants: code checks, then judge, then visible passage, measured on what the reader decides.
6. False alarms on ordinary reports, where most citations may be fine. B1 had only 18.4% supported.
Absence here means "not found in this search", not proof that none exists.

## L. The test that could prove Loom's reviewer wrong
Take 200+ sentences from real Loom reports. Two people label each from the same passage, without seeing the model verdict; keep disagreements as "unclear". Compare: one judge; judge from another family; two judges; MiniCheck. Report missed bad support, false alarms and "unclear" rate, by error type.
Suggested stop rule (my number, not from a paper): if more than 1 in 5 good citations is flagged, or it misses more than 1 in 5 bad ones, ship the passage view and keep the verdict hidden or opt-in.

## M. Opened but only lightly checked; not used for decisions
- **AIS** (2112.12870): "moderate to high degree of inter-annotator agreement" with trained raters.
- **FActScore** (EMNLP 2023, 2305.14251): claims "< 2%" error, but that is error in the **overall score** on biographies checked against Wikipedia, not per claim.
- **CiteME** (NeurIPS 2024, 2407.12861): models 4.2-18.5%, humans 69.7%. It tests finding the right paper, not support.
- **CiteGuard** (ACL 2026, 2510.17853): GPT-4o judge had precision 1.0 but recall 0.16-0.17 with abstracts, 0.36-0.38 with full text (Table 1). Few cited links would survive such a strict judge.
- **AttributionBench** (ACL Findings 2024, 2402.15089): fine-tuned GPT-3.5 "around 80% macro-F1"; over 66% of errors came from missed fine details. Adding question or response fields did not help (Figure 2).
- **CiteAudit** (2602.23452): checks that references exist, not support.
