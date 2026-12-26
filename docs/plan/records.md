# Shared records, states, stages and operations

This file is the only definition of what crosses a component boundary. It replaces the "Records that cross boundaries" section of `00-shared.md`. The six plans refer to it and do not restate it. A change here needs a line in `decisions.md`.

Marks used below: **[measured]** by our trials, **[guess]** chosen with no test behind it.

## 0. Names

- `<name>` is the one placeholder for the distribution, the command, the import module and the MCP tool prefix. `<NAME>_` is the environment-variable prefix. The owner picks the name (`decisions.md`, owner decision 1); nothing in the design depends on it.
- Fixed whatever the name: the product name "Research Loom" in prose ("Loom" for short), the project folder `.research-loom/`, the existing repo paths `src/loom_capture/` and `skills/research-loom/`, the class names `LoomError`, `LoomMiddleware`, `LoomCallback`, and the agent-state keys `loom_run_id` and `loom_report`.
- One word per thing: **reviewer** (never "judge") for the model that gives a support opinion; **loose ends** for the list of open items (the engine stage that works through them is still called `audit`); **located** (never "found", "verified" or "passage found") for a quote that code matched in stored text.

## 1. Who writes what

| Writer | May write | Stamped `by` |
|---|---|---|
| Code, through `store.code_writer(component)` | Source, Passage, Alias, Event, Check, Report, Removal, Legacy | `code` |
| Engine code, through `store.engine(run_id)` | Run, Branch | `code` |
| A model, through `store.proposals(run_id, author)` | Claim (text and writer-supplied evidence), opinion Checks, Layout | `model` |
| A person, through `store.person(name)` | Check (kind `mark`), Claim revision | `person` |

No operation lets a model write a `by: code` record. `by` is stamped by the writer object and is never an argument (rules and their test: `04-records.md` section 4).

Every stored line carries the envelope `v, t, id, rev, at, by, writer` (`04-records.md`).

## 2. Records

Fields marked (code) are set by code even on a record a model proposed.

### Run (written by the engine)
`id, goal_id, question, kind, depth, budget, split, split_reason, stage, stages, sub_questions, assumptions, answers, confirmed, partial, implicit, harness, sessions, paths, web_search, capture, reviewer, started, ended`

- `kind`: `brief | literature_review | paper_vs_code | paper | check_only`
- `goal_id`: the goal in `config.json` this run answers, or null; one run answers one question
- `depth`: `quick | standard | deep`
- `budget`: `{calls, used}`, in tool calls counted from Events; the default per depth is a guess until step 0 of the research test
- `answers`: what the person said in the interview, as relayed through `status`
- `split`: `none | in_turn | parallel`; `split_reason` says why a split was refused or made
- `stages`: list of `{name, state: pending | running | done | skipped, at}`; names in section 5
- `sub_questions`: `[{id: "Q1", text, evidence_note}]`, read from the plan text
- `confirmed`: `true | false | null` (null: no confirmation was needed)
- `implicit`: true when an operation opened the run because none was active (section 6)
- `paths`: `{plan, draft, notes_dir, layout}`; null on hosts with no file system
- `web_search`: `available | scholarly_only`
- `capture`: `on | off | unasked | no_hooks_seen` at the time the run ended
- `reviewer`: model name and version, or null

### Branch (written by the engine)
`id, run_id, goal, sub_question_ids, origin, mode, round, fresh_context, status, assigned_to, budget, summary, notes_path`

- `origin`: `plan | challenge | gap`
- `mode`: `focus | challenge | paper_to_code | code_to_paper`
- `status`: `open | running | done | partial | blocked | stale`
- `assigned_to`: `subagent | lead | loop` (who actually did it, as far as code can tell)
- `budget`: `{calls, used}`. No `parent_id`: branches do not nest.

### Source (written by Sources; one Source is one snapshot)
`id, key, address, final_address, kind, work_ids, title, authors, year, origin, route, via_source_id, relation, extent, parts, complete, fetch, existence, match, retraction, text_sha256, fetched_at`

