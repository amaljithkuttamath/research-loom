# Evidence: how to make generated text cite its evidence reliably

For component 3 (Proof). Papers were read as PDF text, December 2026. Quotes marked `[src:ID]` were checked by script against the PDF text, ignoring case, spacing and punctuation (19 of 20 matched; the F1 heading "Most missing evidence..." is split across columns in the extracted text and was confirmed by eye). "Read in part" means the abstract, method and result tables were read but not every appendix. Conclusions marked INFERENCE are ours, not the papers'.

## 1. Answer to the live choice

| Option | What the evidence says | Verdict |
|---|---|---|
| Agent types an exact quote | Strong 2026 models copy short quotes from clean text almost perfectly; small models, long spans and PDF text do worse. The bigger failure is that a real quote does not cover the whole sentence. | Keep as an input format where Loom gets only text, not the default |
| Agent cites numbered passages, code inserts the text | Copy errors become impossible. Wrong or too few passages remain possible. Needs roughly paragraph-sized passages and several IDs per sentence. | Default (INFERENCE: no head-to-head test exists) |
| Separate step finds evidence after writing | Poor when the text was written without the sources. Promising when the search is limited to passages the writer actually read. | Second step, over captured passages only |

**Recommendation.** Combine the last two. The writer cites one or more passage IDs per sentence. Code inserts stored text. A second pass looks at each sentence not fully supported and proposes more passage IDs from what the agent was shown. The support reviewer then judges again, independently. Unsupported parts stay visible.

Confidence: strong that support, not copying, is the main failure on capable models. Moderate on passage size and on the second pass. Weak on IDs beating typed quotes, because nobody has compared them directly.

## 2. Main findings

### F1. Verbatim is not the same as supported (most relevant paper)
*Verifiable by Construction: How Well Do LLMs Substantiate Their Clinical Claims with Verbatim Quotes?* Zhang et al., 2026, arXiv 2609.15964v3. ML4H 2026, PMLR 346 (peer reviewed). Fourteen models, 222 synthetic clinical questions, four guidelines, retrieval held fixed. Method is exactly our option 1: a typed quote inside a citation marker.

> "Opus produces verbatim quotes for 98.0% of its claims, but fully substantiates only 37.1%" [src:2609.15964]

(Abstract; Table 1.)

| Model | Citations whose quote passes the text check (Table 2) | Claims fully supported by a checked quote (Table 1, CCR) | Supported after evidence search (SCR) |
|---|---|---|---|
| Opus | 100.0% | 37.1% | 85.1% |
| Sonnet | 98.9% | 36.4% | 86.0% |
| gpt-5.4 | 97.4% | 75.6% | 92.7% |
| gemini-3.8-flash | 100.0% | 73.5% | 92.2% |
| Haiku | 69.0% | 24.9% | 38.6% |
| gpt-4.1-mini | 66.2% | 13.2% | 29.3% |
| glm-4.7-flash | 78.8% | 21.1% | 43.3% |

- The shortfall is mostly *partial* support. For Opus: 244 full, 399 partial, 2 none (Table 3). The usual cause is an added detail the quote does not contain.
- Asking for quotes that support EVERY point, instead of a SHORT quote, helped:

> "Strict claim support rises for every model under the variant, by 11.3 percentage points on average, while citation coverage and verbatim compliance remain almost unchanged." [src:2609.15964]

  (Appendix A.17.) End-to-end CCR rose for 13 of 14 models; gpt-4.1-mini fell 4.8 points because coverage fell. Opus went from 37.1% to 54.0%. Quotes grew 1.27 times.
- Evidence search over the sections the model had read recovered most partial claims:

> "Most missing evidence is already in what models read" [src:2609.15964]

  (Finding 3; Appendix A.16.) **Caveat:** the same judge model that finds the span decides it is enough; code only rechecks that it is verbatim. Treat 85.1% as an upper estimate, not a measured repair result.
- Judge check: 70 pairs, two human annotators who are also authors, kappa 0.858 and 0.810 against the judge. Another judge gave kappa 0.647, and the third-judge table shows lower strict support. Absolute numbers depend on the judge.
- Limits: clean guideline text, answers known to be present, two- to three-sentence answers. Not long reports or web pages.

### F2. Typed quotes from PDFs and long spans are less reliable
*ResearchQA*, Imran and Solanky, 2026, arXiv 2607.11074v1. Preprint. Eight models, 100 questions sampled from 6,211, each asked about one scientific paper. "Citation accuracy" means the quoted text was found after normalisation. Range 0.700 (gpt-oss-120b) to 0.845 (Haiku); Opus.809, gpt-5.4 0.834 (Table 1).

