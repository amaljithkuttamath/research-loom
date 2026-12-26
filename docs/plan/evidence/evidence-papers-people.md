# How people check and trust AI answers with sources

Read 2026-12-26. I opened the full text of every paper cited below, but did not read each one cover to cover. For most I read the abstract, study method, main results and limits. Entries marked **[abstract only]** or **[part read]** got less than that and carry less weight. Quotes were matched by script against the extracted text (punctuation and line breaks ignored).

"Preprint" means I saw no venue in the paper. "Search listing" means a search result named a venue but I did not confirm it. Strength is my judgement. Strong: large randomised study, or repeated across studies. Medium: one decent study. Weak: tiny, self-reported or an indirect match.

## Bottom line

1. Putting the exact passage beside the claim can help people catch errors. The best direct result is 12.5% to 70% correct on hallucinated content, but with 20 people.
2. Proof on the page is not proof used. Most people do not open sources, and citations raise trust even when they are wrong.
3. The closest study to our idea (PaperTrail, 26 researchers) lowered trust but did not change what people did, and was harder to use. Its comparison page already showed the verbatim source text, so it tests claim-by-claim evidence cards, not whether passages help at all.
4. Written model explanations are the riskiest item on the page. They made people accept wrong answers in three separate experiments.
5. Showing only support is not enough. People missed most contradictions until the page also pointed to them.

## A. Evidence that passages beside claims help

**A1. Traceable Text: Interactive Provenance Links (arXiv 2409.13099, 2024).** Preprint; no venue seen.
- 21 recruited, 20 analysed; mostly patients (median age 60). Within-subjects. Answered tricky questions about medical notes from an AI summary, with or without claim-to-passage links.
- Section 5.1: "participants answered correctly 70% of the time with traceable text, and 12.5% without"
- Time 1.8 against 2.9 minutes. Correct summaries: 75% to 90%, not significant.
- Confidence did not move: "no statistically significant difference in self-reported confidence". So people may not notice they were helped.
- Limits: source notes were about 300 words; questions pointed at the hallucinated part. The paper warns that wrong links could make people overrate a claim.
- Strength: medium. Large effect, tiny sample, narrow task.

**A2. To Believe or Not To Believe (arXiv 2603.11393, March 2026).** Preprint.
- 162 Prolific users, 54 per group, between-subjects. Judged 15 AI-extracted answers (70% correct) from science news articles, using the full PDF, three retrieved passages, or a model explanation.
- Table 3: time 45.8 / 33.0 / 25.4 seconds; accuracy 85.7 / 83.1 / 80.8% (no significant difference); acceptance 71.5 / 64.7 / 86.5%.
- Abstract: "passage retrieval offers a reasonable compromise between accuracy and speed, with judgments of veracity comparable to using the full source text"
- Abstract: "LLM explanations, while also enabling rapid assessments, fostered inappropriate reliance and trust on the data extraction AI, such that participants were less likely to detect errors."
- Section 4.1 (exploratory): for answers that combine several points, the full document gave higher accuracy than explanations, and numerically but not significantly higher than passages.
- Limits: people who did not open the support were excluded, so this shows what happens when passages are read, not whether they will be.
- Strength: medium to strong.

**A3. The Extractive-Abstractive Spectrum (arXiv 2411.17375, 2024; search results list a 2026 TACL version, which I did not open).**
- 31 trained Mechanical Turk annotators, 480 queries, seven systems. Judged whether citations cover a sentence, with timing.
- Section 6.1.4: "simply rewording quoted generations to be paraphrased generations increases T2V by over 40%" (T2V = time to verify).
- Coverage of GPT-4 + Vertex answers was 43.4%, and Gemini 15.0%, while both read as highly useful.
- Section 6.1.3: "convincing generations may lead users to believe insufficiently supported information"
- Trade-off: quotes were quickest to check but less fluent and less useful to read.
- Strength: medium to strong on checking time. Trained annotators, not ordinary readers.

