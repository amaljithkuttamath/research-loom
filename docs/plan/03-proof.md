# Component 3: Proof

Integrated version. Shared records, fields, states, wording and operation signatures are defined in `records.md` and not repeated here; settled conflicts are in `decisions.md`; the build sequence is `build-order.md`. The earlier version of this plan was written before `evidence/evidence-checker.md` existed; section 9 records what that trial decided.

Read for this plan: the shared brief; the evidence files; plans 01, 02, 04, 05, 06; `src/loom_capture/audit.py` (whole file); `claimcite/text.py` (0.11.1, MIT); `linkml_reference_validator/validation/supporting_text_validator.py` (0.10.0, Apache-2.0, function list and rules); `verifiable-by-construction` raw files `eval/citation/vccr.py`, `eval/citation/claim_support_sentence.py`, `eval/recovery/readset_probe.py` (MIT, fetched from GitHub); the throwaway `swarm/checker/check.py` and its logs. No third-party code was run.

Marks: **[tested]** shown by our trials, **[paper]** from the evidence files, **[untested]** a choice with no test behind it.

## 1. Job

Proof takes a report and, for every sentence, establishes by code which stored passage it rests on (or says plainly which kind of gap there is), then collects a separately produced model opinion on whether that passage covers the whole sentence. It owns the citation format, the matcher, the evidence loop, the states and their wording, the loose-ends list, and the measurement of the reviewer.

It refuses to: fetch or search; rewrite a sentence; show a model opinion in the form of a code result; give any "not found" verdict; say "the agent used this passage" (only "was shown") [paper, F12]; give one trust score for a report.

## 2. Public interface

`check`, `report`, `review_tasks` and `submit_review` are operations; their signatures are in `records.md` section 6. Inside the package, other components also call:

```python
proof.cite_format(route="auto") -> CiteFormat        # the one prompt sentence and the grammar the writer must emit
proof.parse(markdown) -> Draft                       # sentences with spans, headings, markers, footnotes, links. No IO
proof.count_cited(markdown) -> int                   # for the Stop rules (5)
proof.state(claim, checks) -> ClaimState             # the table of records.md 4.2, as one pure function
proof.loose_ends(view) -> list[Item]                 # the only builder of the list (records.md 4.5)
proof.reviewer_test(reviewer, set="proof-200") -> Scorecard
proof.LABELS                                         # (kind, value, reason_code) -> wording; the content of records.md section 4
```

`reviewer` is `Callable[[str], str]` (principle 6). `check` depth: `code` (no model), `standard`, `full` (conflict look on every sentence). Internal exceptions (`NothingToCheck`, `UnknownRun`, `InvalidOutput`, `UnknownPassage`) map to `LoomError` codes in `ops.py`. Running out of review budget is not an error: remaining sentences get `could_not_check: review_budget_spent`.

`check` on a working draft is cheap and repeatable: with `offline=True` and `depth="code"` it uses only stored text and no model, inside 20 s. The engine runs it every round and the Stop rules run it at the end of a turn.

## 3. How it works inside

### 3.1 One pipeline

```
parse -> resolve -> locate -> state -> code cover -> reviewer -> find -> reviewer again -> Report
```

Every writer-supplied citation ends as one evidence row on the Claim (`records.md`: `Claim.evidence`). After `resolve` nothing downstream knows how the evidence arrived.

| Route | Writer emits | Code does | When it is the asked-for route |
|---|---|---|---|
| `cited_id` | `[P12]` or `[P12, P31]` at sentence end | The alias resolves, through the run's Alias records, to a Passage that code made **and** that an Event shows this run was given. Else `unknown_id` or `never_shown` | The agent reads through Loom (`fetch` and `read`, the engine's `research()` loop, MCP-only hosts). Copy errors are impossible [paper F2] |
| `typed_quote` | footnote `[^3]: "quote" URL`, or an inline quote beside a link | The matcher (3.2) locates the words, then maps the span to the Passage that contains it | The agent reads with the harness's own tools. One prompt sentence, 6/6 runs complied [tested, small] |

A sentence with neither is `no_evidence`. Nothing is asked for a third route: the evidence loop (3.4) looks on its own for every sentence left without located, covering evidence, and what it proposes is stored as a separate Check (`nearest_passage` by code, `found_after` by a model). It never changes the claim's state and is never counted as the writer's evidence.