> "line-break hyphenation, mid-word spaces, ligatures, smart quotes" [src:2607.11074]

These are the PDF faults the matcher tries to absorb (Methods). The paper cannot say how many misses are model errors and how many are extraction noise. That is itself a reason not to show "not found" as "fabricated". Limits: generated questions, no human ground truth, one Gemini judge for the other scores.

*When Copying Is Hard* (CopyGen), Zhang et al., 2026, arXiv 2610.28393v1. NeurIPS 2026 poster. Exact copying of long spans.

> "Even the strongest frontier LLM, DeepSeekV4-Pro, reaches only 56.03 EM on Contract" [src:2610.28393]

(Section 4.2, Table 16 as cited there.) Average exact match for three frozen 4B to 8B models was 51.9, and 70.3 with the plugin. The task needs the whole right span in the right format, so it is harsher than short quotes. Needs logit access; closed APIs do not give it. Code: https://github.com/mbzuai-nlp/CopyGen (MIT).

### F3. The closest comparison of our three options is small and mixed
*Explicit Evidence Grounding via Structured Inline Citation Generation* (FullCite), Yeginbergen et al., 2026, arXiv 2606.07130v1. Preprint. Qwen3-8B and Gemma-3-12B only; ASQA, BioASQ, ExpertQA. Compares prompted quotes, constrained decoding, and typed quotes repaired to the nearest source text (word overlap 0.7).

> "while LLMs are generally effective at identifying relevant documents, they struggle to identify the precise supporting spans within them" [src:2606.07130]

(Abstract.) Table 2, snippet F1, prompted to repaired: Qwen on ASQA 12.80 to 61.87, on BioASQ 6.18 to 24.23. But Gemma on BioASQ *fell* from 28.84 to 20.90. The authors also report less similarity between claims and citations in some settings.

- Constrained decoding failed often: around 40% of ASQA questions exhausted retries (Section 6).
- 81.8% of BioASQ citations went to the first two of five documents. Passage order biases citation.
- "Post-hoc" here means repairing a quote the model already typed. It is not evidence for finding sources after free writing.
- INFERENCE: fuzzy repair can silently replace an altered quote with a similar one. Passage IDs avoid this.

### F4. Passage size matters; one sentence is often too small
*Are Finer Citations Always Better?* Wang et al., 2026, arXiv 2604.01432v4. Listed on the NeurIPS 2026 site; whether main track or workshop was not confirmed. Llama-3.1-8B, Llama-3.3-70B, GPT-OSS-20B and 120B; 585 English LongBench-Cite questions; numbered chunks of 1 to 32 sentences. This is option 2.

> "enforcing finegrained (sentence-level) citations forfeits gains of 2–97% in attribution quality (median 40%) relative to the best-performing granularity" [src:2604.01432]

(Abstract.) Best chunk size was 4 to 8 sentences in 12 of 16 settings, 16 to 32 in the other four (Section 5.1). Answer correctness moved between -2.3% and +4.4%.

- **Partly a metric effect:** precision counts a chunk as right if any part is relevant, which favours big chunks. The authors note this and reply that recall also peaks in the middle. Chunks were ideal gold documents, not retrieved pages.
- **Version warning:** the search listing for version 1 gave 16 to 276%; version 4 gives 2 to 97%. Use the later one.
- They fix one size per run. Letting the model cite ranges of small units was not the main test.

**Contrary result.** *LongCite*, Zhang et al., 2024, arXiv 2409.02897v3; Findings of ACL 2025. With GLM-4, sentence IDs with ranges beat 128-token chunks: citation F1 65.4 against 51.6 one-pass (Table 4, LAC-S and LAC-C). Those chunks cut sentences in half. Old model.

INFERENCE that fits both: store sentences and never cut one, let the model cite a block of about 4 to 8 sentences or a paragraph, and highlight the best sentences for the reader.

### F5. Citing while writing can cost answer quality; the cost is old evidence
LongCite, same paper. Sentence IDs, one pass, against answers without citations: correctness kept was 88% for GPT-4o, 99% for Claude 3 Sonnet, 95% for GLM-4 (Table 3).

> "generating responses and citations at once through in-context learning always leads to correctness degradation" [src:2409.02897]

(Section 2.4.) The table itself shows some cells above 100%, so "always" is too strong. Finding evidence after writing kept 100% of the answer, because the answer did not change. Citation F1 was 65.8 for their pipeline (CoF), against 79.1 for one-pass citing over retrieved sentences, whose answers kept only 79% of correctness (Table 4). All 2024 models; must be retested. Apache-2.0: https://github.com/THUDM/LongCite