**A4. SymGen (arXiv 2311.09188; 2024 version read).**
- 60 Prolific annotators; text linked to table fields.
- Section 4.2: "annotators were equally likely to identify errors regardless of whether SymGen annotations were shown", with "20% less time to reach a decision". Confidence rose 5%.
- Strength: medium. A plain case of faster and more confident, not more accurate. Table data, not prose.

**A5. GenAudit (arXiv 2402.12566, 2024).**
- 96 document-summary pairs checked by hired workers, half with evidence highlights plus suggested fixes.
- Section 6: "for the summaries where GENAUDIT-produced annotations were given, the recall was 79.4%" against 62.2% (p < 0.02).
- Highlights and fixes were not separated, so the gain cannot be credited to evidence alone. Number of people not found in the part I read.
- Strength: medium to weak.

**A6. Show me the evidence (arXiv 2601.11387, January 2026).** Preprint.
- 208 crowdworkers, eight claims each, two evidence documents placed one click away.
- Section 4: "64% of participants opened both evidence documents for every claim they assessed"
- Abstract: "When participants were presented with natural language explanations, evidence was used less frequently"
- Matters because it is the counter-example to "nobody opens sources": people do when checking is the task and evidence is close.
- Strength: medium.

**A7. BLIP, verifiable provenance (arXiv 2608.25210, 2026; user study section).** Preprint. Eight people. Minimal passages rated 4.75 of 5 against 3.1 for ordinary retrieved passages. "In the no-provenance setting, or when the provenance was insufficient (e.g., for RAG), participants often reverted to keyword search." Ratings only. Weak.

## B. Do people open sources?

| Study | Setting | Rate |
|---|---|---|
| Kim et al., CHI 2025, arXiv 2502.08554 | 308 people, factual questions, real links | 189 of 308 never clicked; 25.8% of tasks |
| Ding et al., AAAI 2025, arXiv 2501.01303 | 303 people, own questions, hover shows URL | 193 of 1,976 answers (9.77%); 42.1% of people at least once |
| AI Overviews, arXiv 2608.04831 (IC2S2 2026 abstract) | 900 US adults, one month of browsing | about 1% of visits |
| He & Liu, arXiv 2601.14611 | 372 people writing short essays | clicking to full text under 1 per round in every layout |
| Warren et al., arXiv 2601.11387 | 208 people, checking was the task | 64% opened everything |

- Kim, Section 4.3.2: "189 out of 308 participants never clicked on sources"
- Ding, results text beside Figure 4: "Of these, only 193 (9.77%)" were manually checked. Checking meant hovering over a link, not reading.
- AI Overviews: "clicks to sources cited in AI Overviews are very rare, occurring in only about 1% of visits to AI Overviews". Observational.
- When people do click, they do better. Kim: with a wrong AI answer, accuracy was 37.0% for clickers against 24.2% for non-clickers. This is a comparison of people who chose to click, not proof that clicking caused it.

Strength that opening is uncommon in ordinary use: strong.

## C. Do citations raise trust when wrong? Yes

**C1. Ding et al. (AAAI 2025, arXiv 2501.01303).** 303 Prolific users; zero, one or five citations; real or random.
- Abstract: "We found a significant increase in trust when citations were present, a result that held true even when the citations were random"
- Random citations were still trusted less than valid ones. Five citations were trusted no more than one.
- Results beside Figure 4: "answers with random citations that were manually checked were no more trusted than answers with no citations at all". The link between checking and lower trust is a correlation.
- Single-item trust question.

**C2. Li & Aral, Human Trust in AI Search (arXiv 2504.06435, 2025).** Preprint. Preregistered; the paper reports about 4,900 participants in a sample representative of the US.
- Results, Figure 3B: "the increases in trust and willingness to share caused by the provision of references are unaffected by whether the references and links are valid or invalid"
- Uncertainty highlights lowered trust "whether that confidence is high or low".

Strength: strong (two randomised studies agree). Both measure stated trust, not wrong decisions.