Aliases, not ids: the stored passage id is 16 hex characters and is never shown to a writer. `[P12]` is the per-run alias.

**No reliance on volunteering.** Three layers, each working when the one above is ignored:
1. *Structure.* Inside the engine's `research()` loop the writer only ever sees passages as `[P12] text`, and `status` reports any cited alias the run never handed out, with its line. Not a request: the loop's text format.
2. *Insist.* Where the harness can ask (Stop hook, `after_agent`, check node), the fixable loose ends are returned and the agent gets two asks (component 5's rules).
3. *Find anyway.* Whatever is still bare is searched for in what capture recorded. The agent's cooperation is not needed, because Events come from the tool boundary.

If the agent ignores everything: sentences read "No evidence given", and beneath, where the loop succeeds, "Found afterwards by Loom, not cited by the writer" with the reviewer's opinion on it; with no reviewer, the closest passage by shared words, marked as reviewed by nobody. The report is never blocked for this after two asks, and never shown as clean.

`cite_format("auto")` returns footnotes for a session that reads with harness tools and aliases for one that reads through Loom. The trial found aliases slightly ahead (22/24 against 18/24, could be chance) only with the agent's own reader removed; whether agents choose Loom's reader when they have their own is **[untested]**. Nothing after `resolve` depends on the answer.

### 3.2 Matcher rules (`match.py`)

Text comes from `sources.text()`: one faithful text plus structure (parts, marker spans, line-break hyphens). `audit.plain` is not used; it shares the faults that missed 28 of 95 true quotes on HTML pages [tested]. Every equivalence rule lives here, and each is kept because removing it raised false accusations on true quotes in the trial (sets A / B; 1 / 3 with all rules on) [tested, `abl.log`]:

| Rule | Without it | Form |
|---|---|---|
| Ignore spaces, keep word edges | 19 / 13 | Compare without spaces; a match must start and end at a word edge |
| Line-end hyphens | 10 / 13 | A hyphen at a recorded line end is "hyphen or nothing" |
| Citation markers | 6 / 3 | A marker span may be skipped **in the source text only**. A marker typed in the quote must match as written. This keeps the gain and removes the trial's one accepted altered twin ([74] changed to [77]) **[untested until the re-run]** |
| Other versions and linked copies | 1 / 4; unchecked rises 18 to 26 and 2 to 6 | Search order below |

- **Normalising, applied to both sides:** NFC plus a fixed list of ligatures (not NFKC, which turns 10⁶ into 106), quote, dash and zero-width folding, case-insensitive except for units (mm is not mM). Superscripts stay distinct. Spaces are ignored, except between two digits, where only a thousands space (1 000) may be. **A match may not cut off a sign, decimal, percent, inequality or exponent** next to the quoted words. [Tested on the frozen checker: it accepted 7 of 7 such changes, for example "5 g" from "1.5 g" and "40" from "40%". The new rule is untested.] Numbers are delimited tokens so "5 mg" cannot match inside "15 mg" and `1,000` equals `1000` (claimcite `_NUMBER`, `_splits_number`, `_splits_word`). The quote first passes through Records' redaction, or a quote containing a redacted pattern could never match.
- **Tiers** on the evidence row: `exact`, `normalised`, `elided` (VBC's classes). **No fuzzy pass.** Similarity is used only to tell `wording_differs` from `not_located` and to show the closest text (linkml's rule: fuzzy for suggestions, never for validation; F3 shows fuzzy repair can swap in a different quote).
- **Search order:** (1) verbatim text an Event shows the agent received for that address (a harness copy); (2) Sources' own snapshot of the cited address; (3) `copies(scope="linked")`: PDFs the cited page declares or links, one hop; (4) `copies(scope="same_work")`: other versions; (5) every other source the run holds. The `where` on a located row follows from which text matched (`records.md` 4.1). A hit only at (5) is `other_source`. All links in a footnote are tried before giving up (the trial's wrong-link fault). Text with fidelity `ai_summary` never counts.
- **A miss means absence only where every part searched is `full`.** One PDF page without text gives `could_not_check: image_only (p. 7)` [tested: this caused the trial's false "not found"]. A landing page whose linked PDF was not read gives `could_not_check: linked_document_not_read`. Any HTTP failure is `could_not_check`.
- **`wording_differs` against `not_located`:** closest passage shares at least 30% of the quote's five-word runs. On the trial this separated 222 of 258 altered quotes, 0 of 57 invented ones and 0 of 7 landing-page misses [tested, but the threshold was picked after seeing the data; re-test on set D]. If it does not hold on set D, both collapse into `not_located` with the closest passage still shown.
- **Short quotes:** minimum 3 words when a source is cited, 5 when the search is run-wide, 8 characters for CJK. Under that: `could_not_check: too_short`. A short quote that is located reports its number of occurrences. [The five-word floor rejected genuine quotes: tested. Three is untested.]
- **Ellipses and brackets:** `...`, `…`, `[...]` and editorial `[brackets]` split the quote; pieces of 3+ words must appear in order inside one passage or its neighbour (audit's 600-character gap as the starting value) **[untested]**. A negation inside a gap adds the code note `negation_in_gap` (claimcite's advisory).
- **Limits known today:** the trial was mostly English, on one machine, with quotes not written by agents. CJK edges, equations and tables are unproven; where the matcher cannot segment the text it returns `could_not_check`, not a miss.

Values and their wording: `records.md` 4.1 and 4.3.

### 3.3 Coverage: what code can say (`cover.py`)

Before any model: every number in the sentence (years included) is looked for in the cited passages with the same number rules. Missing ones produce a `numbers_in_passage` Check: "Not in the passage: 37.1%". It is not called wrong; it may be derived. This targets the commonest cause of partial support, an added detail [paper F1]. Rounded and spelled-out numbers match ("about 16" for 15.8, "two hours" for 120 minutes), and a number found in nothing this run read is reported more strongly than one missing only from the cited passage. False-alarm rate on rounded, spelled-out and computed numbers is **[untested]** and is measured in section 7.

### 3.4 Reviewer and the evidence loop (`reviewer.py`, `find.py`, `loop.py`)

**Reviewer input:** the sentence, the two sentences before it (to resolve "it"), the question, full passages with neighbours and source title, and whether only an abstract was read. Never truncated silently [paper B2], never the writer's reasoning, the writer's model name, or which route supplied a passage.

**Reviewer output, points before verdict:**
```
points: [{claim_words, kind (who|what|number|direction|group|comparison|strength|cause|certainty),
          status (covered|not_covered|contradicted), passage_id, passage_words}]
unclear: bool, why
```
Code then checks every `claim_words` is a substring of the sentence and every `passage_words` is located in that passage by the matcher. A point whose quoted words are not there becomes `not_covered`. **Code derives the value** from the points: all covered = `supported`; some = `partly`; none = `not_supported_here`; any contradicted = `contradicted`; `unclear` passes through. **The points must account for the whole sentence:** code lists content words and numbers that no point mentions; if any remain the value cannot be `supported`, and the page says "the reviewer did not address: ...". Uncovered words are exactly the surviving `claim_words` of non-covered points, so the page can underline them. The sentence is reviewed whole and never split into free-standing fragments [paper E].

**Loop**, for any sentence that is bare, `partly`, `not_supported_here`, or has a missing number:
1. *Finder, scope A: what the agent was shown.* Code ranks passages (BM25 in the standard library, query = uncovered words plus the sentence; cited passages' neighbours first, since missing detail is usually adjacent [paper F7]), top 8. A finder call returns passage **aliases only**, and may return none.
2. *Reviewer again*, fresh call, original plus proposed passages, not told which is which.
3. Still short: *scope B, elsewhere*: unread parts of the cited source, then other sources stored in the project. Reviewer once more.
4. Still short: the sentence stays a loose end with `next_move` "cite more, or narrow the sentence" (the engine may open a branch). Proof never searches the web and never edits text.

At most three reviewer calls per sentence. A proposal keeps its scope, so the page says "found afterwards in what the agent was shown" or "found afterwards in a source the agent was not shown". The finder and reviewer are separate calls with separate prompts; the paper behind this loop let its finder review itself, so its 85% recovery is an upper estimate [paper F1]. Ours is **[untested]**.

**Conflicts.** The same finder call is asked for passages that disagree; the reviewer marks each proposed passage supports / conflicts / neither. Runs on key sentences (`standard`) or on all (`full`). A conflict the reviewer reports, and the contradiction pairs in a researcher's notes, are stored as `disagreement` Checks by a model, each naming one passage per side; code then marks every claim citing either passage `disputed` (`records.md` 4.4). The page may say "No conflicting passage found in N shown passages" only where this ran [paper D3].

**Conclusions.** A sentence marked `[from 3, 7]` is a `conclusion`. Code checks the references resolve and reports the weakest state among them. The reviewer gets the premise sentences with their passages and returns `follows` / `partly` / `does_not_follow` / `unclear`, naming the added step. Whether writers mark conclusions reliably is **[untested]**.

**Background.** Only when the writer declares it (`[background]`). Code flags a background sentence that contains a specific number. Unmarked sentences are never silently treated as background [implied-truth effect, paper E2].

**Prompts.** Proof makes the reviewer and finder calls, so it owns their two templates, `support_review` and `find_evidence`, in `src/<name>/proof/prompts/`. The engine owns the stage guides and its own loop prompt. Every prompt file in the package is listed with its hash in one generated manifest, and each opinion records the prompt version it came from.

### 3.5 States and wording (`labels.py`)

The whole table is `records.md` section 4, and `proof.LABELS` is its content in code. Two families never share a mark: code results set the state and its underline; opinions sit in a separate box. Rules: "located" never reads "verified"; "does not cover it" never reads "false"; "unclear" and "could not check" are separate and neutral; every sentence has a state; opinions sit under the passage, reasoning folded, with the scorecard line ("on 200 labelled sentences this reviewer missed X in 10 weak citations and flagged Y in 10 good ones") [paper H, I]. The headline counts quotes and cited passages located, not claims (`records.md` 4.7).

### 3.6 Who supplies the reviewer

| Harness | Reviewer | With none |
|---|---|---|
| Python, LangChain | `reviewer=` callable on `check`, `report`, `research` and `LoomMiddleware`; the middleware may reuse the agent's model object in a fresh call | code results only |
| CLI | `--reviewer` (endpoint or shell command such as `claude -p`), or project config | code results only |
| Claude Code, Codex | a `<name>-reviewer` subagent with fresh context works through `<name> review-tasks` and `<name> submit-review` as an engine step (`review`). Each task carries its complete prompt. A hook cannot run a model | code results only |
| MCP-only host | only if the server was started with `--reviewer`. `review_tasks` and `submit_review` are not MCP tools: the writing model never reviews itself in its own context | code results only |

Every opinion records model, version, prompt version, passage hashes and `reviewer_relation` (same model, same family, other family, unknown). **No model at all** still gives: every sentence's state, located quotes, shown-to-agent, number checks, closest passage by shared words ("nobody has reviewed this"), and the header line "Support was not reviewed: no reviewer model was configured".

### 3.7 Outside reports

`check(markdown)` with no run opens a `check_only` run: parse with `audit.blocks/addresses/quotes`, ask Sources for each cited address, run the matcher, then the evidence loop limited to the cited sources. A citation applies to its own sentence only; earlier uncited sentences in the paragraph say "No evidence given; a citation follows in this paragraph" and the finder tries that source first (the all-preceding rule in [paper A] inflates failures). With no Events, `shown_to_agent` is `no_record` and is not a loose end.

`shown_to_agent` is answered from Events alone, per evidence row: `shown` when the located words are in verbatim Event text of the run; `summary_only` when the only Event for that source holds a model-written summary (a harness reader that summarises pages produces these; today's adapter already marks them); `snippet_only` when the source appeared only in search results; `not_shown` otherwise.

### 3.8 Cost per report **[untested estimate]**

50 sourced sentences, two paragraph passages each: about 1.4k tokens in and 250 out per reviewer call, so 70k in / 12k out for the first pass. If 15–60% need the loop (our trial: 2–6 of 24 not fully supported; paper F1: over half for some models), add 8–30 sentences × up to two rounds × about 4k in: 60k–240k. Total roughly 0.13–0.3M input tokens, the same order as writing the report. Controls: cache on (sentence, passage hashes, prompt version, model); `budget`; `depth="code"` costs nothing and runs in seconds (25 quotes took 10, 13 and 30 s with fetching [tested]).

## 4. Needs and gives

- **Sources (2):** `text()` with parts, marker spans and hyphens; paragraph-sized Passages that never cut a sentence, with neighbours; `copies()`; `adopt_event`; reason codes.
- **Records (4):** `view`, `passage_text`, `events`, Alias lookup; `code_writer('proof')` for Check and Report; `proposals` for Claims and opinions; `redact()`.
- **Engine (1):** gives `cite_format`, claim states and `loose_ends`; reads the engine's Checks and the model-raised `disagreement` Checks as input to the list. It does not call the engine.
- **Harnesses (5):** `check(offline=True)` inside 20 s (code only), `count_cited`, `review_tasks` / `submit_review`.
- **Experience (6):** the frozen `Report.states`, `counts`, `loose_ends`; `LABELS`; highlight spans on evidence rows; uncovered words; scorecards.

## 5. Reuse

- `audit.py`: `words`, `blocks`, `addresses`, `quotes`, `REF`, and the `Record.gaps` logic ("a missing quote proves nothing when tools were unrecorded"). Not reused: `plain`, `lower`, `locate` (the tag-space and word-edge faults) and the old `LABELS` wording ("Quote found", "Quote not found"), which `records.md` section 4 replaces. `canonical` moves to Sources.
- claimcite `text.py`: number token and boundary rules, negation advisory. About 120 lines copied with the MIT notice.
- verifiable-by-construction: tier names, evidence-before-verdict output order, "support the WHOLE claim" and "question is context, never evidence" prompt rules, the claims funnel.
- linkml-reference-validator: editorial-bracket handling; fuzzy for suggestions only. Ideas, no code.
- BM25: written in about 40 lines; no dependency.

## 6. Failures and what the user sees

| Case | Shown |
|---|---|
| Source blocked, stub, or a page without text | "Could not check" with the reason, grey, never counted as a miss |
| Reviewer output invalid twice | `could_not_check: reviewer_no_answer`; code results stand |
| Reviewer quotes passage words that are not there | That point becomes not covered; counted in the scorecard |
| Reviewer fails its bars, or has no scorecard | Opinions hidden behind "Show unmeasured reviewer opinions" |
| Hooks never ran | "No record of what the agent was shown"; finder falls back to cited sources |
| Report with no citations at all | Headline says so; every sentence "No evidence given"; found-afterwards results listed separately |
| Budget spent | Remaining sentences `could_not_check: review_budget_spent` |

## 7. Tests

- Matcher: fixtures from the trial's four checker faults and three real errors; **re-run of sets A and B through the Sources text and these rules: at least 134 and 125 true quotes located, at most 1 and 3 not located, zero altered twins accepted including [74] against [77]**; property test that normalising never deletes a word or digit.
- Rules: no path writes `by: code` from a model output; value is derived from points by code; an opinion never changes a state (property test); `state` table, one fixture per row.
- Loop with scripted finder and reviewer: scope order, three-call cap, route labels.
- **Reviewer measurement, before any opinion is shown by default.** `proof-200`: 200+ sentence–evidence pairs from real Loom reports, naturally occurring errors first (planted ones reported apart, since planted errors flatter reviewers [paper C]). Two people label blind from the same passage; disagreements stay "unclear". Reported separately: weak citations missed, good citations flagged, unclear rate, agreement on which words are uncovered, repeat-run stability, number-check false alarms, and loop recoveries confirmed by people.
- **Bars [chosen, not measured]:** missed ≤ 20%, flagged ≤ 20%, unclear ≤ 15%, repeat agreement ≥ 95%, number-check false alarms ≤ 10%. With 200 items each rate carries about ±6 points; say so.
- **If it fails:** opinions are opt-in and labelled unmeasured; if missed ≤ 35% they may still order the loose-ends list; otherwise they are not used. The product then ships passages, code checks and number checks only. `<name> reviewer-test` lets any user score their own model; a model with no scorecard is "unmeasured".
- **The test that would prove the idea wrong:** on `proof-200`, if the reviewer fails both bars with every model tried, or people confirm fewer than half of the loop's claimed recoveries, then "partly supported" and "found afterwards" are noise and Proof is a quote checker plus a passage viewer. The brief already says that alone is not a reason to choose Loom.

## 8. Build slices

The cross-component order is `build-order.md`. This component's parts, with the slice they land in:

1. **Parse, match, states** (slice 1). `cite.py`, `match.py`, `labels.py` on today's ledger. Done when the sets A and B bars hold and the 30 benchmark and 24 trial reports reproduce hand results.
2. **Resolve, Report, loose ends** (slice 2). Both routes to evidence rows; Records writes; `count_cited`. Done when a check-only run and a real brief render on the page.
3. **Number check and no-model finder** (slice 3). Done when the false-alarm rate is measured on 100 sentences.
4. **Aliases route** (slice 4).
5. **Reviewer** (slice 8). Prompt, schema, derived value, `review_tasks`. Done when `proof-200` exists and one scorecard is published.
6. **Loop and conflicts** (slice 8; the `disagreement` record and `disputed` rules land in slice 6). Done when people have confirmed or rejected 50 recoveries.
7. **Conclusions and background; `reviewer-test` command and scorecards in the page** (slice 8).

## 9. What the checker trial decided, and what stays open

The earlier plan listed ten things `evidence/evidence-checker.md` had to decide. Results:

| # | Question | Result | Choice |
|---|---|---|---|
| 1 | False "located" on altered twins | 1 of 342 accepted, from stripping markers on both sides. That set held no clipped numbers, signs or units; 7 of 7 of those were accepted | Markers skippable on the text side only (3.2); re-run must show zero |
| 2 | Misses on genuine quotes with complete text | 1 of 153 (tuned set), 3 of 130 (fresh set) | No "not found" verdict at all; neutral `not_located` |
| 3 | Threshold between altered and absent | 30% overlap of five-word runs: 222/258 altered, 0/57 invented, 0/7 landing | Used, marked as fitted after the fact |
| 4 | Short quotes | Five-word floor rejected genuine quotes | Three words when a source is cited; untested |
| 5 | Completeness rule | "60% of pages have text" changed nothing; one empty page caused a false miss | Per part (`02-sources.md` 3.1) |
| 6 | Stub and bot-page signals | No effect when removed | Kept as cheap insurance; the 20,000-character cut-off is replaced by `landing` |
| 7 | Ellipsis gap and piece length | Not tested | Starting values; untested |
| 8 | Non-English, equations, tables | Not tested (set mostly English) | `could_not_check` where the text cannot be segmented |
| 9 | Other versions; Event text rescuing a failed fetch | Removing versions: 1/4 misses, unchecked 18→26 and 2→6. Event rescue not tested (quotes were not agent-written) | Versions kept; rescue measured on set D |
| 10 | Extractors | Standard-library parser beat trafilatura (13/10); pypdf equals pdfium (1 of 83 missed each) | Sources: own parser plus pypdf |

Worst hole left by the trial: 7 of 9 quotes that sit in a PDF linked from a landing page came back as misses. `02-sources.md` 3.2 follows one hop; until set L passes, such a page is `could_not_check: linked_document_not_read`, never a miss.

Settled in `records.md`: the Check fields (`value`, `reason_code`, `passage_ids`, `points`, `model`, `other_id`, `evidence_n`), `Claim.evidence`, `span`, `declared_kind_by`, Source `parts`, aliases. The shared brief's product line becomes "the passage that supports it", never "used by the agent", and its 39–77% line becomes: "In one 2026 preprint, an unnamed model reviewer marked 39–77% of citations from 11 commercial models as supported; unsupported included 'could not tell'."

Defaults that apply unless the owner says otherwise:
- Opinions from an unmeasured model: hidden behind a click.
- Conflict look on key sentences only; `depth="full"` for all.
- Loose ends may suggest narrowing a sentence; the agent edits, Loom never does.
- A second, different-family reviewer on flagged sentences: off; when on, disagreement becomes "unclear", never a confirmation [paper G].

Owner decision (`decisions.md`): who labels `proof-200`. It needs two people for about a working day each **[guess]**.