### F6. Finding citations after the fact: the details decide it
**Against, when text was written without sources.** *ALCE*, Gao et al., 2023, arXiv 2305.14627, EMNLP 2023. ASQA with ChatGPT: citation recall 73.6 when writing from passages, 26.7 closed-book plus later citation (Table 4).

> "generates texts that are correct but not similar to any retrieved passages, making it difficult to match a citation post-hoc" [src:2305.14627]

(Section 5.1.) Old models; the mechanism still applies. Code MIT: https://github.com/princeton-nlp/ALCE

**Against.** *The Extractive-Abstractive Spectrum*, Worledge et al., 2024, arXiv 2411.17375v1. Preprint. Human raters, 480 queries, GPT-4 and Gemini. Systems that chose quotes first had citation precision of 95 to 100%.

> "methods like the GPT-4 + Vertex pipeline and Gemini that provide post-hoc citations are more susceptible to precision errors" [src:2411.17375]

(Section 6.1.2.) Coverage was 43.4% and 15.0% for those two. The later-citation systems also wrote from memory or used different models, so timing is not isolated.

**For.** *Generation-Time vs. Post-hoc Citation*, Saxena et al., 2025, arXiv 2509.21557v2. NeurIPS 2025 workshop. Llama-3.1-8B; four datasets. On ALCE, best later method 75% coverage and 42% correctness, against 37% and 21% while writing. On FEVER, citing while writing won correctness, 94% against 75%, with 27% against 74% coverage (Section 4).

> "Retrieval augmentation emerges as the primary driver of citation accuracy." [src:2509.21557]

**Weak basis:** different named methods stand for each side, one is a non-LLM baseline, and the datasets were adapted. Do not use this as proof that later citation is better in general.

**For, as a repair layer.** *CiteFix*, Maheshwari et al., 2025, arXiv 2504.15629v2, ACL 2025 Industry. Anonymous production models, private data, human audit.

> "around 80% of these unverifiable facts were not pure hallucinations, but rather errors in the model’s ability to cite the correct reference" [src:2504.15629]

(Introduction, one model.) Repair gave up to 15.46% relative gain. The best method differed by model. It keeps the original number of citations, so it cannot fix too few.

**For, combining methods.** *Citation Failure* (CiteControl, Citention), Buchmann and Gurevych, TACL 14, 2026, arXiv 2510.20303. Eighteen models.

> "the predicted citations from a weaker citation method can complement those from a stronger citation method" [src:tacl66]

(Section 6.2.2.) Combining generated, attention and search-based citation beat generated citation in every model and dataset group but one. Attention needs open weights; search plus generated IDs does not. Code Apache-2.0: https://github.com/UKPLab/tacl2026-citation-failure

**Against repair as a cure.** *On-Device Deep Research at 4B*, Chaganti, 2026, arXiv 2607.12257v1. Preprint, one author, one 4B model. Repair raised supported citations from 0.437 to between 0.659 and 0.689, but recall of the right papers fell from 0.385 to between 0.267 and 0.299 (Table 5). Showing 1,500 rather than 400 characters of each source raised support from 0.45 to 0.58. Lesson: report how many claims lost a citation, not only the improved support rate.

**RARR**, Gao et al., ACL 2023, arXiv 2210.08726. Edits text after searching. Human-rated attribution 35.4 to 43.4 on Natural Questions with PaLM (Table 1), with intent kept in 90%. It improves but is far from fixed. Its models are obsolete. Do not auto-rewrite a user's report on this evidence.

### F7. Quote-first writing helps some tasks and hurts others
*Attribute First, then Generate*, Slobodkin et al., ACL 2024, arXiv 2403.17104. Human ratings, Gemini, against ALCE-style whole-document citation (Tables 3 and 4):

| Task | Fully supported, quote-first / baseline | Seconds to check | Notes |
|---|---|---|---|
| Long-form questions | 94.4 / 87.6 | 35 / 59 | Helpfulness 4.5 / 4.7 |
| Multi-document summary | **79.9 / 89.3** | 22 / 47 | Fluency 4.9 / 4.7 |

> "around 42% of the 109 sentences deemed unsupported were partially supported, with the remainder of the attributing details frequently found in immediate proximity to the highlighted sections" [src:2403.17104]

(Section 5.) So show surrounding text. Undetectable typed spans are dropped by string match. Apache-2.0: https://github.com/lovodkin93/attribute-first-then-generate

*Ai2 Scholar QA*, Singh et al., 2025, arXiv 2504.10861v2 (preprint read; system paper). A deployed version: extract quotes per paper, code maps cluster indices back to quotes, write one section at a time. Reported citation score 48.1 to 52.1 against 25.2 to 40.2 for the compared systems (Table 2, GPT-4o judge).