**But real, relevant sources can reduce errors.** Kim et al. (CHI 2025), 308 people, preregistered. Section 5.1: "sources helped reduce overreliance on incorrect answers and increase appropriate reliance on correct answers". With wrong AI answers, accuracy was 21.8% with nothing, 31.8% with sources only, 23.1% with explanation and sources, 17.2% with explanation only. Even the best layout left most people wrong. Authors stress their sources were real and mostly accurate.

## D. The best evidence against our core idea

**D1. PaperTrail (CHI 2026, arXiv 2602.21045).** Peer reviewed. 26 NASA researchers and engineers analysed (38 took part, 12 excluded). Within-subjects, two editing tasks of about 20 minutes. PaperTrail split answers and papers into matched claims and evidence, showing supported, unsupported and omitted points. The baseline showed the verbatim source text on click.
- Table 1: trust 4.22 to 3.68 (p = .015); reliance .73 to .75 (p = .313); usability 5.05 to 4.48 (p = .026).
- Abstract: "this increased caution did not translate to behavioral changes, as people continued to rely on LLM-generated scholarly edits to avoid a cognitively burdensome task"
- Section 9: "granular provenance information alone is insufficient to change behavior when users face the time pressures and cognitive constraints typical of research settings"
- Section 8: "Users cannot easily distinguish whether an answer claim is flagged as unsupported due to a genuine LLM error or due to insufficient coverage in the source corpus". Direct support for separating "no support found" from "could not check".
- Fair reading: slow system, unfamiliar papers, reliance measured as edit distance, and quality of the edits was not measured. It does not show that errors were missed.

**D2. Overseeing Agents Without Constant Oversight (Microsoft Research, arXiv 2602.16844, February 2026).** Preprint; three studies of 12 people each, all staff at one large technology firm.
- Final interface: linked requirements, evidence, tick marks and assumptions. Accuracy 72.92% to 77.08% (g = 0.18, not meaningful); confidence rose (g = 0.56), most when people wrongly accepted a wrong output (g = 0.85, interval 0.01 to 1.88).
- Section 4.3.2: "The existence of evidence also justified overreliance"
- Section 6.1: "incorrectly confirmed requirements might contribute to higher confidence as they are a highly visible set of green checkmarks". A suggestion, not a tested cause.
- Useful: people praised seeing what was not found: "Spec would be on top because, in particular, it showed what it seemed to be unable to find."
- Strength: weak to medium. Small, hand-made annotations, authors say low power.

**D3. eTracer (arXiv 2601.03669, version of September 2026).** Preprint. Preregistered, 30 Prolific users, within-subjects, human-checked highlights.
- Spotting sentences with contradicting evidence: no highlights 27.9%, support-only 23.4%, support plus contradiction 51.9%.
- Section 8 and Appendix D.4, Table 24. "support-only highlights may signal sufficiency, leading participants to overlook unhighlighted conflicts"
- Solid: support plus contradiction beat support-only (d = 0.82, corrected p = .0029).
- NOT established: that support-only is worse than no highlights (p = .135). What can be said is that it gave no measured gain. The abstract's "false-completeness bias" is a hint only.
- Even the best layout missed about half. Added 26 seconds per task over support-only (p = .052).
- Strength: medium. The most useful single design finding for us.

**D4. DeepFact (arXiv 2603.05912, April 2026; search listing: ACL 2026).** PhD students checking deep research report claims in their own fields.
- Section 4.3: "they achieve only 60.8% micro-gold accuracy—even within their specialties"
- Table 1: rose to 90.9% over four rounds when they reviewed a disputed verdict with a written case. Same experts, repeated rounds, so practice is mixed in.
- Shows that judging a claim is hard even for people who know the field. It did not test a passage-beside-claim page.
- Strength: medium.

**D5. Explainability for Transparent Conversational Information-Seeking (SIGIR 2024, arXiv 2405.03303).** 160 crowdworkers saw source, confidence and limitation notes.
- Section 7 (Conclusion says the same): "users presented with no explanations found the responses more useful"
- People "cannot detect noise in the explanations of system limitations". So a wrong gap note may go unnoticed.
- Strength: medium. Ratings only.

