# Component 6: Experience

Integrated version. Records, fields, states and their wording, the View record, the layout blocks and operation signatures are defined in `records.md` and not repeated here; settled conflicts are in `decisions.md`; the build sequence is `build-order.md`. `<name>` is the one name placeholder; the naming section below is the evidence for the owner's choice.

Read for this plan: README.md, install.py, pyproject.toml, plugin manifests, hooks/hooks.json, src/loom_capture/{page.html,page.py,cli.py,audit.py labels}, docs/source-check.png, another open-source research agent's package (README, install scripts, preview skill), gb369rtl/deep-research and citefact READMEs, the fresh design. Web checks on 2026-12-26: github.com/assafelovic/gpt-researcher, PyPI, npm, GitHub repository search, rdap.org. I could not read other repositories' star counts through the API in this session.

## 1. Job

Experience turns Records into what a person sees and passes on: the first minute, the report page, the local app, the package, the demo and the name. It refuses to decide any result: it never computes a state, never re-checks a quote, never lets an agent's layout change a state or a passage, and never shows a model's opinion in the same form as a code result.

### Who the first user is

A person who already has a coding agent or a LangChain agent do research that goes out under their own name: research engineers, graduate students, analysts. They have been caught once by a citation that did not say what the report said. They are not someone looking for a new chat product.

### The one moment

They click a sentence in their own report and the paragraph it cites appears beside it with the located words marked, and two sentences further down the page says plainly "No evidence given" or "Wording differs" beside the closest passage. The thing they send to a colleague is that page, as one file. Everything in this plan serves getting a stranger to that click within a minute.

## 2. Public interface

Python, in `<name>.experience`. The operations `export`, `serve` and `demo` have their signatures in `records.md` section 6. Inside the package:

- `build_view(run_id, store) -> View`. Assembles the one export record (`view_schema: 1`) used by the page, the app and the shared file. It reads Records and the frozen `Report.states`; it computes nothing. Errors: `RunNotFound`, `ReportNotReady` (carries the stages finished so far).
- `layout.validate(layout, report) -> LayoutResult`. Pure code; the rules of `records.md` section 7. The result is stored as a `layout_valid` Check, so every reader uses the same answer.
- `layout.BLOCKS`. The blocks that exist: `report` and `comparison_table` in the first release.
- `render(view, mode="share") -> str`. One self-contained HTML document. `mode` is `share` or `local`.

Command words: `<name> demo`, `<name> open [run]`, `<name> ui`, `<name> export [run] -o file.html`, `<name> doctor`.

## 3. How it works inside

### Fixed backend, flexible view (the owner's 2026-12-26 decision)

Every research kind produces the same records and the same View. What varies is the layout, a small record the agent writes in the `write` stage, choosing blocks and referring to claims by id.

- **Who writes it:** the agent, as `layout.json` at the path `status` hands out or as the `layout` argument of `status` and `report`.
- **Who validates it:** `layout.validate`, called by `status` (so the agent hears the errors and can fix them) and again by `report`.
- **Fallback:** no layout, or one still invalid after two tries, renders as the plain report, with a header line saying so.
- **Same in every layout, added by code:** click a claim to see its passage; the state marks; the loose-ends list; the headline counts. A layout cannot hide a claim: every claim must appear in some block.
- **What the agent may write:** block choice and order, titles, column names and row labels. Never a state, a mark or passage text.
- **The look of the `report` block** is the proposed mockup's thread view (`mockup.png`): report on the left, sources on the right, one coloured line from each sentence to its source. A gap is a loose thread that ends in the margin; a disagreement draws two threads from one sentence. On a phone there are no threads: the passage opens in a sheet. Threads repeat what the text labels already say, so nothing depends on colour or on seeing the lines. Untested with readers.
- **Threads** between claims and sources are drawn for all claims only in small reports (under about 20 sources **[guess]**); otherwise only for the selected claim.
- **Begins with two blocks.** `report` is today's page. `comparison_table` puts claims in cells: one row per thing compared, one column per source or option; a disputed claim and its counterpart must share a row, so a disagreement is seen side by side at equal weight. `timeline`, `evidence_map` and a `paper_vs_code` block wait for the trial.
- **Untested:** whether agents choose a good layout, or a valid one. The trial (`build-order.md`, slice 6) runs three research types on two models before anything beyond these two blocks is built. If agents mostly produce invalid or unhelpful layouts, the agent's choice is dropped and code places a comparison table wherever a disagreement exists.