> "in cases where the retrieved passages were not relevant enough, the system failed to answer the question in favor of just discussing the information in the quotes" [src:2504.10861]

(Section 4.3.) They then allowed text labelled "LLM Memory". This supports a visible `background` claim kind rather than forcing a citation. The pipeline was not ablated, so the gain cannot be credited to quote-first alone. Apache-2.0: https://github.com/allenai/ai2-scholarqa-lib

*ReClaim*, Xia et al., Findings of NAACL 2025, arXiv 2407.01796. Unconstrained copied references matched the source 72 to 78% of the time (Table 3); constrained decoding gave 100%. Correctness was sometimes lower: ELI5 claim recall 17.8 against 20.5 for ALCE with Llama3-8B (Table 2). Needs fine-tuning and logits.

### F8. IDs still miss evidence when a claim combines sources
CiteControl again (Table 2). Among correctly answered questions, GPT-5.2 recall of needed documents was 100 on both simple tasks and 92.8 and 93.8 on the two multi-step tasks. GPT-OSS-120B was 75.4 and 91.1. Only document-level IDs were tested.

> "most models generate some citations (n∅ =0) but too few (Diff < 0)" [src:tacl66]

(Section 4.2.) The earlier links in the reasoning are the ones dropped.

*GenProve*, Wei et al., 2026, arXiv 2601.04932v2. Venue not confirmed. Sentence IDs plus a label for quotation, compression or inference. Even the trained model scored F1 65.31 on quotation and 29.36 on inference (Figure 5). INFERENCE: our `conclusion` claims with `from_claims` need their own check, not only passage matching.

### F9. Constrained insertion can break the answer
*Guidance*, Zhan et al., ICML 2026, PMLR 306. Inserts verified facts and sentence IDs during decoding. It raised citation F1 for most small models. Removing its "soft-forcing" step dropped correctness from 70.4 to 48.6 (Table 5). For plain Llama and Mistral it gave shorter citations. Needs logits. Code link given, but no licence file found, so do not copy.

*SymGen*, Torroba Hennigen et al., 2023, arXiv 2311.09188. The clean precedent for "model writes a reference, code inserts the value", for structured data. Sixty people took about 20% less time to verify.

> "annotators were equally likely to identify errors regardless of whether SymGen annotations were shown" [src:2311.09188]

(Human study.) Quality held on some data but generally trailed the baseline on Rotowire. Old models.

### F10. In deep research, the hand-off between agents loses support
*Who is the Agent to Blame?* Hirsch et al., 2026, arXiv 2608.24306v1. EMNLP 2026 main, according to its arXiv comment. Three open systems, 20 examples for diagnosis, 50 for the change test. In one system, single-source snippets had a 3.8% error rate, researcher notes 70.8%. Replacing notes with source snippets moved citation recall from 64.5±3.9 to 69.7±4.1 and precision from 87.6±3.0 to 94.1±2.0 (Table 3). The ± are standard errors, so the recall gain is not firmly established. Report quality did not change. A one-line instruction did about as well on recall. No licence file found in the code repository.

INFERENCE: pass stored passages and IDs to the final writer, not only branch summaries.

### F11. The "39 to 77%" figure in the shared brief is real, with conditions
*Cited but Not Verified*, Onweller et al., 2026, arXiv 2605.06635v1. Preprint.

> "maintain link validity above 94% and relevance above 80%, yet achieve only 39–77% factual accuracy" [src:2605.06635]

(Abstract.) That range is for the stronger models. All 14 range from 24.4 to 76.8% (Table 1). With more tool calls, GPT-5.4 fell from 78.6 to 16.7% and Claude Opus from 80.0 to 57.9% (Tables 2 and 3).

**Conditions:** an LLM judge, checked by reviewing 50 to 100 judgements, with no agreement figure. Its "0" includes contradicted, absent *and uncertain*. Pages were fetched again, not taken from what the agent saw. So some of this may be "could not check". Quote it as "judged supported", not "true".

### F12. A supporting citation may not be the one the model used
*Correctness is not Faithfulness in RAG Attributions*, Wallat et al., arXiv 2412.18004, 2024. After planting the claim in a relevant but uncited document, the model cited that document in up to 57% of tested cases. One model, Command R+. The figure is often repeated as "57% of citations are unfaithful", which is too broad.

*Attributable Post-Rationalization*, Khan and Bhuyan, 2026, arXiv 2609.23053v1, preprint, adds a control:

> "roughly one citation in seven is unfaithful" [src:2609.23053]

