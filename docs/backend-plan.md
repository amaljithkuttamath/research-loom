# Research Loom backend plan

Status: proposed, not built. Replaces the design implied by the `loom_capture` prototype.

## 1. What it is

Loom gives any research agent a workflow, and has code check the parts that code can check. The harness runs the model. Loom never becomes another agent framework.

**The promise**

> For each claim marked "quote found", Loom's code found the quoted words in text it retrieved from the cited address. Everything else is labelled with the reason.

**What stays a judgement, and is labelled as one:** whether a quote supports its claim, whether a study's method fits the question, whether the search was complete, and any conclusion drawn across sources.

**Not goals:** hosting, proof against tampering, a model inside the checker, Loom's own general web search, running experiments.

### Two facts, kept apart

| Fact | How Loom knows | Used for |
|---|---|---|
| The quote is in the source | Loom fetches the source and looks | The main result. Works for every harness |
| The agent was shown the source | A capture adapter saw the tool call | Extra detail, where available |

The prototype used only the second, which fails whenever a harness hides something. That is why this plan changes direction.

## 2. Parts

```text
Skills · CLI · Python API · MCP server · hooks · local read API
        │  no logic of their own
        ▼
ops        named operations, input checks, error codes
        ▼
report     read a draft, run checks, write the result
workflow   research stages and what each still needs
        ▼
checks     quote in source · address works · retracted · numbers
        ▼
sources    safe fetch · PDF text · paper identity · scholarly search
store      SQLite records · text saved by hash · migration · export
```

Dependencies point down only. Capture adapters write events to `store` and never decide a result.

The package becomes `research_loom`, with `loom` as its command. Capture hooks use only the standard library, so they run from a plugin folder without installation.

## 3. How a claim carries its evidence

Agents write ordinary markdown footnotes:

```markdown
Shorter sleep was linked to slower reaction times.[^1]

[^1]: "reaction times rose by 14% after five hours of sleep" https://doi.org/10.1000/example
```

One `check` call then reads every claim, quote and address in the draft. The earlier design needed an estimated 70 to 100 tool calls for a 25-claim report. Footnotes need no Loom tool while writing, stay readable without Loom, and work in every harness.

- A quote beside an ordinary link is also read, so reports from other tools can be checked.
- A conclusion drawn from several claims cites their footnotes and is labelled "Conclusion from 1, 2".
- A sentence with neither is counted as "no source given". The count is always shown.

## 4. Results

| Result | When |
|---|---|
| **Quote found** | The words are in text retrieved from the cited address or another version of the same work. A different version is named |
| **Found in abstract** | Only the abstract was available |
| **Found in a file you supplied** | The file's identity is not checked |
| **Not found in the text Loom retrieved** | Loom has good evidence that it holds the full text, and tried twice |
| **Could not check** | Paywall, blocked, offline, unreadable PDF, short page or partial text. The reason is shown |
| **Retracted** | A scholarly record says so. Shown even if the quote is found |
| **No source given** | No footnote or link |

**Overall wording.** There is no "verified" stamp. A report shows counts:

> Loom found the quoted words for 18 of 25 claims in the cited sources. 4 could not be checked, 3 have no source. Loom does not judge whether a quote supports its claim.

**Rules that prevent false accusations**
1. Try the exact cited address first, then other versions of the same work. An arXiv summary and its PDF can be worded differently.
2. HTTP 200 is not proof of a full page. A redirect notice, a bot check, a very short page, or HTML where a PDF was expected is "could not check".
3. A PDF counts as complete only when most pages yield text.
4. A failure is never reported as "not found".

**Rules that limit gaming**
- The claim, the quote and its surrounding passage are shown side by side. A true but irrelevant quote cannot be caught by code, so a person must be able to see it.
- An ellipsis is flagged, and the skipped words are shown. Skipping can remove a "not".
- Quotes need at least five words.
- Numbers in the claim that are missing from the quote produce a warning.
- Results have no input parameter in any operation.

**Existence** means different things. For a web page, Loom fetched the address. For a paper, a scholarly index also has a matching record. Retraction checks apply only to papers, and an unknown retraction status is stated. In the benchmark, 106 of 188 links were ordinary web pages.

## 5. Records

`.research-loom/loom.db` (SQLite, from the standard library) plus source text saved by hash. SQLite because hooks and parallel researchers write at the same time, and a UI needs filtered reads. `loom export` writes a readable `research.json`, which is the file to commit. The database and source text are git-ignored.