### Marks and panels

`experience/view.py` builds the View. The state of each claim comes from `Report.states`, decided by Proof; the wording comes from `proof.LABELS` (`records.md` section 4). This plan owns only how each state looks:

| State (records.md 4.2) | Mark in text | Side panel |
|---|---|---|
| `located` | solid underline | the passage with the located words bold, the `where` line, source title, fetched time, link that opens the original at those words (text-fragment link; browser support to verify) |
| `wording_differs` | dashed underline, label "Wording differs" | the closest passage with the differing words marked on both sides |
| `not_located`, `other_source` | dashed underline, neutral tone, label as worded | what was searched: which copies, how complete each was; for `other_source`, the source where the words are |
| `no_evidence` | wavy underline, label "No evidence given" | "The writer cited nothing for this sentence", then any passage found afterwards, labelled as such |
| `source_only` | dashed underline, label "Cites a source, but not which words" | the source, and the closest passage in it |
| `unknown_id`, `never_shown` | wavy underline, label as worded | the alias as written |
| `could_not_check` | dotted underline, neutral grey, never red | the reason wording, and which part of which source |
| `conclusion`, `conclusion_unresolved` | double underline, label "Conclusion" | "The writer drew this from these sentences", listing them; clicking jumps to each; shows the weakest state among them |
| `background` | no underline, small label "Background" | "The writer's own knowledge, not checked"; counted in the footer |

Marks that sit beside any state: "Sources disagree" (a paired icon on both sentences; panel shows both passages side by side, each with its source, and who raised the disagreement); "Single source"; "Not in the passage: <number>"; "Retracted source" (a badge on every sentence citing it and a line in the header; when retraction was not looked up the panel says "Retraction not checked"); "Not in what the agent was shown". A reviewer's opinion never changes a mark: it is a separate outlined box under the passage, titled "Reviewer's opinion (<model>)", reasoning folded, with the scorecard line.

No state is called "verified", no located quote gets a green tick, and nothing on the page is a single score. The four kinds of gap keep four different labels (`records.md` 4.5).

The headline is `Report.counts` in words (`records.md` 4.7): quotes and cited passages located, not claims. Model opinions get their own line below. "7 of 9 links never opened" stays available as a source strip when capture Events exist, but is no longer the default headline, because it depends on the model (64 of 71 for the small model, 0 of 60 for the largest). The loose-ends list leads the page: conflicts and gaps in key sentences first.

`experience/page.html` and `page.py` are today's files, extended. The page renders the View through the validated layout. Kept: one file, no network (the `default-src 'none'` policy), light and dark, sticky panel on desktop, bottom sheet under 860px, 44px targets, focus ring, reduced motion, "Show problems only", "Copy summary". Added for phone: the source strip collapses to one summary row. Added for accessibility: every state has a text label and an underline style, never colour alone; each mark's accessible name ends with its state; closing the sheet returns focus to the sentence (missing today); a "next problem" key; a print style that turns passages into numbered endnotes; a no-script fallback that shows the report with endnotes.

`experience/app.py` and `app.html`: a server from the standard library on 127.0.0.1, random port, one-time token in the address. It writes only as a person: note, mark, amend, export, purge. No build step, no Node. It serves the View as JSON and uses the same rendering script as the page, so there is one renderer.

Screens, and the Records read calls each uses (`04-records.md` section 3; no others exist):

1. **Runs.** List of runs with question, kind, date, state, counts. `store.runs()`.
2. **Run in progress.** The working draft fills the page, labelled "Draft, still being checked", its sentences gaining marks as sources arrive. Progress is one line that opens into questions and sources, with a plain-words activity line made by code from Events. A box takes a note for the agent and shows "waiting for the agent" until it is delivered. The screen is a pure function of stored records, so reload, replay and the demo are one path. `store.view(run_id)`, then `store.changes(cursor)` polled every 2 s.
3. **Report.** The page above, live. `build_view`, which uses `store.view` and `store.passages(ids, context=300)`.
4. **Source.** Everything stored for one source: text, passages used, every sentence that cites it, what the agent was shown. `store.get`, `store.text`, `store.events(source_key=...)`.
5. **Check a report.** Paste or drop markdown; makes a `check_only` run through the `check` operation. Code checks need no model.
6. **Share.** A preview of exactly what the file will contain, with the left-out list, then `export`.
7. **Stored data.** What is on disk per run, sizes, purge. `store.storage_summary()`, the `purge` operation.

