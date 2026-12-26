# Decisions

What was in conflict between the six plans, what was chosen and why, and which file changed. Then what is measured and what is a guess, what would change course, the decisions only the owner can make, and two end-to-end traces.

`records.md` is the authority for names. Where a plan and `records.md` differ, `records.md` is right and the plan has a bug.

## 1. Conflicts settled

| # | Conflict | Choice | Why | Changed |
|---|---|---|---|---|
| C1 | 03 kept a "not found" verdict (`fail: absent`, "Words not found") | No such verdict. A miss is `wording_differs` beside the closest passage, or the neutral `not_located` ("Not located in the text retrieved"), and only where every part searched is `full`. Any fetch failure is `could_not_check` | The trial still missed 1 of 153 and 3 of 130 true quotes with complete text, and 7 of 9 landing-page quotes | 03 (3.2, 3.5, 9), records 4.1 |
| C2 | Counts of claims against counts of quotes | Headline counts evidence rows (quotes and cited passages) located. Sentences with no evidence are counted separately | Trial recommendation; a claim can carry several quotes | records 4.7, 03, 06 |
| C3 | 06 merged four gap types into "No passage"; "Passage found" could read as verified | 06 displays the states of records 4.2 and decides only how each looks. Four gaps keep four labels. The word is "located"; no ticks, no "verified" | People evidence I.6 and the "avoid" list. Whether readers understand four labels is untested | 06 (marks table), records 4 |
| C4 | Who computes a claim's state: 03 (labels) and 06 (view table) both did | Proof, in one function (`proof.state`); frozen in `Report.states`. Experience assembles the View and computes nothing | One owner; the owner's rule that code alone decides states | 03, 06, records 2 |
| C5 | Two lists of open items: 01's audit list, 03's `fixes()` and gaps, 06's "needs a look" | One list, `proof.loose_ends(view)`. The engine adds its facts as code Checks. `fixes()` is gone; `fixable` is a field on each Item | No duplication, and no component calls upward | 01 (audit.py), 03, 05 (Stop rule 4), records 4.5 |
| C6 | 05 dropped `judge`, leaving reviewer opinions no path; signatures too thin | `review_tasks` and `submit_review` are operations (Python, CLI); `reviewer=` callable; `--reviewer` on CLI and MCP start-up. Not MCP tools, so a writer cannot review itself. Full signatures in records 6. `propose_claims` removed: the parser makes Claims | Every skin needs a path; fewer tools to skip | 05 (2), 03 (3.6), records 6 |
| C7 | PDF: 02 always available with pinned pypdf; 05 and 06 an optional extra and "no dependencies" | Always available: one required pure-Python dependency, pinned copy in the plugin, lazy import | 29% of true trial quotes sat in PDFs and landing pages only work through PDFs; as an extra, a third of checks become "could not check" for plugin-only users | 05 (3.2), 06 (packaging), 02 (3.4) |
| C8 | Stage names: 01's nine against 05's old skill names | `frame, plan, answer, audit, research, fit, write, review, check` | The engine owns stages; 05 only serves the files | 05 (MCP text), records 5 |
| C9 | `status` could not take text in 05 | `status(plan, draft, notes, layout, answers, confirmed)` | Hosts without a file system; and the traces showed the person's answers had no route | 05, 01, records 6 |
| C10 | 04 migrated old "supported" as a reviewer's opinion with `pass` | Unreviewed legacy: kept in `Claim.legacy`, no Check of any kind, worded as the writing agent's own mark | No separate reviewer ever looked; calling it an opinion would launder a self-report | 04 (8, 10), records 4.6 |
| C11 | 16-hex passage and source ids are too long to cite | Per-run aliases `P12`, `S3` in an Alias record; claims as `C7` by position. Stored records keep full ids | Agents copy short tokens more reliably; the id stays derivable by code | 02, 03, 04, records 2 |
| C12 | Proof needs two prompt templates; 01 said it owns prompts | Each component owns the prompts for the model calls it makes. Proof owns `support_review` and `find_evidence`; the engine owns stage guides and its loop prompt. One generated manifest lists every prompt with its hash | Ownership follows the caller; one manifest keeps versions traceable | 03 (3.4), 01 (stage guides) |
| C13 | Plugin `bin/` launcher (05) is reported to block install in claude.ai and Cowork | No `bin/`. Hooks call the entry file by plugin path, as today's `hooks.json` does. Skills get the command from a SessionStart line, else `uvx <name>` | The design does not need `bin/`. The report is unverified, and so is the replacement path | 05 (3.2), 06 |
| C14 | 06: a run turns recording on by itself; today's rule: only after `init` | Ask once per project. Run records are written because the user asked for the run; capture of the harness's own tools waits for a stored yes | Capture includes Read, Grep and Bash output. One question costs little; silence costs trust | 05 (3.6), 04 (consent field), 06 |
| C15 | `search` returned `list[Source]` in 05 | Candidates plus provider status. A Candidate lives in its search Event and is never evidence | 02's rule: a snippet is not a passage | 05, 01 (branch contract), records 2 |
| C16 | Matching rules split between 02 and 03, and both used `audit.plain` | Sources stores one faithful text plus structure. Every equivalence rule is in Proof's matcher. Citation markers are skippable on the source side only. `audit.plain`, `lower`, `locate` are retired | The trial's only accepted altered quote came from stripping markers on both sides; `audit.plain` missed 28 of 95 | 03 (3.2, 5), 02 (3.3) |
| C17 | Search order on a miss: 03 had versions only; 02 asked for linked copies first | harness copy, Loom's copy, linked PDFs, other versions, other sources | Landing pages were the trial's worst hole | 03 (3.2) |
| C18 | Fresh requests for fields across all six plans | One list in records 2. Dropped: `Branch.parent_id` (no nesting), `Claim.passage_ids` (derived), `Source.exists/retracted/reason` (replaced), "found after" as a writer route (now a separate Check) | One definition | records 2, all plans' last sections |
| C19 | The owner's view decision had no record or owner | `Layout` (written by the agent, stored as a proposal), validated by `experience.layout.validate`, result stored as a `layout_valid` Check, fallback to the plain report. `View` is the one export record. Two blocks to start: `report`, `comparison_table` | The owner's 2026-12-26 decision | records 2 and 7, 06, 01 (write stage) |
| C20 | Command and package names: `loom`, `rloom`, `loom-capture`, `research-loom`, `research_loom` | One placeholder, `<name>` (`<NAME>_` for environment variables) | The name is the owner's | all |
| C21 | 05's "ended unchecked" against 01's "partial" and 06's wording | `Report.ended` (`checked`, `checked_offline`, `unchecked`) says what kind of check ran; `Report.asks` says whether the writer was asked and did not fix; `Run.partial` says research stopped early | Three different facts had one name | 05, records 2 |
| C22 | 03's first layer relied on a `submit` call that 01 v2 removed | `status` re-reads the text and reports unknown aliases by line | 01 v2 has no submit | 03 (3.1) |
| C23 | 06 asked Records for read calls that 04 does not have (`list_runs`, `get_passages`, ...) | 06 uses 04's names; 04 adds `passages`, `storage_summary`, `events(source_key=)` | One read interface | 04, 06 |
| C24 | "Conflicts are decided by code alone" (the coordinator's note of the owner's decision, not the owner's words; the owner asked for a deterministic backend that knows what to show) against what code can do | A disagreement is raised by a model or person. Code decides everything after: which claims are disputed, where they must sit, that the run is not clean | Code cannot read meaning. Saying otherwise would be false | records 4.4, 01, 03 |
| C25 | `Check.result` names (`pass`, `fail`) invite showing a miss as wrong | Kept as a sorting key that is never displayed; wording comes only from the tables | Least change to stored data; the display rule is what matters | records 2 |
| C26 | Research test came after splitting in 01 | Step 1 for arms 1, 2 and 4 runs right after the loop and challenge exist (slice 7); splitting, fit and review are tested later as added arms | The question "does the loop help at all" should be answered before more is built on it | 01 (8), build-order |
| C27 | The app came last (slice 12); the owner asked for a UI people work in | Its four main screens move to slice 5; the rest stay in slice 12 | A stated goal should not be the last thing built, and slice 5 already adds the read calls it needs | build-order, 06 (8) |
| C28 | The joined plan folded ten skills into stage files, dropped swapping, several goals and paper runs, and left out experiment workflows without saying so | All restored or placed in `skills-and-features.md`; experiments become steps 13 and 14 | The owner asked where they had gone. Losing working behaviour silently is a defect | 01, records, build-order, README |
| C29 | Sixteen similar projects read after the plan was joined (`comparison.md`) | Their findings are edited into the files above. Where C-rows disagree with `comparison.md`, the later file wins | The plan had gaps working code had already met | all |
| C30 | Slice 2 as planned checked offline between rounds; an agent that quotes from a page Loom has not opened would then see only "could not check" | `status` opens the cited sources online and reuses what the run already fetched. The end-of-turn hook stays offline and is never counted as a round | The list between rounds has to be true to be useful | 01 (audit), 05 (hooks) |
| C31 | Honest caveats ("I found no trial") counted as sentences without evidence, and agents deleted them to shorten the list | `[limit]` declares a stated gap and is shown neutrally. `[from Q1]` names a whole section, so it stays right when sentences are added. Open sentences that disappear are named on the page | Seen in the first two real runs | 03 (kinds), stage files |
| C32 | 05 kept a snapshot at each prompt to see whether a draft changed | The hook compares the draft with the last report | One less hook, same answer | 05 (hooks) |
| C33 | The slash command only named the skill, and a small model answered from search snippets instead | The command itself says to start the run first | Seen in one of twenty runs | 05 (commands) |

## 2. What is measured, what is a guess

**Measured by our own trials** (small, one machine, one day unless said):
- The quote matcher: 283 true quotes, 283 altered, 59 invented, 124 addresses, mostly English, quotes not written by agents. Repaired rules: 134 of 153 and 125 of 130 located; 1 and 3 missed; 1 of 342 altered accepted. Per-rule ablation. pypdf equals pdfium. 12 of 121 addresses refused the machine.
- Per-page completeness does not make PDFs uncheckable: 854 pages in 38 PDFs, none under 20 characters. Born-digital PDFs only.
- Landing pages: 7 of 9 linked-PDF quotes missed; 4 of those 7 pages declare a PDF address.
- Citing: 24 runs, one vendor. One prompt sentence got footnotes in 6 of 6 runs. Aliases 22/24 against footnotes 18/24 fully supported, with the agent's own reader removed.
- Storage: 2,000 records from 8 processes, none lost; query timings on synthetic projects; union merge in git; migration of four fixtures (with the earlier mapping).
- Harness mechanisms, one run each: Claude Code Stop hook asks and the model fixes; LangChain `after_agent` jump and LangGraph check node with scripted models; Codex hooks with a scripted model; one MCP tool called unprompted once.
- Capture benchmark: 30 runs; the small model never opened 64 of 71 cited links.

**From papers, not reproduced by us:** one loop matching several researchers (one preprint, short answers); reviewer error rates; the people studies behind the page rules.

**Guesses, each with the slice that replaces it:**

| Guess | Where | Replaced in |
|---|---|---|
| New Stop rules work on real models | 05 3.1 | slice 3 |
| 15 tool calls per branch as the split floor; default budgets per depth | 01 scale | slice 5 (step 0), before slice 10 |
| Method-fit labels are reliable and useful | 01 fit | slice 9 |
| Agents choose good, valid layouts | 06 | slice 6 |
| Agents relay the consent question | 05 3.6 | slice 2 |
| Agents keep `Answer` and sub-question headings | 01 | slice 2 |
| 30% overlap separates altered from absent | 03 3.2 | slice 3 (set D) |
| Three-word minimum quote; ellipsis gap | 03 3.2 | slice 3 |
| Marker rule on the source side only removes the accepted twin | 03 3.2 | slice 1 |
| PDF page thresholds; passage sizes | 02 3.1, 3.10 | slices 1, 4 |
| Landing tier 3; OpenAlex, Unpaywall, Crossref as version sources | 02 | slice 3 |
| Reviewer bars (20 / 20 / 15 / 95) and the evidence loop's recovery | 03 7 | slice 8 |
| Text-action loop on small models; compaction by code | 01 loop | slice 4 |
| Plugin reaches its CLI without `bin/`; `bin/` blocks install elsewhere | 05 3.2 | slice 2 |
| 80% word overlap keeps a claim's id across drafts | records 2 | slice 2 |
| Readers understand four gap labels; the page helps people catch errors | 06 | card sort in slice 5; page test in slice 12 |
| Subagent Events can be tagged with their branch | 01 | slice 10 |
| Windows locking; flock on network mounts | 04 | slice 12 |

Nothing in the design has been tested on text that is not mostly English.

## 3. What would change course

| If | Then |
|---|---|
| An altered quote is still accepted after one repair (slice 1) | Drop the marker rule; accept more `could_not_check` |
| More than a quarter of true quotes on set D are not located or not checkable from a home network (slice 3) | Stop claiming independent re-checking; say "located in what the agent was shown" |
| Under 40% of key sentences carry evidence in Claude Code (slice 2) | Make aliases and Loom's reader the default route |
| Stop rules fail on real models (slice 3) | Check and write the Report; never ask again |
| Loop is not ahead of a bare agent at equal cost (slice 7, then all 129 tasks) | Ship Proof plus a thin prompt; say "better proven, not better"; skip splitting except paper-against-code |
| Loop trails the other research agent | Copy the difference before adding anything |
| Split does not beat one loop (slice 10) | Remove splitting from briefs |
| Reviewer fails its bars on every model, or people confirm under half the recoveries (slice 8) | Opinions opt-in and labelled unmeasured; ship code checks only |
| Agents' layouts are invalid or no clearer (slice 6) | Remove the agent's choice; code places a table where a disagreement exists |
| Under three of five first users reach a passage in two minutes (slice 5) | Redo the first minute before building more |
| Two people cannot agree on method fit (slice 9) | Cut fit to a free-text note |
| File store exceeds 100 ms on U2 or U3, or loses a record on a cloud file system | Bring the index, or SQLite, forward |

## 4. Decisions only the owner can make

1. **The name.** Recommendation: keep "Research Loom", publish and run as `research-loom`, short command `rloom`. `loom` is taken on PyPI and npm. `sentenceproof` is the only candidate that was free everywhere checked. Trademark registers and organisation names were not checked.
2. **Recording default.** Recommendation: ask once per project (C14). The alternatives are recording without asking (fewer steps, records Bash and file output unannounced) and requiring `init` first (today's rule; one more step before the first report).
3. **Whether to run the one-day demand test, and where to post.** Recommendation: run it after slice 5, with the gallery and demo. Nothing is posted or registered without the owner. The go and rethink lines (5 strangers; fewer than 2) are judgement and should be fixed before posting.
4. **Who labels `proof-200` and the fit sample.** Two people, about a working day each for `proof-200` (a guess). Recommendation: the owner and one person from the first-user group. Without labels, reviewer opinions stay hidden behind a click.
5. **Contact email and outside services.** Recommendation: never sent by default; Unpaywall stays off until the owner or user sets an address with a command that prints who receives it.
6. **Whether third-party code (claimcite) may be executed in a sandbox for the identity bake-off.** Recommendation: yes. If no, only the borrowed-module and own-code arms run.
7. **Budget for the research test.** Slice 7 is 40 tasks × 3 arms at two budget levels (240 reports) plus scoring; the cost is unknown until step 0 measures it. The owner sets the ceiling after step 0.
8. **Are replication and experiments part of Loom?** Recommendation: yes, but after launch (steps 13 and 14).
9. **Confirm the question before every search?** Recommendation: only for deep runs, with a project setting to always confirm. Today's skills always confirm.

Defaults taken without asking (say so if any is wrong): PDF reading always present with a vendored pypdf; `robots.txt` honoured; User-Agent is name and version only; no built-in web search provider; records not committed to git; page text kept until pruned; no hosted service; `paper_vs_code` does not run the code; "weaker model" is a project setting; conflict look on key sentences only; unmeasured opinions hidden behind a click; Stop hook on only where a run was started; no telemetry.

## 5. Two traces through the final text

### (a) Claude Code, deep question, landing page, conflict, comparison table

1. The user types the research command. The skill gets the CLI command from the SessionStart line (05 3.2) and calls `start` (records 6). The store is created; `capture` is `unasked`, so `RunStatus.ask_user` carries the consent question (05 3.6). The agent asks; `consent --capture yes` stores it.
2. `frame`, `plan`: `scale.py` picks `deep` at five or more sub-questions. The agent shows them and relays the confirmation with `status(confirmed=True)` (01 interview). Unconfirmed runs carry "Question not confirmed".
3. The split rule (01 scale) allows up to four fresh-context researchers if budget ÷ branches clears the floor; otherwise "Ran as one loop". Researchers read with the harness's tools; the hook writes Events (05 3.4). Findings go to `notes/<branch>.md` with footnotes; `status` parses them as Claims with `branch_id` (records 2).
4. One researcher quotes a paper but cites its landing page. At the end of the turn, Stop rule 3 runs the offline check: the only text held is the harness copy, a `partial` part, so the row is `could_not_check` and nobody is asked (05 3.1 rule 4). At `report`, Proof follows its search order (03 3.2): harness copy, Loom's fetch of the landing page (`partial: landing`), then `copies("linked")`. Sources followed the page's declared PDF (02 3.2); the words are on page 4; the row is `located`, `where: linked_document`: "Quote located in a PDF linked from the cited page". If the PDF cannot be read: `could_not_check: linked_document_not_read`.
5. Two researchers' notes list a contradiction. `status` stores a `disagreement` Check (by model) naming one passage per side (records 4.4). Code marks every claim citing either passage `disputed`; the `challenge` step runs against the leading answer (01 challenge); `dispute_placement` stays open until those sentences sit under "Sources disagree".
6. `write`: `status` returns each sentence with its `C<n>`. The agent writes `layout.json` with a `comparison_table` whose row holds both disputed claims; `status(layout=...)` returns validator errors until it passes, or the fallback applies after two tries (records 7).
7. `report`: full check, optional reviewer through the reviewer subagent (03 3.6), final Report, View, page. If the agent never calls `report`, Stop rule 8 writes the Report from the offline check, headed "Checked against stored text only".

Gaps this trace found, now fixed in the text:
- Nothing recorded the deep-run confirmation or interview answers: `status` gained `answers` and `confirmed`.
- The split rule used a run budget that no operation accepted: `budget` on `start` and `research`.
- The agent could not know claim ids to put in a layout: `C<n>` returned by `status` and `check`, and a hash on the layout so a layout for an earlier draft is rejected.
- A disagreement between two findings in notes had no way to reach the draft's sentences: disagreements name passages, and `disputed` follows the passages.
- A harness reader that returns a model summary made "shown to the agent" misleading: `summary_only`.
- The harness-copy step was scheduled after the first brief, leaving the end-of-turn check with no text: moved to slice 2.

Still weak in this trace: the consent question, the confirmation and the headings all pass through the agent; if it drops them the run is honest about it but poorer. Branch tagging of subagent Events is untested.

### (b) LangChain app, no shell, own search tool, model never calls Loom

1. The developer adds `LoomMiddleware(project=...)` to `create_agent` (05 2.4). That line is the consent. With no project the store goes to a temporary folder (04 section 4).
2. `before_agent` opens an implicit run and keeps its id in agent state. `cite_prompt` adds Proof's one cite-format sentence to the system prompt. The model is asked to call nothing.
3. The model calls the app's search tool. `wrap_tool_call` writes an Event; by default the result links become Candidates and the text is not evidence. If the tool returns whole pages, the developer says so with `describe`, and they count as harness copies.
4. The model answers. `after_agent` sets `is_final_output`; Stop rule 1c treats the message as a report because a source Event exists, even with no citations. `check` fetches the cited addresses itself inside a deadline. Rows are `located` in Loom's own copy, or `could_not_check` where Loom cannot reach the source; `shown_to_agent` says `snippet_only`.
5. Fixable loose ends (say, `no_evidence` on six sentences) go back to the model, at most twice (`can_jump_to`). What remains bare stays "No evidence given", with the closest passage by shared words beneath it, reviewed by nobody.
6. The final Report is written; no layout, so the plain report; no reviewer unless `reviewer=` was passed, so the header says support was not reviewed. The app takes `middleware.last_report().html()` and serves it.

Gaps this trace found, now fixed in the text:
- No run existed if the model never called `start`: the middleware opens one, and keeps the id per agent so concurrent requests do not share it.
- A final answer with no citations was not a report under the three-cited-sentences rule: rule 1c.
- Nothing told the model how to cite: `cite_prompt`.
- Search snippets had no honest status: never evidence, `snippet_only`, and `describe` for tools that return full text.
- The app had no way to get the page without a file or a shell: `last_report()`, `.html()`.
- `research` could not take the app's search function: `search=`.
- No store location without a project folder: temporary-folder fallback.

Honest limit of this trace: with the middleware alone Loom proves and asks for fixes; it does not research. The research loop on this host is `<name>.langchain.research(question, model, search=...)`, where Loom drives the model. Both the model-call hook for `cite_prompt` and the whole flow with a real model are untested; slice 4 has the bar.

## 6. Name and state check

The final folder was searched for the names and states the decisions above retire: `rloom`, `loom <op>`, `loom_<tool>`, `research_loom`, `RLOOM_`, `LOOM_`, "not found", "Passage found", "No passage", "Words found", "ended unchecked", "needs a look", "audit list", `fixes()`, `propose_claims`, `judge`, `page_schema`, the old stage names, `list[Source]` from search, `bin/loom`.

What remains, on purpose: the old terms inside this file's conflict table and in sentences that say they are retired (`records.md` sections 0 and 6, `03-proof.md` sections 1 and 9, `01-research.md` change table); "not found" where a plan reports what the trial's old checker did; the candidate names in the naming section of `06-experience.md` and in owner decision 1; existing repo paths (`src/loom_capture/`, `skills/research-loom/`, `.research-loom/`); `loom_fetch` and `loom_tool` as stored values of `origin`, which are data, not the command name.

Not checked by this pass: that every sentence in the six plans agrees with `records.md` in meaning. The plans were edited by replacement and by rewriting the sections that conflicted; untouched paragraphs were read once, not line by line against the tables.