| Table | Holds | Written by |
|---|---|---|
| `question` | Goal, wording, revision, agreed or not. Agreement is "reported by the agent" | Agent |
| `run` | Questions covered, harness, stage states, start and end | Code |
| `search` | Goal, branch, query, provider, status, results count | Code when Loom searches, otherwise agent |
| `event` | What a harness showed the agent (today's capture record) | Adapters |
| `work` | Paper or page, known IDs, title, authors, year, exists, retracted, when checked | Code |
| `version` | Address, final address, kind, text hash, complete or not and why | Code |
| `claim` | Wording, kind, question, claims it is drawn from | Agent, or read from a draft |
| `evidence` | Claim, work, quote, supports or contradicts, matched passage | Agent gives the quote; code gives the match |
| `check` | Subject, kind, result, reason, checker version, time | Code |
| `judgement` | Relevance, method and validation fit, value, reason, who | Agent or person |
| `report` | Draft hash, output path, counts | Code |

- **IDs are random.** A separate uniqueness key prevents duplicates, so fixing a typo does not orphan evidence.
- **A check row is added when a result changes,** and `checked_at` is always updated. An offline "could not check" can later become a pass.
- **A claim's result is worked out from its checks,** never stored by the agent.
- **Migration:** `loom migrate` imports `research.json`, `state.json` and `events.jsonl`, including planned searches and branches, and keeps the originals. An old `verified` flag becomes a judgement by "agent (old project)", never a check.
- **Schema:** numbered, forward-only. A newer database gives a clear error.
- **Worktrees** each have their own database. Merging them is not supported at first.

## 6. Workflow

```text
interview → narrow → plan → search → synthesize → draft → check → report
                      ▲________________|      ▲_______|
```

The existing skills keep driving this. Code reports what each stage still needs, and does not pretend to know that a person agreed.

| Stage | Code reports |
|---|---|
| narrow | Whether a question is recorded |
| search | Searches run, sources opened, goals with none |
| synthesize | Claims without a quote; contradictions |
| check | The results in section 4 |

A report is still written when some claims fail. They stay in place with a visible label, and the command exits non-zero. Removing them would hide a gap.

**Feynman's useful parts, in Loom's form**
- **Parallel researchers:** each gets one branch, writes to the store, and returns record IDs plus a short summary. Harnesses without subagents run branches one after another.
- **Literature review:** compares works by method, validation, agreement and contradiction, using Loom's existing assessments.
- **Paper against code:** each claim in a paper gets a quote from the paper and a file and line from the repository. Uses the same results.
- **Separate reviewer:** judges whether each quote supports its claim. Stored as a judgement, never as a check.

## 7. Operations

The same names and JSON in the CLI (`loom check --json`), Python (`research_loom.check()`) and MCP (`loom_check`).

| Operation | Takes | Gives |
|---|---|---|
| `check` | Markdown text or a file. No project needed | Results, counts, optional HTML page |
| `search` | Query, provider | Works |
| `fetch` | Address, DOI or arXiv ID | Version, complete or not, first part of the text |
| `read` | Version, position or search words | The next part of the text |
| `source_add` | Your file, optional identifiers | Version, marked as supplied |
| `question`, `claims`, `judge` | One or many records | Records |
| `status` | Nothing | Stages and what is missing |
| `report` | Draft text or file | Report text with labels |
| `init`, `migrate`, `export`, `purge`, `doctor`, `serve` | Project | Summary |

`fetch` with `read` lets an agent with no shell or browser read a whole paper. Text and files are both accepted, because some hosts have no file access.

Errors are `{code, message, retryable}`: `not_initialised`, `unknown_id`, `invalid_input`, `blocked_address`, `fetch_failed`, `rate_limited`, `offline`, `schema_newer`, `locked`. Repeating a call is safe.

## 8. Harnesses

| Harness | How it uses Loom | Can Loom insist on a check? | Knows what the agent was shown? |
|---|---|---|---|
| Claude Code | Skills and CLI | Yes, with a Stop hook | Mostly |
| Codex | Skills and CLI | Documented Stop hook, needs the user's trust. Untested | Partly. Hosted search is hidden |
| LangChain `create_agent` | Python tools and middleware | Probably, through `after_agent`. Untested | Yes, for wrapped tools |
| LangGraph and other Python | Python functions; a check node before the end | Yes, if the developer adds the node | Through a callback handler |
| No shell, MCP only | MCP tools, including `fetch` and `read` | No | Yes, for Loom's own tools |
| Anything else | Check the finished report | No | No |

The first fact in section 1 works in every row. An agent can still skip Loom, so anyone can run `loom check` on the result.

**Stop hook rules:** act only if a report was written in this session and has not been checked. Never block an interview question or a session with background work. Ask at most twice per session, counted by Loom, then record "ended unchecked".

"Harness agnostic" is used publicly only after two harnesses other than Claude Code pass the same test task.

## 9. Sources

- **Papers:** OpenAlex, Crossref, arXiv and Europe PMC. The last gives abstracts and open full text when PubMed blocks automated reading.
- **Order for checking:** cited address, other versions, open copy, abstract.
- **Retractions:** OpenAlex's flag, plus Crossref notices of type retraction. Corrections are shown separately. Both services flagged the one known case tried.
- **PDF:** one added dependency, `pypdf`. PDFs are the largest blind spot. No text recognition for scans.
- **Limits:** one request per second per host, four hosts at once, 30 seconds and 25 MB each. `Retry-After` is respected.
- **Cache:** text by hash, paper records 30 days, retraction status 7 days.
- **Keys:** optional, from the environment. OpenAlex has a daily allowance that a free key raises. No email address or project detail is sent.

## 10. Safety and privacy

- **Loom's own fetches:** public addresses only, checked again at every redirect, with the resolved address pinned. Sizes and types are capped.
- **Malicious pages:** no model reads page text to decide a result. Text given to an agent is marked as untrusted. This lowers the risk of prompt injection but does not remove it.
- **Private data:** today's redaction and opt-in recording stay. Checking tells the cited sites and paper indexes which sources are being checked. `--offline` turns that off.
- **Copyright:** full text stays on the machine. Reports and exports carry short quotes.
- **Tampering:** an agent with a shell can edit local files. Loom does not claim otherwise. `check --recheck` repeats everything from the sources.

## 11. What a UI needs

`loom serve` runs on the user's machine only, read-only, with a random token. It offers projects, runs, claims with their evidence and passages, works, events and reports. The page asks for changes every second or two (`/events?after=N`). Shapes match `loom export`, so a UI can be built from a saved file.

The first UI is the existing one-file HTML page, which `check` already produces.

## 12. Failure and testing

- Hooks never stop a session. If the database is busy, the event goes to a spool file and is read in later.
- Tests use a local web server, not live sites: redirects, bot checks, stubs, paywalls, PDFs, private addresses.
- The false accusations found during planning become permanent tests.
- One set of operation tests runs against the CLI, Python and MCP.
- A scripted agent tries each trick in section 4.
- Old project fixtures must migrate without losing a record.
- Eight processes write at once.

## 13. Build order

Each step is useful by itself.

| # | Step | Size | Done when | Stop or rethink if |
|---|---|---|---|---|
| 1 | **`loom check report.md`**: footnotes, fetch, PDF, results, HTML page. No project needed | L | On 20 or more new reports, at least 75% of quotes get a definite result and no quote that a person can find is called "not found" | Either bar is missed after fixes |
| 2 | **Paper checks**: exists, retracted, versions, scholarly `search` | M | Known retracted, corrected and invented papers are labelled correctly | Free index limits make normal use fail |
| 3 | **Into the workflow**: skills write footnotes and check before finishing; Stop hook | M | An invented quote is flagged in every run, and 4 of 5 real runs finish without help | The hook loops or annoys |
| 4 | **Records**: SQLite, migration, export, `status` | M | Fixtures migrate; parallel writes pass | Files alone prove enough |
| 5 | **Every harness**: MCP server, LangChain tools and callback handler, Codex test | M | One task passes in Claude Code and two others | A surface needs its own logic |
| 6 | **Feynman-like research**: parallel researchers, literature review, paper against code | L | On 10 questions, more useful sources than one agent, with no more unsupported claims | No gain over one agent |
| 7 | **`loom serve`**, then the UI app | M | The UI needs nothing extra from the backend | |

Launch can follow step 3. It would be honest to describe it then as "for Claude Code, and checks reports from any agent".

**Existing code**

| Keep | Change | Remove later |
|---|---|---|
| Redaction, Claude Code hook, HTML page, benchmark, all skills | `audit.py` splits into text matching, identity and checks. `record.py` moves to SQLite in step 4. The LangChain adapter gains a callback handler. The five drafting and synthesis skills learn footnotes | `research_data.py`, once `doctor` replaces it |

**Cut:** signed records and hash chains (an agent with a shell can redo them), trace import until someone asks, live push updates, scanned PDFs, fuzzy quote matching, multi-user storage, experiments and replication.

## 14. Evidence behind this plan

- **Tested on 75 saved benchmark quotes that had a link beside them.** With the section 4 version rule, a throwaway script found 61 in the cited source, did not find 7 and could not fetch 7. At least one of the 7 "not found" was wrong, because the site returned a short page instead of its PDF. Rule 2 covers that case.
- Without the version rule, it found 54 to 55.
- These quotes were also used to choose the rules, so step 1 must be judged on new reports.
- **Not tested:** footnotes as the evidence format with real agents, Stop hooks in either harness, the LangChain jump, a home internet connection, and SQLite under parallel load. Each is tried at the start of its step.

**Borrowed ideas:** PaperQA (answers cite only known evidence), deepresearch-agent (a quote per claim), deeper-research and nature-academic-search (existence and retraction), mareforma (safe addresses, SQLite), Feynman (research roles and file handoffs).

## 15. Decisions for the owner

| Decision | Recommended |
|---|---|
| Start with `loom check`, or with the full research workflow? | `loom check` |
| May Loom contact cited sites and paper indexes when checking? | Yes, with `--offline` to turn it off |
| When claims fail, block the report or label them? | Label them |
| Add `pypdf` as the first dependency? | Yes |
| Keep the name Research Loom? | Decide before launch; other projects use it |