Starting a research run from the app: shown only when component 5 has a model function configured. Otherwise the screen shows the one line to paste into the user's harness. The app never holds a model key itself.

Local or hosted: local only. The only hosted thing is a static gallery of recorded reports on a pages site. No accounts, no upload service, no server of ours fetching for strangers (100 of 344 cloud fetches failed, and it would hold other people's reports).

Look: rules, type and space. No cards around ordinary content; a raised surface means selected. A reviewer's opinion never underlines text. The current mockup breaks that last rule and is to be redrawn.

`experience/export.py` builds the shared file, and exports Markdown and BibTeX with numbered source notes and the open gaps listed at the end. `experience/demo/` holds one real recorded run and its rendered page, labelled with model, date and tool version.

### The first minute

**Claude Code** (3 lines typed, no shell):
```
/plugin marketplace add <owner>/<repo>
/plugin install <name>@<name>
/<name>:research does retrieval beat long context for code search?
```
The plugin runs Loom's Python from its own folder (its one dependency, pypdf, is carried inside it), so no `pip install` and no separate `init`. Starting a run creates the project store and says so in one line. The first run in a project asks once whether to record what the agent's tools return (`05-harnesses.md` 3.6); the answer is remembered. The interview asks at most three questions. At the end the report path and a `file://` link are printed; on a desktop the page opens. The Stop rules write the Report and the page when the run ends, whether or not the agent called `report` (`05-harnesses.md` 3.1, rule 8); `<name> open` is the fallback where hooks have not run.

**LangChain developer** (no shell beyond pip; works in a notebook):
```python
pip install <name>[langchain]
from <name> import research
report = research("…", model=chat_model)
report                                      # shows the page in the notebook
report.save("report.html")
```
The report object's notebook display is the page in a frame; that is the no-terminal view for this user. A developer who keeps their own agent adds `LoomMiddleware` and takes the report from `middleware.last_report()`.

**No command line.** Three steps up, honest about each: (a) open a report someone sent, or the gallery: works today, any browser, any phone; (b) if the one-tool MCP test passes, a Claude Desktop extension file installed by double-click, where asking a question returns the page; (c) if it fails, there is no run path for this person in v1 and the README says so.

**Before any of these:** `uvx <name> demo` opens a real recorded report in ten seconds with no key.

### The 10-second demo

A silent clip recorded from the bundled real report, not a mock-up: the report scrolls (2 s), a click on a sentence opens its passage with the words marked (3 s), a click on a wavy sentence shows "No evidence given" and a dotted one shows "Could not check: the site refused Loom" (3 s), last frame is the one command (2 s). README order: clip, one sentence, one command, then the "can show / cannot show" table that exists today.

### Shareable and private

Shared file contains the View: report text, the layout, for each claim its passage plus at most 300 characters either side, source title, authors, year, address, fetch time, check results with reasons, counts, tool version. A cap per source keeps it to short extracts.

Never in the shared file: full stored page text, Events (tool inputs, shell commands, file paths), text from local files unless the user ticks it per file, the interview transcript, machine paths, session ids. Local files appear by file name only. `redact.py` runs again at export. The Share screen lists what was left out. No telemetry of any kind, and no update check unless asked (another research agent sends usage data to PostHog by default; we say "none" in the README).

### Packaging and updates

One PyPI distribution with one required pure-Python dependency (pypdf), run by `uvx` or `pipx`; the plugin carries the same source and a pinned copy of pypdf, and has no `bin/` folder (`05-harnesses.md` 3.2). One version number: today pyproject says 0.1.0a1 and the three manifests say 0.1.1; a test makes them equal. `install.py` becomes `<name> install <harness>` using the same copy code. Updates are `uvx <name>@latest` and the marketplace update; `<name> doctor` prints version, harness found, whether recording is on, and Python path. Shared pages carry `view_schema` and stay readable forever because they are self-contained. Untested: `python3` in hooks.json on Windows.

### Naming

Checks done on 2026-12-26: PyPI and npm name lookups, GitHub repository name search, RDAP for .com and .dev. Not done: trademark registers, GitHub organisation names, social handles, PyPI's similar-name rule. A free lookup is not proof a name can be registered.

Found: GitHub has 18 repositories named research-loom (the top five have 0 or 1 star). `loom` is taken on PyPI and npm and is a well-known video product, so the `loom` command and `loom-capture` package should go. `research-loom` is free on PyPI and npm.

| Candidate | PyPI | npm | GitHub repos by name | Domains |
|---|---|---|---|---|
| research-loom, command `rloom` | free | free | 18 | not checked |
| sentenceproof | free | free | 0 | .com and .dev unregistered |
| shownwork | free | free | 0 | .com taken, .dev free |
| whatitread | free | free | 0 | .com unregistered |
| loomcite | free | free | 0 | not checked |
| passagewise | free | free | 1 | .com taken, .dev free |

Rejected after checking: citewise (133 repos, one with 218 stars), proofloom (21), citeloom (8), everyline (18), provenote, prooftext, quotebound.

The name is the owner's decision (`decisions.md`, owner decision 1). Every plan uses the placeholder `<name>` until then. Recommendation: keep "Research Loom" as the product name and publish and run it as `research-loom` with the short command `rloom` (today's environment variables already use `RLOOM_`). If the owner wants a clean name, `sentenceproof` is the only candidate that was free everywhere checked.