- `id`: `s-` + 16 hex of sha256(canonical address, text hash). Shown to agents and readers only by alias (`S3`).
- `key`: canonical address or work identity; two versions of one page share it
- `kind`: `page | paper | file | code | result` (`result`: a CSV, TSV or JSON file of the author's own results)
- `origin`: `loom_fetch | harness_event | user_file | registry`
- `route`: `cited | same_work | linked_declared | linked_anchor`; `via_source_id` for the last three
- `relation` (when `route` is `same_work`): `same_version_other_format | other_version`
- `extent`: `full_text | abstract | landing | unknown`
- `parts`: `[{n, kind: page | document, label, start, end, chars, level: full | partial | none, reason}]`; reasons in section 4.3
- `complete`: derived, true when every part is `full`
- `fetch`: `{status, http_code, content_type, bytes, truncated, redirects, guard: pinned | proxy, at}`
- `existence`: `{state: found | no_record | could_not_check | not_applicable, strength: identifier_unregistered | no_title_match, asked: [{registry, result, at}]}`
- `match`: `{state: same | differs | unknown, fields}`
- `retraction`: `{state: retracted | concern | none_recorded | could_not_check | not_applicable, notices: [{type, address, date, source}], checked_at}`

Replaces `exists`, `retracted`, `reason` in the old brief.

### Passage (written by Sources; made by code from stored text)
`id, source_id, text, position`

- `id`: `p-` + 16 hex of sha256(text hash, start, end). Code can remake it; a model cannot invent one that resolves.
- `position`: `{part, start, end, label}`
- Size: cut at block boundaries, merged up to about 300 characters, split at sentence ends above about 1,200, never across parts and never inside a sentence **[guess]**.

### Alias (written by code)
`run_id, alias, target_id`

- `P<n>` for a Passage, `S<n>` for a Source, numbered per run in the order first handed to an agent or matched by Proof. The counter lives in Records' key-value store under its lock.
- Agents, prompts, reports and the page use aliases only. Stored records hold the full id. An alias that does not resolve in its run is the state `unknown_id`.

### Screening (literature reviews; proposed by a model, or set by a person)
`run_id, work_id, stage: title_abstract | full_text, decision: include | exclude | undecided, reason, by`

Screening counts are derived from these records. "Undecided" and "full text not obtained" are shown.

### Note (written by a person)
`id, run_id, text, about, state: waiting | delivered, at`

Steering: "also look at...", "skip this source", "stop and write up".

### Candidate (not stored on its own)
`address | ref, work_ids, title, authors, year, snippet, text, provider`

A search hit. It lives inside the Event of the search that returned it. Its snippet never becomes a Passage. `fetch(address)` turns it into a Source. If the search function declares full `text` (a private document store, for example), that text becomes a Source with `origin: harness_event`, and the page says "supplied by the app, not independently opened". Length never decides whether an item is full text.

### Event (written by adapters and by Loom's own tools)
`id, session_id, agent_id, call_id, run_id, branch_id, turn_id, harness, tool, role, origin, locator, final_address, status, http_code, fidelity, text_sha256, summary_sha256, shown_chars, source_chars, links, candidates, imported, at`

- `role`: `search | fetch | read | other`
- `origin`: `harness_tool | loom_tool`. Loom's own `search`, `fetch` and `read` write Events too, so "what the agent was shown" has one source.
- `fidelity`: `converted | partial | ai_summary | tool_output | unreadable | none` (today's `record.FIDELITIES`). `ai_summary` text is never evidence.
- v1 Events keep their format and path.

### Claim (text proposed by a model; one per sentence of a draft or report, or per finding in a researcher's notes)
`id, run_id, rev, text, span, kind, declared_kind_by, section, sub_question_id, key, branch_id, evidence, from_claims, legacy`

- `id`: `c-` + 10 random hex. Drafts are re-parsed on every `status` call; Proof keeps the id (and raises `rev`) when a sentence has the same evidence rows or shares at least 80% of its words with the earlier one **[guess]**, otherwise it is a new claim. Losing an id costs only a person's mark; code Checks are recomputed and opinions are cached by sentence and passage text.
- Agents and layouts refer to a claim as `C<n>`, its position in the checked markdown. `check` and `status` return that number with each sentence. It is derived, not stored.
- A finding in `notes/<branch>.md` is a Claim with `branch_id` set; it is checked like any sentence and is not part of the Report.
- `span` (code): `{start, end}` in the report markdown
- `kind`: `from_source | conclusion | background`; `declared_kind_by`: `writer | code`. A sentence with no marker and no evidence is `from_source` with state `no_evidence`; it is never silently treated as background.
- `section` (code): heading path. `sub_question_id` (code): taken from a heading that carries a sub-question id (`## Q2 ...`). `key` (code): true for sentences under the `Answer` heading.
- `evidence`: only what the writer supplied. For a result number, `{n, route: result_value, source_id, selector, calculation, unit, stated_value}`, recomputed by code. Otherwise `[{n, route: cited_id | typed_quote | address_only, passage_id, start, end, quote, cited_address, tier: exact | normalised | elided}]`. `passage_id`, `start`, `end`, `tier` are filled by Proof when the row is located.
- `from_claims`: ids, for a conclusion
- `legacy`: `{old_status, old_by}` on migrated claims only (section 4.6)
- Replaces `passage_ids` in the old brief (derive it from `evidence`).

### Check (one fact or one opinion about one subject)
`id, subject_id, subject_rev, kind, result, value, reason_code, passage_ids, evidence_n, points, other_id, note, checker, model, by, at`

- `result`: `pass | fail | could_not_check`. A coarse sorting key for code (what blocks, what is listed first). **It is never displayed.** Display comes only from `(kind, value, reason_code)` through the tables in section 4.
- `checker` (code Checks): `{name, version}`. `model` (opinions): `{name, version, prompt_version, scorecard_id, reviewer_relation: same_model | same_family | other_family | unknown}`.
- `points` (support opinions): `[{claim_words, kind, status: covered | not_covered | contradicted, passage_id, passage_words}]`
- Checks are never replaced: the current one per `(subject, kind, by, evidence_n)` is the latest; a Check of revision 1 is not shown for revision 2.
- Kinds and values: section 4.

### Layout (proposed by a model)
`id, run_id, rev, for_markdown_sha256, blocks`

The agent's choice of presentation, written against one exact text of the report. Blocks and rules in section 7.

### Report (written by Proof)
`id, run_id, final, markdown, title, claim_ids, states, counts, loose_ends, layout_id, layout_fallback_reason, ended, asks, digest, tool_version, view_schema`

- `final`: false for a check of a working draft, true for the finished report
- `states`: `{claim_id: {state, where, marks}}`, frozen at check time (section 4)
- `counts`: section 4.7
- `loose_ends`: the open Items at check time (section 4.5)
- `ended`: `checked` (sources were fetched and checked) | `checked_offline` (stored text only; sources Loom never stored are listed) | `unchecked` (no check ran)
- `asks`: how many times the writer was asked to fix items (0 to 2)
- `digest`: hash over the run's records and cited text

### Item (derived by `proof.loose_ends(view)`; stored only inside `Report.loose_ends`)
`id, subject_id, kind, value, reason_code, text, next_move, fixable`

- `next_move`: `cite | requote | narrow_sentence | search_again | challenge | fetch | move_under_disagreement | record_gap | none`
- `fixable`: true when the writer can repair it without Loom (section 4.5)

### View (the one export record; built by `experience.build_view`)
`view_schema, run, report, claims, passages, sources, conflicts, loose_ends, layout, header_lines, left_out`

- `claims`: in report order, each `{id, text, span, kind, section, key, state, where, marks, evidence, opinions, shown_to_agent}`
- `passages`: `{alias: {text, context_before, context_after, source_alias, position, highlight}}`
- `sources`: `{alias: {title, authors, year, address, kind, extent, origin, route, fetched_at, existence, match, retraction, part_reasons}}`
- `conflicts`: `[{claim_ids, passage_aliases, raised_by}]`
- `layout`: `{blocks, valid, fallback_reason}`
- `header_lines`: the run-level lines of section 4.8
- Built only by assembling stored records. Nothing in it is computed by Experience or written by an agent except `layout.blocks`.

### Legacy, Removal (written by code; `04-records.md`)
`Legacy`: old content with no safe new home. `Removal`: a note that text was deleted.

## 3. Key-value store (Records)

Small values under the store lock: per-host fetch clocks, alias counters, the active run per project and session, stop state (draft hash at turn start, asks, hashes given up on), hook heartbeat. Not a record; not exported.

## 4. States and their wording

Proof owns this table and the function that applies it (`proof.state`, `proof.LABELS`). Every other component displays the result and computes nothing.

### 4.1 Evidence state: one per evidence row, by code (Check kind `quote_located`)

| `value` | `result` | Condition | Reader sees |
|---|---|---|---|
| `located` | pass | Words matched in stored text; `where` says which text | "Quote located" + the `where` line |
| `wording_differs` | fail | Not matched, and the closest passage shares at least 30% of the quote's five-word runs **[measured, threshold picked after seeing the data; to be re-tested on set D]** | "Wording differs" beside the closest passage, differences marked |
| `other_source` | fail | Matched only in a source the run holds other than the one cited (and not a version or linked copy of it) | "Located in a different source than the one cited" |
| `not_located` | fail | Not matched, no close passage, and every part searched is `full` | "Not located in the text retrieved" |
| `unknown_id` | fail | A cited alias does not resolve in this run | "Cites a passage ID that does not exist in this run" |
| `never_shown` | fail | The alias resolves, but no Event shows this run was given that passage | "Cites a passage this run was never given" |
| `could_not_check` | could_not_check | Any part searched is not `full`, or the fetch failed, or the quote is too short | "Could not check: <reason wording>" |

There is no "not found" verdict anywhere. `not_located` is neutral in tone (never red) because 1 of 153 and 3 of 130 true quotes still came back this way with complete text **[measured]**.

`where` (on `located`):

| `where` | Reader sees |
|---|---|
| `cited_source` | "in the cited source" |
| `other_version` | "in another version of the same work" (names it) |
| `linked_document` | "in a PDF linked from the cited page" (names it) |
| `harness_copy_only_fetch_failed` | "in what the agent was shown; Loom could not open the source itself" |
| `harness_copy_only` | "in the page as the agent's tool received it, not in Loom's own copy (pages change and differ by visitor)" |
| `by_id` | "passage cited by ID; the text was inserted by code" |

### 4.2 Claim state: one per claim, by code (`proof.state`)

| `state` | Condition | Reader sees |
|---|---|---|
| `no_evidence` | `from_source`, writer supplied no quote, no ID and no address | "No evidence given" |
| `source_only` | `from_source`, an address is cited but no words from it | "Cites a source, but not which words", with the closest passage |
| `pending` | Marked `[pending]` in a paper run | "Result pending". A stated gap, never asked about |
| the weakest of its evidence rows | `from_source` with evidence. Order, weakest first: `unknown_id`, `never_shown`, `not_located`, `other_source`, `wording_differs`, `could_not_check`, `located` | the row's wording |
| `conclusion` | Marked `[from ...]` and the references resolve | "Conclusion: drawn by the writer from these sentences", plus the weakest state among them |
| `conclusion_unresolved` | Marked as a conclusion, a reference does not resolve | "Conclusion with a missing reference" |
| `background` | Declared by the writer | "Background: the writer's own knowledge, not checked" |

A passage that Loom or a finder proposed afterwards never changes the state. It is shown under the claim as "Found afterwards by Loom, not cited by the writer" (Check kinds `nearest_passage` by code, `found_after` by model).

### 4.3 Reason codes for `could_not_check`

| Code | Reader sees |
|---|---|
| `blocked`, `bot_check` | "the site refused Loom" |
| `fetch_failed` | "the address did not load" |
| `robots` | "the site asks automated readers not to fetch this" |
| `offline` | "Loom was offline and holds no copy" |
| `image_only` | "page <n> has no readable text" |
| `low_text_with_image` | "page <n> may hold text inside an image" |
| `unreadable_pdf`, `encrypted_pdf` | "the PDF could not be read" |
| `unsupported_type` | "Loom cannot read this file type" |
| `truncated`, `time_limit` | "only part of the document was read" |
| `script_built` | "this page builds its text with scripts" |
| `short_page` | "the page returned almost no text" |
| `landing`, `linked_document_not_read` | "the paper is in a linked PDF Loom could not read" |
| `abstract_only` | "only the abstract was available" |
| `harness_copy` | "only the agent's tool copy exists, and it may be shortened" |
| `text_deleted`, `stored_text_changed` | "the stored text was deleted or changed" |
| `too_short` | "the quote is too short to search for" |
| `only_in_summary` | "the words appear only in a model-written summary" |
| `no_record_of_tools` | "no record of what the agent's tools returned" |
| `blocked_by_run_rule` | "this address was excluded for this run" |
| `review_budget_spent`, `reviewer_no_answer`, `no_reviewer` | "not reviewed: <budget spent | the reviewer gave no usable answer | no reviewer model was configured>" |

### 4.4 Other facts and opinions

Code (never change the claim state; shown as marks or panel lines):

| Kind | Subject | Values | Reader sees |
|---|---|---|---|
| `shown_to_agent` | evidence row | `shown` (the located words are in verbatim Event text of this run), `summary_only`, `snippet_only`, `not_shown`, `no_record` (capture off, or hooks never ran) | "Shown to the agent" / "The agent's tool gave it a model-written summary of this source, not its text" / "The agent saw only a search-result snippet of this source" / "Not in what the agent was shown" / "No record of what the agent was shown" |
| `value_recomputed` | evidence row | pass, fail with the file's value, `could_not_check` | "Matches the stored result file" / "Differs: the file gives X" / "Could not recompute". Agreement with the author's file, not proof the data are true |
| `removed_unresolved` | sentence of an earlier draft | listed when a sentence with an open loose end was deleted | "Removed without being resolved"; never blocks finishing |
| `numbers_in_passage` | claim | pass, or fail with the numbers | "Not in the passage: 37.1%" (never "wrong") |
| `single_source` | key claim | fail when neither two independent sources nor a primary record | "Single source" (with: "copies of one article on different sites may be counted twice", until the slice 6 trial of merging copies passes) |
| `disputed` | claim | fail while any passage in its evidence is one side of an open `disagreement` | "Sources disagree", both passages at equal weight |
| `dispute_placement` | claim | fail when a disputed claim is not under the "Sources disagree" heading | loose end only |
| `unanswered` | sub-question | fail, with what was tried | "Not answered" |
| `unchallenged` | key sub-question | fail until a challenge ran | loose end only |
| `branch_incomplete` | branch | fail for `partial` or `blocked` | "Partial" |
| `fit_weak` | claim | fail when it rests only on sources with fit `indirect` or `absent` | "Rests on indirect evidence (reviewer's opinion of the method)" |
| `layout_valid` | layout | pass, or fail with a reason | header line when the fallback was used |
| `nearest_passage` | claim | passage ids | "Closest passage by shared words. Nobody has reviewed this." |

Opinions (by model; always in a separate outlined box titled "Reviewer's opinion (<model>)", passage first, reasoning folded):

| Kind | Values | Reader sees |
|---|---|---|
| `support` | `supported`, `partly`, `not_supported_here`, `contradicted`, `unclear` (derived by code from `points`) | "covers the whole sentence" / "covers part; not covered: '<words>'" / "does not cover it" / "conflicts with it" / "unclear" |
| `follows` | `follows`, `partly`, `does_not_follow`, `unclear` | "follows from the cited sentences" / "adds a step they do not contain" |
| `found_after` | passage ids, `scope: shown | elsewhere` | "Found afterwards in what the agent was shown" / "... in a source the agent was not shown" |
| `disagreement` | `other_id`, and `passage_ids` holding one passage per side | raises `disputed` (below) |
| `primary_record` | source | "treated as a primary record (reviewer's opinion)" |
| `fit` | `direct`, `indirect`, `absent`, `cannot_assess` | method-fit line on the source |
| `code_match` | `match`, `mismatch`, `in_paper_only`, `in_code_only`, `ambiguous` | paper-against-code verdict, both passages shown |
| `review_note` | free text | adds a loose end; never certifies |

Person: kind `mark`, shown as "You marked this ...". A person's mark on a `disagreement` closes it.

**Conflicts, stated honestly.** Code cannot detect that two passages disagree. A `disagreement` is raised by a model (a researcher's notes, the challenge step, the reviewer's conflict look) or a person. From there code alone decides: every claim that cites either passage becomes `disputed` (this is how a disagreement noted between two findings in a researcher's notes reaches the sentences of the draft), those claims must sit under "Sources disagree", and the run cannot finish clean until then. The page shows both passages even when the writer cited only one side. The page may say "No conflicting passage found in N shown passages" only where a conflict look ran.

### 4.5 Loose ends

`proof.loose_ends(view)` is the only builder. It lists every claim whose state is not `located`, `conclusion`, `background` or `pending`, plus every current Check with `result` other than `pass` among the kinds of 4.4. The engine adds its facts by writing Checks, never by keeping a second list. `status`, the Stop rules and the page all read this one list.

`fixable` is true for: `no_evidence`, `source_only`, `wording_differs`, `other_source`, `not_located`, `unknown_id`, `never_shown`, `conclusion_unresolved`, `dispute_placement`, an invalid layout. It is false for every `could_not_check`, for opinions, and for research gaps (`unanswered`, `unchallenged`, `single_source`, `branch_incomplete`), which need more research, not a text fix. Only fixable items, or an unfinished run (`05-harnesses.md` 3.1 rule 4b), can make a harness ask again.

The four kinds of gap a reader must be able to tell apart: no evidence given (`no_evidence`); cited but never opened by the agent (`shown_to_agent: not_shown`, `summary_only` or `snippet_only`); opened and the words or the support are not there (`not_located`, `wording_differs`, opinion `not_supported_here`); could not check. Whether readers understand four labels is untested.

### 4.6 Migrated projects

An old claim the writing agent marked "supported" or "verified" becomes a Claim with `legacy: {old_status, old_by: "writing agent"}` and **no Check of any kind**. Reader sees: "Old project: the writing agent marked this supported. Not reviewed." It is not a reviewer's opinion, because no separate reviewer ever looked.

### 4.7 Counts and the headline

`Report.counts`: `{sentences, with_evidence, no_evidence, source_only, pending, conclusions, background, rows: {total, located, wording_differs, other_source, not_located, id_errors, could_not_check}, opinions: {reviewed, supported, partly, not_supported_here, contradicted, unclear} | null, shown: {shown, summary_only, snippet_only, not_shown, no_record}}`

The headline counts quotes and cited passages (evidence rows), not claims: "52 quotes and cited passages: 44 located, 2 with different wording, 1 not located in the text retrieved, 5 could not be checked. 9 sentences give no evidence." Opinions get a separate line, or "Support was not reviewed: no reviewer model was configured". No single score.

### 4.8 Run-level header lines (all by code)

"Question not confirmed" (`confirmed: false`); "Ran as one loop: <reason>" or "Split into N researchers"; "Partial: <gaps>"; "Web search was not available; scholarly indexes only"; "No record of what the agent was shown" or "Hooks have not run here"; "Checked against stored text only" (`ended: checked_offline`); "Not checked" (`ended: unchecked`); "The writer was asked twice to fix N items and did not" (`asks: 2` with fixable loose ends); "Layout fell back to the plain report: <reason>"; "Old project, made by an earlier version".

## 5. Stage names

`frame, plan, answer, audit, research, fit, write, review, check`, plus `outline` and `draft` in `paper` runs

| Kind | Order |
|---|---|
| `brief`, `literature_review` | frame → plan → answer → [audit → research]* → fit → write → review → check |
| `paper_vs_code` | frame → plan → research (two directions) → audit → write → review → check |
| `paper` | outline → you confirm → draft → check → review → [revise → check], at most twice. Starts from a brief, result files or an existing manuscript |
| `check_only` | check |

`guide(stage)` accepts these eleven names plus `paper-code`, and returns the text of the skill chosen for that stage. The layout is chosen in `write`. The ten skills keep their names; `skills-and-features.md` maps them to stages.

## 6. Operations

Defined once in `<name>/ops.py` (`05-harnesses.md`); every skin is generated from that table. Every operation is safe to repeat. `run_id=None` means the active run of the project and session; if there is none, `search`, `fetch`, `read` and `add_source` open an implicit `brief` run and `check` opens a `check_only` run, so aliases always have a run. `LoomMiddleware` opens one when an agent turn starts and passes its id explicitly, so concurrent agents in one process never share a run.

```python
# project
init(project=".", *, capture="ask", commit="none") -> ProjectInfo          # capture: "ask" | "on" | "off"; commit: "none" | "records"
consent(project=".", *, capture: bool) -> ProjectInfo                      # records the user's answer; asked once per project
doctor(project=".") -> DoctorReport

# research (owner: 1)
start(question, kind="brief", project=".", *, depth="auto", interview="auto", budget=None) -> Run
status(run_id=None, project=".", *, plan=None, draft=None, notes=None, layout=None,
       answers=None, confirmed=None) -> RunStatus                         # everything the agent has, as text; the person's answers too
guide(stage) -> GuideText                                                  # served by 5 from files owned by 1
research(question, model, kind="brief", project=".", *, depth="auto", budget=None, answers=None,
         split="auto", parallel=1, search=None, reviewer=None, on_event=None) -> Report
         # model may also be {"default": fn, "write": fn}
         # model, reviewer: Callable[[str], str]; search: Callable[[str, int], list[dict]]

# sources (owner: 2)
search(query, provider=None, limit=10, run_id=None) -> SearchResult
fetch(address, run_id=None, *, refresh=False, offline=False) -> FetchResult
read(source, start=None, find=None, limit=20, run_id=None) -> list[Passage]   # source: alias, id or address
add_source(text=None, path=None, title=None, run_id=None) -> Source

# proof (owner: 3)
check(markdown=None, path=None, run_id=None, project=".", *, offline=False,
      reviewer=None, depth="standard", budget=None) -> Report              # depth: "code" | "standard" | "full"
report(run_id=None, markdown=None, path=None, project=".", *, layout=None,
       reviewer=None, html=None) -> Report                                 # the finished report: check, store, lay out, render
review_tasks(run_id, limit=None) -> list[ReviewTask]
submit_review(task_id, output, model_info) -> Check                        # always by=model; no `by` argument exists
mark(subject_id, value, note=None) -> Check                                # by=person; CLI and local app only
note(run_id, text, about=None) -> Note                                     # by=person; CLI and local app only
amend(claim_id, evidence) -> Claim                                         # by=person; code rechecks it

# view and upkeep (owners: 6, 4)
export(run_id=None, path=None, mode="share", format="html") -> ExportSummary   # html | md | bib
serve(project=".", port=0, open_browser=True) -> str
demo(open_browser=True) -> Path
migrate(project=".") -> MigrationReport
purge(project=".", run_id=None) -> Summary
install(harness, project=".") -> Summary
import_trace(path, project=".") -> Summary

# adapters only, never shown to a model
record_event(**fields) -> Event
```

Return shapes:

- `ProjectInfo`: `{project, capture, commit, created, message}`
- `RunStatus`: `{run_id, stage, stages, branches, loose_ends, next: {instruction, guide}, ask_user, paths, may_finish, budget_used, partial, layout: {valid, errors}, capture, messages}`. `ask_user` carries a question the agent must put to the person, with how to record the answer: capture consent through `consent`, the interview answers and the deep-run confirmation through `status(answers=..., confirmed=...)`. `loose_ends` and the per-sentence list name each sentence by its `C<n>`. `may_finish` is true when no fixable loose end is open and the stop rule of `01-research.md` says stop.
- `SearchResult`: `{candidates: [Candidate], providers: [{name, state: ok | failed | rate_limited | off, reason}]}`
- `FetchResult`: `{source: Source (with alias), passages: [Passage (with alias)], linked: [Source]}`
- `ReviewTask`: `{task_id, kind: support | follows | find_evidence | conflict, prompt, schema}`. The prompt is complete, so a reviewer needs nothing else.
- `Report`, `Check`, `Source`, `Passage`, `Run`: section 2. In Python the Report object also has `.html()`, `.save(path)` and `.view()`, and displays as the page in a notebook.

Changes from the earlier plans: `propose_claims` is gone (Proof's parser makes Claims from the draft text); `judge(subject_id, result, reason)` is gone (`review_tasks` and `submit_review`, or a `reviewer` callable, replace it); `next_steps` and `submit` are gone (`status` with text replaces them).

Which skin shows what:

| Operation | Python | CLI | MCP tool | LangChain |
|---|---|---|---|---|
| `start`, `status`, `guide` | yes | yes | yes | as tools |
| `search`, `fetch`, `read`, `add_source` | yes | yes | yes | as tools |
| `check`, `report` | yes | yes | yes (`reviewer` only from server start-up) | middleware, check node, tools |
| `research` | yes | `<name> "question" --model` | no | yes |
| `review_tasks`, `submit_review` | yes | yes | no | no (pass `reviewer=`) |
| `mark`, `note`, `amend` | yes | yes | no | no |
| `init`, `consent`, `doctor`, `export`, `serve`, `demo`, `migrate`, `purge`, `install`, `import_trace` | yes | yes | no | no |
| `record_event` | adapters | `<name> hook <harness>` | no | middleware, callback |

`review_tasks` and `submit_review` are not MCP tools because the writing model must not review itself in its own context.

Errors: one `LoomError(code, message, retryable)`. Codes: `not_initialised`, `unknown_id`, `invalid_input` (names the field or line), `blocked_address`, `fetch_failed`, `rate_limited`, `offline`, `schema_newer`, `locked`, `missing_extra` (MCP and LangChain extras only), `missing_provider`, `unsupported_type`, `nothing_to_check`, `not_ready`. Components raise their own exceptions inside; `ops.py` maps them (Records: `NotAProject` → `not_initialised`, `SchemaTooNew` → `schema_newer`, `Busy` → `locked`, `InvalidRecord` → `invalid_input`, `UnknownReference` and `UnknownRecord` → `unknown_id`; Experience: `ReportNotReady` → `not_ready`). A failed fetch is not an error for callers that check: it returns a Source whose parts are `none`.

## 7. Layout

The agent writes it (file at `paths.layout`, or the `layout` argument of `status` and `report`); Records stores it as a model proposal; `experience.layout.validate(layout, report)` checks it; the result is a `layout_valid` Check. `status(layout=...)` returns the errors so the agent can fix them; after two invalid tries, or with no layout, the page uses the fallback `[{"block": "report", "rest": true}]`.

Blocks in the first release:

```json
{"block": "report", "sections": ["Answer"], "rest": false}
{"block": "comparison_table", "title": "...", "columns": ["...", "..."],
 "rows": [{"label": "...", "cells": [["C7"], ["C12", "C13"]]}]}
```

Rules, all checked by code:
0. `for_markdown_sha256` matches the report being rendered. A layout written for an earlier draft is invalid, because `C<n>` numbers shift when sentences are added.
1. Every `C<n>` exists in the report, and every claim appears in at least one block (`"rest": true` takes all claims not placed elsewhere).
2. A disputed claim and a claim citing the other side, where the report has one, appear in the same block (in a table: the same row).
2b. **Slice 6 trial:** a cell may be `{"claim": "C7", "show": "0.073 standard deviations"}`. `show` must be an exact run of words from that claim; a click opens the full sentence. Kept only if readers are faster, make no more errors, and no clip misleads (it can lose "no" or "only").
3. Titles, column names and row labels are plain text written by the agent, shown as layout text with no state. Cell content is claim text taken from the report; an agent cannot write passage text, a state or a mark.
4. The loose-ends list, the state marks and click-to-passage are added by code in every layout and cannot be removed.

`timeline`, `evidence_map` and `paper_vs_code` blocks are not built until the layout trial (`build-order.md`, slice 6) passes on report and table.