## E. Labels, warnings and confidence

**E1. Verification indicators for storytelling (TimelyAI workshop at CHIWORK 2026, CEUR Vol-4265 paper 4; related CHI 2026 extended abstract).** 26 creative professionals, within-subjects, 20-minute tasks. The closest test of coloured quote matching. Green/yellow/red underlines came from string matching, not a model.
- Table 3: citation hovers 3.46 to 21.35 (p < .001); trust 4.58 to 5.11 (p = .036); source views 1.77 to 2.58 (not significant).
- Section 3: "low-confidence underlines received significantly more" hovers than high-confidence ones. The authors reviewed the flagged quotes and confirmed 79 of 84 as wrong.
- One participant "didn't walk through it very thoroughly" because the marks felt verified.
- 11 of 26 skipped or put off checking for lack of time; 12 of 26 found the quotes visually overwhelming ("a big wall of text").
- Error catching was not measured. "Green" meant the words matched, not that they supported the claim.
- Strength: medium for steering attention, weak for anything else.

**E2. Implied truth effect (Pennycook et al., Management Science 2020, doi 10.1287/mnsc.2019.3478).** **[part read: abstract, model, Study 1 method]** Peer reviewed. 5,271 and 1,568 US adults rating news headlines.
- Abstract: "the presence of warnings caused untagged headlines to be seen as more accurate than in the control"
- Marking some true items as verified "eliminates, and in fact slightly reverses, the implied truth effect".
- Strength: strong for headlines. Applying it to report sentences is my inference; I found no test on AI answers. Implication: a sentence with no mark must not exist.

**E3. Not All Uncertainty Is Equal (FAccT 2026, arXiv 2605.28571).** Peer reviewed. 192 people, medical questions.
- Section 5.2: marks on each reasoning step cut link clicks (31.8% against 55.7%).
- Section 7: "relation-level cues make reasoning transparent enough that users treat the display itself as a substitute for external checking"
- Word-level marks raised agreement with the AI. Strength: medium to strong.

**E4. To Rely or Not to Rely? (CHI 2025, arXiv 2412.15584).** Peer reviewed. 400 people, preregistered, logic and estimation tasks. Abstract: "while interventions reduce over-reliance, they generally fail to improve appropriate reliance". Uncertainty highlighting had the least effect of three. Strong, but not a sources task.

**E5. Comparing Traditional and LLM-based Search (arXiv 2307.03744, 2023).** Preprint in the version read; participant count for this experiment not confirmed. Section 5.1. On a task where the model was wrong, "accuracy plummets to 26% in the control condition", against 58% with red and green marks and 53% with red only. People rechecked the flagged numbers. So a specific mark on a specific wrong item can work. Only one hard task. Medium.

**E6. "I'm Not Sure, But..." (FAccT 2024, arXiv 2405.00623).** **[part read: introduction and summary]** Peer reviewed. 404 people, medical questions. First-person doubt made people "less confident in the system's answers, agree with the system's answers less often, and submit more correct answers". The impersonal wording had weaker, non-significant effects. Medium to strong.

**E7. Review (arXiv 2606.23491, June 2026).** Section 3 concludes the evidence for general warnings "is weak and mixed". A review, so second-hand for each study. It says explicit "no source data exist" statements have been shown to move behaviour but does not make clear which study; I could not trace it and do not rely on it.

**E8. Clinician flags (CARE, arXiv 2606.08969, 2026; appendix, Tables 32-33).** Preprint. Three clinicians. "they edited flagged and unflagged sentences at similar rates (51% vs. 58%), so this difference cannot be attributed to the flags". Weak, but a warning.

**Fatigue:** I found no study that tracked falling attention to proof labels over days or many reports. Clutter and time pressure are documented (D1, D2, E1). "Label fatigue" for this kind of page is unproven.

## F. Written model explanations