### Launch plan

Every public sentence gets a row in `docs/claims.md` pointing to the file that supports it; a claim with no row is cut.

May say: records what tools showed the agent in Claude Code (tested on 2.1.358); LangChain `create_agent` middleware, tested with a scripted model only; the benchmark numbers with all three models in the same sentence; "opens each sentence to the passage it cites, or says which kind of gap there is".

May not say: verifies claims, stops hallucination, tamper-proof, works with any harness, Codex support, better research than any named tool (no comparison was run), the 39–77% figure except in the careful wording of `03-proof.md` section 9.

Order: (1) five people from the first-user group try the first minute while the owner watches silently; fix what stops them; (2) clean-machine installs on macOS, Linux, Windows; (3) the demand test below; (4) one post per place, written and posted by the owner. One comparable project's landing page is a headline, one install command and one picture; gpt-researcher (about 31.3k stars on the date checked) leads with a video and needs four setup steps. Our edge to show is the page itself.

### One-day demand test (owner's choice)

Morning: put up the static gallery of five real recorded reports with the clip and the one command. One post in two places where the first user already is. Decide the lines before posting; my proposed ones, which are judgement, not data: go on if within 24 hours at least 5 strangers run it on their own question (seen as a shared page, an issue or a reply) and at least 1 asks for something specific; rethink the positioning if fewer than 2 do. Record visits and clones from the repository's traffic page. Nothing is posted or registered by this plan.

## 4. Needs and gives

Needs from Records (4): the read calls named per screen. From Proof (3): `Report.states`, `counts`, `loose_ends`, `LABELS`. From Sources (2): the Source fields for retraction, existence, match and fetch time. From Harnesses (5): the command words, the notebook report object, the Stop rule that writes the page. From Engine (1): nothing directly; it reads Run and Branch.

Gives: `build_view`, `layout.validate`, `render`, `export`, `serve`, `demo`. It writes no Records except the `layout_valid` Check and through Records' own export and purge.

## 5. Reuse

- `page.html`: layout, tones, bottom sheet, security policy, copy summary: kept and extended.
- `page.py:render`: the escaped data insertion: kept as is.
- `cli.py:show`: the plain-text summary becomes the terminal view of `view()`.
- `audit.py:LABELS`: replaced by Proof's table (`records.md` section 4); Experience only displays.
- `redact.py`: run at export.
- `install.py:install`: moved behind `<name> install`.
- Standard library `http.server`, `webbrowser`, `json`. No web framework, no front-end toolchain.
- Patterns, not code: gb369rtl/deep-research (passage in the margin, phone sheet, a keyless demo), citefact (`uvx` quick start), another research agent (one install line, `doctor`).