(Abstract; Qwen2.5-7B, Wikipedia questions.) So Loom may say "this passage supports the sentence" and "the agent was shown this passage". It must not say "the agent used this passage to write it".

### F13. What readers do with the evidence
*To Believe or Not To Believe*, Irons et al., 2026, arXiv 2603.11393v1. Manuscript. Table 3: checking with passages took 33.0 s against 45.8 s with the PDF, with no significant accuracy difference (83.1 and 85.7%). LLM explanations took 25.4 s but raised acceptance of answers to 86.5%, against 64.7% with passages.

> "LLM explanations, while also enabling rapid assessments, fostered inappropriate reliance and trust" [src:2603.11393]

(Abstract.) Show the passage first and the model's opinion second.

*Citations and Trust in LLM Generated Answers*, Ding et al., 2025, arXiv 2501.01303 (abstract only): trust rose with citations even when they were random. A citation mark is not a harmless decoration.

## 3. Method to copy

**Primary: Verifiable by Construction**, https://github.com/oberst-lab/verifiable-by-construction, MIT licence. Reuse ideas, and code where it fits:

1. `eval/recovery/readset_probe.py` and Appendix B.6: per sentence, search only what the model read; return whole contiguous passages; say none if none.
2. `eval/citation/vccr.py`: exact, normalised and elided quote classes, for typed quotes and outside reports.
3. `eval/citation/claim_support_sentence.py`: full, partial, none, contradicted.
4. The one-line prompt change: evidence must support EVERY point.
5. The funnel: claims, cited, text found, partly supported, fully supported. Always show the first count.

**Our changes, untested:** return passage IDs instead of copied text, and have a separate reviewer call judge the recovered evidence. The paper let its finder judge itself.

**Secondary:** quote indices and section-by-section writing from Ai2 Scholar QA (Apache-2.0).

Suggested flow:
1. Code splits stored text at sentence boundaries, groups it into paragraph-like passages, and gives stable IDs.
2. The writer sees `[P12] text` and ends sentences with `[P12][P31]`. Short IDs: long hashes would invite copying errors (INFERENCE).
3. Code rejects unknown IDs and IDs never shown to that run, then inserts the text.
4. The reviewer labels full, partial, none or contradicted, and names the unsupported words.
5. For partial or none, one search over shown passages proposes more IDs. Step 4 runs again once.
6. Still short: offer the user "narrow the sentence" or show the gap. Never rewrite silently.

## 4. What nobody has tested (as far as this search found)

- Typed quotes against passage IDs with code-inserted text, same models and sources. The live choice itself.
- Either method inside a coding harness writing a long report over many turns, where passages may leave the context.
- Evidence recovery judged by an independent reviewer. The 85.1% figure is self-judged.
- Whether showing ID-tagged passages changes answer quality on 2026 frontier models. The cost figures are from 2024.
- Ranges of sentence IDs against paragraph IDs on noisy web and PDF text.
- Whether code-inserted passages make readers trust weak support more than typed quotes do.
- Tables, figures and numbers as evidence. Most tests here use prose.

**Test to run:** same 20 to 30 questions and same frozen sources; three arms (typed quote, passage IDs, passage IDs plus one recovery pass); one strong and one small model. Blind human labels on a sample. Count fully supported sentences out of *all* factual sentences, uncited sentences, answer quality, tokens and time. Drop IDs as the default if fully supported sentences do not improve and answer quality falls.

## 5. Where the papers argue against the shared brief

1. **`Check.result` has no "partial".** Partial is the largest failure class in F1. Add `partial` for support checks, plus the unsupported words. Keep pass/fail for code checks.
2. **`Passage.position` allows "line" and "section".** One line is too small and a section can be too big. Specify paragraph-like passages with sentence offsets inside.
3. **"The exact passage behind it"** suggests cause. Say "the passage that supports it" (F12).
4. **Branch `summary` as the hand-off** is risky (F10). Branches should return claims with passage IDs too.
5. **"39–77% of claims are supported"** needs its conditions (F11).
6. **Nothing here argues against** keeping `background` and `conclusion` claims separate. F7 and F8 support it.

## 6. Coverage of this search

Results for DR Tulu (arXiv 2511.19399), SelfCite (2502.09604), FRONT (2408.04568) and ACL-Verbatim (2605.21102) were opened but not relied on. ACL-Verbatim is a pure extraction system; its best extractor reached only 53.6 word F1 on 100 query-passage pairs, so "hallucination-free" there means verbatim, not relevant. SelfCite's licence is noncommercial. The 2025 survey (2508.15396) was not used. "Not found" above means not found in roughly fifteen searches, not proof of absence.