**F1. LLMs Help Humans Verify Truthfulness, Except When Convincingly Wrong (NAACL 2024, arXiv 2310.12558).** 80 Prolific users, 16 per condition, 20 claims each.
- Peer reviewed. Sections 5.1 to 5.4. When the explanation was wrong: 35% accuracy with explanation, 54% with passages only, 43% with both, 49% with nothing.
- "Combining retrieval and explanation is not significantly better than just showing retrieved passages alone."
- People found explanations convincing "especially with quotes from the retrieved passages (even when the quotes or reasoning are wrong)".
- Explanations were faster (1.0 against 2.5 minutes).
- Same direction as A2 and Kim et al.: three experiments. Strength: strong that explanations add overreliance.
- Caveat: when explanations were right, they helped (87% against 79%). F1 used an older model.
- Not tested: an independent reviewer's verdict labelled as an opinion. Our label is an untested mitigation.

## G. Layout

**G1. Seeing to Think? (arXiv 2601.14611, January 2026).** Preprint. 372 people, four layouts.
- Hover cards fitted writing flow. The sidebar's scores rose as citation counts rose, but it did worse when citations were few (synthesis b = -1.53, p < .05).
- Section 4.4: "We did not observe significant effects of interface conditions on Transparency, Trust, or Confidence"
- Thinking scores were assigned by a model. Same authors' companion paper (arXiv 2512.12207, 394 people) **[abstract only]** reports clicking stayed infrequent in all layouts.
- Strength: medium.

**G2. Eye tracking of four chatbot layouts (J. Eye Movement Research 2026, 19(4), 89, doi 10.3390/jemr19040089).** Peer reviewed. 23 people.
- Inline chips were most often preferred; panels drew about twice the looking time, which the authors read as effort matching source to sentence.
- Section 4.6: "Mapping accuracy, source opening, and verification success were not measured in the present study"
- Strength: weak for our purpose. Preference and attention, not checking.

**G3. Citation granularity (arXiv 2604.01432).** **[abstract only]** Preprint. Model test, no users. Forcing sentence-level citations "forfeits gains of 2–97% in attribution quality (median 40%)" against the best size, usually paragraph level. So cite a paragraph-sized passage and highlight the key words inside it.

## H. Records of what an agent did or was shown

**Published systems that record it**
- LEDGER (arXiv 2608.18398, 2026, preprint, Section 2): "It reads records emitted by an unmodified interactive session rather than relying on the working agent to self-report." Closest to our capture idea. Two walk-through examples; no user test.
- ProvenanceGuard (arXiv 2606.18037, 2026, preprint): "consumes captured MCP traces with stable tool IDs, source IDs, and raw tool outputs". 281 medical traces. On 361 held-out claims, reject/block F1 0.802 against 0.783 for the best comparison without source identity, a small gap; it adds which source each claim came from (0.858). Tests a checker, not people.
- InterDeepResearch (arXiv 2603.12608, March 2026, preprint, Section 8.3): keeps scraped pages and actions, and traces a conclusion back. 15 frequent users rated tracing 4.33 of 5. No comparison group or error measure; tasks were guided.
- Survey (arXiv 2606.04990, 2026) **[abstract and skim]**: covers evidence tracing and execution provenance; reports no benchmark in its catalogue for the whole provenance chain and little reporting of tamper-evident traces.

So the record itself is NOT new. We must not claim to be first.

**Does it help people?**
- AgentTrace (arXiv 2603.28551, March 2026): 12 people, computer-use agents. Table 2: comprehension 61.3% to 84.7% (p = .003); risk spotting 2.1 to 3.8 of 5. "initial evidence that traceability-oriented interfaces can help users inspect personalized computer-use agents more effectively". The provenance view itself was "less immediately intuitive for some participants". Baseline was a simplified log.
- VibeTrace (arXiv 2611.04466, November 2026, preprint): 20 coding-agent users. Questions about agent logs: accuracy 76% to 95%; time 99.7 to 44.0 seconds.
- Against: D2 above: missed errors, higher confidence, little accuracy gain.

Reading: a good view of a trace beats a raw log for understanding what an agent did. I found nobody who showed that "the agent was shown this passage" helps a reader judge a research claim. Its solid value today is to code: naming the source, separating "never opened" from "opened, no support found", and letting someone audit later.