## 6. Failure cases

| Case | Shown as |
|---|---|
| Run ended with no report | Run screen with finished stages and the failing stage's reason; no empty page |
| Most sentences give no evidence | Headline states the count; a line explains "this report was written without citations Loom can check"; never styled as an error in Loom |
| Fetch blocked or failed | "Could not check", grey, with reason; counted apart from every other state |
| Layout missing or invalid | Plain report, with the header line and the validator's reason |
| Records from an older schema | Page opens read-only with "made by an older version"; never a blank screen |
| No desktop (SSH, cloud) | Path and file link printed; no browser launch attempted |
| Port in use, or no project | One-line message naming the fix |
| Shared file would be over 5 MB | Export warns and offers shorter context |
| Local file text in a share | Left out unless ticked; listed on the Share screen |
| Script disabled or very old browser | Report with endnotes |

## 7. Tests

- Mark table: one fixture per state; asserts mark, label and panel content. Layout: every rule of `records.md` section 7 has a failing fixture; an invalid layout renders the fallback; no layout input can change a state, a mark or passage text (property test).
- No path from a Check by `model` changes a sentence's mark or the headline (property test over random records).
- "Could not check" never renders with the "bad" tone.
- Privacy: export of a fixture seeded with a secret, a home path and a shell command contains none of them.
- The page makes no network request and passes with script-injection strings in every field (extends today's escaping test).
- Contrast of every tone pair computed from the stylesheet; keyboard-only walk through a report in a headless browser; screen-reader pass by a person (not yet done).
- Version numbers equal across pyproject and manifests.
- First minute from a clean container: each of the three paths, counted in commands and seconds.
- **The test that would prove the idea wrong:** five first users, unaided. If fewer than three reach a click on a passage within two minutes, or none of them sends the page to anyone or asks to keep the tool, the experience as planned is not the reason people would choose Loom.

## 8. Build slices

The cross-component order is `build-order.md`. This component's parts, with the slice they land in:

1. **View and page on the new states** (slice 1). `build_view` over the new records; mark table; accessibility fixes. Done when today's benchmark reports render and all table tests pass.
2. **First minute, Claude Code** (slice 2). No pip, no separate init, page at the end. Done when three lines produce a page in a clean install.
3. **First minute, Python** (slice 4). Notebook display and `save`. Done when the five lines run with a scripted model.
4. **Demo and share** (slice 5). Bundled recorded run, `<name> demo`, the clip, README top; export with the left-out list and the privacy test. Done when a clean machine shows the page in under 15 seconds from one command.
5. **Layout: validator and comparison table** (slice 6).
6. **Local app.** 6a (slice 5): screens 1, 2, 3 and 5. 6b (slice 12): screens 4, 6 and 7.
7. **Packaging** (slice 12). Single version, `<name> install`, `doctor`, Windows check, desktop extension if the MCP test passes.
8. **Gallery and launch material** (slice 12), with `docs/claims.md`.

## 9. Settled, and still open

Settled in `records.md` and `decisions.md`: disagreements as a `disagreement` Check with `other_id`; reviewer points on the Check; a fixed list of reason codes with wording; `Source.fetched_at` and `retraction` with a distinct "not checked" value; `Claim.span`; `Report.title`, `tool_version`, `view_schema`; `store.changes` and `store.passages`; the four gap labels kept apart; "located", never "passage found".

Defaults that apply unless the owner says otherwise:
- The app can start runs only when a model function is configured.
- No hosted service in v1; the demand test decides.
- The one-day test runs after the demo slice, since the demo page is what the test needs.

Owner decisions (`decisions.md`): the name; the recording default; whether and when to run the one-day demand test and post anything.

Untested assumptions: whether agents choose good layouts; whether readers understand four gap labels (a five-person card sort is the cheap first test, `evidence/evidence-papers-people.md` K); text-fragment links in current browsers; `python3` hooks on Windows; that the plugin can run with no pip step once the code grows past capture; that the engine produces enough passage-cited sentences for the first page to look like proof and not like a list of gaps (735 of 825 benchmark sentences had no quote).