**Researchers and analysts in practice**
- Gu et al. (CHI 2024, doi 10.1145/3613904.3642497, arXiv 2309.10947) **[abstract and introduction only]**: 22 analysts, observed. Some start from what the AI did, others from whether the data looks right.
- Spatial biologists (arXiv 2609.28723, 2026): ten scientists on their own data went back to their own tools to check.  **[part read]** Suggests opening the original source must be easy.

## I. Design rules for the report page

1. **Show the passage itself, not a link.** On selecting a sentence, open the exact text beside it with the key words marked. One click, no new tab. (A1, A2, A6; medium)
2. **Give the passage enough context.** Paragraph, plus "read more" and the original. Combined claims need all their passages. (A2, G3; medium)
3. **Put a conflicting passage in the same place, at the same weight.** Say "No conflicting passage found in what was checked" only when a check ran, and state what it covered. (D3; medium)
4. **Every checkable sentence gets a state.** No unmarked sentences. (E2; strong on headlines, inferred here)
5. **Keep three facts apart: words match, model thinks it supports, a person agreed.** (E1, D2; medium and partly inference)
6. **Keep four gaps apart:** no source given; source never opened; opened and no support found; could not check. (D1 limits, D2; user wishes, not tested)
7. **Keep the model's opinion second.** Passage first, short verdict, reasoning folded. No essay on why the claim is right. (A2, F1, Kim; strong for the risk; hiding it is untested)
8. **Lead with a short list of what needs a look.** Conflicts and gaps in important claims first; quiet marks elsewhere. (E1, E5, D1; medium)
9. **Use the source's words for key claims and numbers.** Rewording costs over 40% more checking time. (A3; medium to strong)
10. **Keep the trace off the main page,** one step away. (D1, D2; medium)

### Avoid
- Green ticks or "Verified" on a word match
- A single trust score or percentage for the report
- "Sources: 24" as a quality sign (Ding: five citations were trusted no more than one, and random ones still raised trust)
- "AI can make mistakes" as the main safeguard
- Word-by-word confidence colours
- Many panels open at once
- "Unsupported" when the truth is "could not check"
- A model-written explanation above, or in place of, the passage
- Clicks, trust or satisfaction as proof the page works

## J. What I did not find tested

Searches do not prove absence.
- Whether four kinds of gap label are understood or change decisions
- An independent model reviewer's verdict, labelled as opinion, beside a passage
- Whether showing "the agent read this" changes how readers judge a claim
- Proof pages for long research reports, on readers' own questions, with error catching measured
- Repeated use over weeks, and label fatigue
- Error catching for "real quote, wrong conclusion" beside a passage, measured as its own category
- What happens when our own checker is wrong

## K. One small user test

Question: does the Loom page help people reject wrong sentences without rejecting good ones?

- 24 people who write or read research. Each checks two short reports, one per layout, order swapped: (A) the same report with ordinary links; (B) the Loom page.
- 12 sentences per report: 6 sound, 6 flawed. Flaws: two real quotes that do not support the claim, two with a conflicting passage elsewhere in the source, two with no support. Leave one flaw that Loom itself labels wrongly.
- Task: "Would you put this sentence in your own work?" Yes, no, or not sure. Ten-minute limit, because time pressure is where such pages failed.
- Main measure: flawed sentences refused. Also: sound sentences refused, time, and confidence on missed errors.
- Suggested bar, my choice: at least 20 points more flaws refused, no more than 10 points more sound sentences refused, and no higher confidence on the errors people miss.
- If it fails, simplify the page before building more labels. If it passes on "no support" but not on "real quote, wrong conclusion", quote checking is decoration for the errors that matter most.
- 24 people can show only a large effect. Write the bar down before running. Fix sound sentences with two independent people beforehand.
- Cheap add-on: five people sort the gap labels in their own words first.

## Not used
- "39–77% of claims supported" in the shared brief: not checked here.
- Other papers seen only in search results are left out.
