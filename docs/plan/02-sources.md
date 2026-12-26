# Component 2: Sources

Integrated version. Shared records, fields, states, wording and operation signatures are defined in `records.md` and not repeated here; settled conflicts are in `decisions.md`; the build sequence is `build-order.md`.

Read for this plan: the shared brief and the owner's 2026-12-26 decision; `03-proof.md` (whole); `evidence/evidence-checker.md`, `evidence/evidence-citing-trial.md`, `evidence/evidence-harness.md`; the source-related parts of plans 01, 04, 05, 06; `swarm/checker/check_v2_frozen.py`, `abl.log`, `timing.log`, `pdfcmp.py`, `C.out`, `A3.out`, `B2.out`; `src/loom_capture/audit.py`, `record.py`, `adapters/claude_code.py`; claimcite 0.11.1 (`net.py`, `sources.py`, `web.py`, `cache.py`, `models.py`, README); ssrfguard 0.4.1 README; paper-qa `clients/`. Third-party code was read, never run.

Two small read-only measurements were made for this plan on the trial's cached downloads (script: a throwaway script, 41 s). They are marked **[measured here]**.

Marks: **[measured]** from the trial files, **[measured here]**, **[docs]** read in current official documentation (URL given), **[guess]** my choice with no test behind it.

## 1. Job

Sources turns an address, an identifier or a query into stored text with an honest account of how much of the work that text is, and says what registries know about the work's identity and retraction status. It owns searching, fetching, extraction, parts, passages, versions and linked copies, and the rules for talking to outside services.

It refuses to: say whether words match (Proof); say what a claim means; run JavaScript or a browser; send anything that identifies the user without their recorded consent; let any text it fetched change what it does; report "no record" or "nothing there" when the true state is "could not look".

## 2. Public interface

The four operations agents see (`search`, `fetch`, `read`, `add_source`) have their signatures in `records.md` section 6. Inside the package, other components also call:

```python
sources.adopt_event(event_id) -> Source | None      # verbatim text a harness tool returned becomes a snapshot
sources.copies(source_id, scope) -> list[Source]    # scope: "linked" (PDFs the page links) | "same_work" (versions)
sources.text(source_id) -> SourceText               # text, parts with offsets, marker spans, line-break hyphens
sources.identify(source_id=None, reference=None) -> Identity      # existence, match, retraction
sources.register_search(name, fn)                   # fn: Callable[[str, int], list[dict]], supplied by the harness
sources.providers() -> list[ProviderStatus]         # on / off and why (no key, no contact email, offline)
```

`search` returns Candidates and per-provider status, never Sources. `fetch` returns the Source, its first Passages and any linked Sources, each with its per-run alias. `read` accepts an alias, an id or an address. Loom's own `search`, `fetch` and `read` each write an Event (`origin: loom_tool`), so Proof has one record of what a run was given.

Errors use `LoomError` (`records.md` section 6): `blocked_address`, `fetch_failed`, `rate_limited`, `offline`, `missing_provider`, `unsupported_type`. A failed fetch is **not** an exception for callers that check: it returns a `Source` whose parts are `none` with a reason, so Proof always has something to label.

### Records

Source, Passage, Alias and Candidate are defined in `records.md` section 2. This component writes the first three. A layout sidecar per text hash holds part offsets, marker spans and line-break hyphen positions. It is derived data and can be rebuilt from the stored text.

## 3. How it works inside

Files under `src/<name>/sources/`. `net.py` is the only module that opens a socket.

| File | Does |
|---|---|
| `address.py` | `audit.canonical` moved here; identifier parsing (DOI, arXiv, PMID, PMCID); `key` and `work_ids` |
| `net.py` | guard, redirects, limits, pacing, offline switch, contact policy (3.7) |
| `html.py` | standard-library `HTMLParser` extraction, metadata, marker spans, page signals (3.3) |
| `pdf.py` | per-page text through pypdf (3.4) |
| `parts.py` | completeness levels (3.1) |
| `passages.py` | deterministic paragraph cutting |
| `linked.py` | landing pages and the one-hop rule (3.2) |
| `versions.py` | arXiv, Europe PMC, OpenAlex, Unpaywall, Crossref relations (3.5) |
| `identity.py` | existence, match, retraction (3.6) |
| `search.py` | scholarly providers, registered web search (3.8) |
| `events.py` | harness copies (3.9) |

### 3.1 Completeness per part (decision 1)

**Recommendation: three levels per part, and absence may be concluded only where every part searched is `full`.** A part is one PDF page, or the whole document for HTML, plain text and XML.

| Level | Meaning | Proof may conclude |
|---|---|---|
| `full` | Text extracted, no sign that content is missing | `located`, `wording_differs` or `not_located` |
| `partial` | Some text, known or likely to be missing some: `truncated`, `script_built`, `short_page`, `landing`, `abstract_only`, `low_text_with_image`, `harness_copy`, `time_limit` | `located` stands. A miss becomes `could_not_check` with the reason and part. `wording_differs` is still allowed when the closest passage clears Proof's overlap bar, because the passage is shown |
| `none` | No usable text: `image_only`, `blocked`, `bot_check`, `fetch_failed`, `unreadable_pdf`, `encrypted_pdf`, `unsupported_type`, `robots`, `offline`, `text_deleted` | Only `could_not_check` |

A truly blank page (no text, no images, no drawing) is `full`: there is nothing to miss.

Why per page: the citing trial's false "not found" came from one PDF page with no extractable text among good pages **[measured]**; the throwaway's "60% of pages have text" rule made no difference when removed **[measured, ablation]**, so it protects nothing.

Will per-page make most PDFs uncheckable (Proof's item 5)? On 38 cached trial PDFs, 854 pages: no page had under 20 characters; 4 pages had under 100, all in one document (a cover and back cover holding images) **[measured here]**. So no. Limit of that number: the trial's PDFs were mostly born-digital; scanned documents are under-sampled.

Thresholds **[guess]**: `none/image_only` = under 20 non-space characters with an image or drawing on the page; `partial/low_text_with_image` = under 15% of the document's median page length with an image. Both are set on a fixture set with the PDF part (`build-order.md` slice 1). Dropped if: more than 20% of born-digital PDFs get a non-full page; then only `none` is kept.

HTML signals kept from the trial: `short_page` (under 1,500 characters) and `bot_check` changed nothing in the ablation and stay as cheap insurance **[measured: no effect]**; `script_built` (text under 3% of the raw page) prevented one false accusation at the cost of three altered twins moving to unchecked **[measured]**. A known blind spot stays: text inside an image on a page that otherwise has text. The neutral wording "not located in the text retrieved" covers it; nothing here detects it.

### 3.2 Landing pages (decision 2)

**Recommendation: yes, follow one hop, in three tiers, and never further.**

What the nine trial pages actually contain **[measured here, from the cached HTML; no PDF was fetched]**: of the seven missed pages, four declare `citation_pdf_url` pointing at a PDF (ACL Anthology, PMLR, JMLR, NeurIPS); one declares `citation_pdf_url` holding a DOI address; one has a single on-site PDF link (IRS); one has five PDF links including translations (NIST). A regular expression missed the ACL tag because its attributes are unquoted, so discovery must use the parser.

1. **Declared**: `citation_pdf_url`, or `<link rel="alternate" type="application/pdf">`. Followed at fetch time when the page is otherwise a landing page. Accepted only if the answer is a PDF; if it is HTML the hop ends there.
2. **Single**: exactly one distinct same-site PDF link. Followed only when a caller asks `copies(scope="linked")`, which Proof does on a miss.
3. **Several**: up to five same-site PDF links in page order, on a miss only, within a 25 MB total. Off-site links and wrapped redirect links are skipped.

A hop never starts from a PDF or from another hop. Each result is its own `Source` with `route` and `via_source_id`, so the page can say "located in a PDF linked from the cited page" and show which. Until a linked document is read, the landing page's part is `partial: landing`, so a miss is `could_not_check: linked_document_not_read`, not absence.

**Test (set L):** 40 landing pages across at least 15 hosts, two true quotes each taken from the linked PDF by a person, an altered twin for each, plus 20 quotes from an unrelated PDF as a control. Bars: at least 80% of true quotes located where the PDF is reachable; zero twins or control quotes located; at most two extra fetches per missed source at the median. Tier 3 is kept only if it rescues at least one in five of the misses left by tiers 1 and 2 with zero control hits; otherwise it is removed. Prediction for the trial's seven: four from tier 1, up to seven in all **[guess]**.

### 3.3 Extraction against matching (decision 3)

**Recommendation: Sources stores one faithful text and records structure; every equivalence rule lives in Proof's matcher.** The trial appended de-hyphenated copies to the text, which cannot work once passages need stable offsets.

False accusations on true quotes in sets A / B when a rule is removed (1 / 3 with all rules on) **[measured, `abl.log`]**:

| Rule | Without it | Owner | Form it takes |
|---|---|---|---|
| Ignore spaces, keep word edges | 19 / 13 | Proof | Matcher compares without spaces. Sources also removes the cause: a space is added at block-level tags only, not at every tag (`audit.plain` and the trial both add one everywhere). Whether that alone is enough is **[guess]**; the matcher rule stays either way |
| Rejoin line-end hyphens | 10 / 13 | split | Sources keeps PDF line breaks and maps the extractor's break characters (U+00AD, U+FFFE, U+0002) to one marker. Matcher treats a hyphen at a line end as "hyphen or nothing" |
| Strip citation markers | 6 / 3, and the trial's only accepted twin ([74] changed to [77]) | split | Sources records marker spans found by structure (`<sup>` holding a link or digits, `role="doc-noteref"`, links to `#cite…`). Matcher may skip a marker **in the source text only**; a marker typed in the quote must match as written. For PDFs the matcher uses a pattern, again on the text side only. This keeps the gain and removes the accepted twin **[guess until re-run]** |
| Other versions | 1 / 4; unchecked rises 18 to 26 and 2 to 6 | Sources | 3.5 |
| HTML parser, not tag pattern | 2 / 3; four more twins unchecked on B | Sources | Needed anyway for structure and unquoted attributes |
| Script-built page signal | 2 / 3 | Sources | part reason |
| Second attempt; "most pages" PDF rule; short-page check; 20,000-character paper cut-off; CJK edge rule | no change | drop the first two; keep the short-page signal; the cut-off is replaced by `landing`; CJK stays Proof's, unproven on this mostly English set | |

Extractor choice **[measured]**: the standard-library parser beat trafilatura (13 / 10 false accusations, because it drops text). pypdf and pdfium each missed 1 of 83 true PDF quotes once hyphen characters were handled alike. So: own `HTMLParser` extractor, pypdf for PDFs, no new HTML dependency.

Sources also does, and nothing more: charset detection (header, then meta, then UTF-8); entity decoding; dropping `script`, `style`, `template` and comments; NFC. It does not fold quotes, case or dashes, because a Passage shown to a reader must look like the source. Text held in script data rescued one quote of 283 **[measured]**: not built in the first slices; revisit only if set D shows over 1%.

### 3.4 PDF reading always available (decision 4)

**Settled (`decisions.md` C7): always available.** 83 of the 283 true trial quotes (29%) sat in PDFs **[measured]**, landing pages only work through PDFs, and a missing reader would turn roughly a third of checks into "could not check" for anyone who installed only the plugin.

How, without breaking zero-install: pypdf 6.21.4 is BSD-3-Clause, pure Python, with no required dependency on Python 3.11 or later, 59 files and 1.7 MB **[measured here from the installed package]**. It is the package's one required dependency: the wheel declares it, and `uvx` and `pipx` resolve it unseen. The plugin tree carries a pinned copy that is used only when no installed pypdf imports. It is imported lazily (87 ms here) so the capture hook's 12 ms start is untouched. MCP and LangChain remain extras; PDF is not one. Encrypted PDFs that need the optional crypto package are `none: encrypted_pdf`.

Cost, stated plainly: a vendored parser of hostile files must be updated at every release; a test fails the build if the vendored version lags the declared one. Guards: 2,000-page cap and 20 s extraction budget per document; pages past the budget are `partial: time_limit`. Changes course if: the owner prefers "no required dependencies" as a hard rule, in which case PDF becomes an extra and every PDF source is `none: unsupported_type` with the install line. That would cost roughly a third of checks for plugin-only users.

### 3.5 Versions of the same work (decision 5)

`copies(scope="same_work")` returns other snapshots with the same `key`, fetching lazily. Each says how it relates: `same_version_other_format` (arXiv abstract page and PDF), or `other_version` (arXiv v1 against v3, preprint against journal, author manuscript). Proof's `where: other_version` depends on that field (`Source.relation`).

| Provider | Use | Identification needed | Default |
|---|---|---|---|
| arXiv | abs / pdf / html of the same ID, and earlier versions | none. Legacy APIs: "no more than one request every three seconds", one connection **[docs: info.arxiv.org/help/api/tou.html]** | on **[measured: part of the trial's version rule]** |
| Europe PMC | open full text as XML by DOI, PMID or PMCID; abstract otherwise (`extent: abstract`) | none reported; the official page refused this machine, a staff forum post gives 10 requests a second. **Could not verify in official docs.** Use 3 a second | on **[measured: "rescued open papers"]** |
| OpenAlex | one lookup by DOI gives open-access locations and `is_retracted` | Works with no key: a daily budget of $0.10 per network shared by everyone on that address, single-record lookups cost $0, searches $0.001; a free key gives $1 a day **[docs: help.openalex.org/how-to-use-the-api/rate-limits-and-authentication]** | on, keyless **[untested for rescue]** |
| Unpaywall | open copy by DOI | an email address on every request, 100,000 calls a day (from a search summary of unpaywall.org/products/api; the page is script-built and **could not be read directly**) | **off** until a contact email is set |
| Crossref | `relation` links between preprint and published version | Public pool with no identification: 5 a second for DOI lookups, 1 a second for queries, one at a time. Polite pool needs an email in `mailto` or the agent header **[docs: crossref.org/documentation/retrieve-metadata/rest-api/access-and-authentication/]** | on, public pool **[untested]** |

Only the first two have a measured benefit. The other three are built with the versions part (`build-order.md` slice 3) behind a test: on the trial's refused addresses (12 of 121, and about ten sites dropped earlier), count how many gain a readable copy. A provider that rescues none is removed.

**Contact email rules.**
- `contact_email` is unset by default. Loom never reads it from git, the environment, the harness account or the system.
- It is set only by an explicit command that prints which services will receive it. It can be set per service.
- Without it: Unpaywall is listed as off in `providers()` with the reason; Crossref uses the public pool; nothing is sent in its place. No placeholder address, ever (paper-qa ships one; do not copy that).
- The User-Agent is `<name>/<version>` with nothing else.
- No cookies kept, no Referer, credentials stripped from addresses. Keys come from the environment or project config, are removed from cache keys and never written to records (claimcite's `_SECRET_PARAM` pattern).
- A test records every outgoing request in the suite and fails on any `@` or configured key outside the allowed fields.

### 3.6 Existence and retraction (decision 6)

Four states each, never merged:

- **Existence.** `found` (which registry). `no_record` with a strength: `identifier_unregistered` (the DOI resolver answered that the handle does not exist, or arXiv or PubMed returned no entry for a well-formed ID) or `no_title_match` (a title search in the named registries returned nothing; shown as "No record found in Crossref or OpenAlex", never "does not exist": books, grey literature and non-English work are often absent). `could_not_check` (any registry needed for the answer failed, was rate-limited or offline). `not_applicable` (an ordinary web page with no identifier; that the page opened is a fetch fact and is shown as one).
- **Match.** Whether the identifier's registry record is the work the reference names (title, year within one, author surname). A real DOI attached to a different paper is `differs`, with fields.
- **Retraction.** `retracted` (notice address, date, and whether the source is the publisher or Retraction Watch; Crossref marks this in `source`, with the notice DOI in `updated-by` **[docs: crossref.org/documentation/retrieve-metadata/retraction-watch/]**). `none_recorded`, worded "No retraction recorded in Crossref as of <date>", never "not retracted". `could_not_check`. `not_applicable`. An expression of concern sets the state `concern`, with its own badge; corrections are listed in `notices`. Coverage of notices before 2010 is weak, and the page says so. Status older than 30 days is looked up again when a report is checked.

**claimcite: use, borrow or write.** What reading shows: MIT, standard library only, 8,600 lines in 20 modules. `sources.Lookup` takes an injected `http` callable and already keeps three outcomes apart (`Record`, `None`, `LookupFailed`). Its `net.py` validates a host's address and then lets `urlopen` resolve the name again, so the check and the connection can differ; it does not read PDFs; its cache lives in the user's home folder, outside Records' retention and deletion rules; its matching and reporting duplicate Proof.

Recommendation before the bake-off: **borrow the registry module (`sources.py` parsers and lookup, about 1,000 lines, MIT notice kept) behind Loom's own `net.py` and store.** We need one module of twenty.

The bake-off that decides (`identity-120`, recorded responses, runs offline in under a minute): 30 real DOIs across Crossref and DataCite; 20 retracted papers, half marked by publishers and half by Retraction Watch; 10 with a correction or expression of concern only; 20 well-formed invented identifiers; 15 real DOIs on the wrong reference; 15 title-only references (8 real, including 3 books and 2 non-English, 7 invented); 10 ordinary web pages. Every case is then re-run with each registry answering a timeout, 429 and 500.

Bars: zero `no_record` under any injected failure; zero `retracted` on the corrections-only set; at least 19 of 20 retractions and 19 of 20 invented identifiers caught; zero real identifiers reported as `no_record`; 10 of 10 web pages `not_applicable`; 30 references cold in 30 s, warm in 2 s; no email in any request.

Three arms: (A) claimcite vendored whole and driven through `Lookup(http=...)` with Loom's own fetch function; (B) borrowed registry module; (C) our own, about 400 lines against doi.org, Crossref, OpenAlex, arXiv and Europe PMC. Rule: A if it passes every bar through an adapter of at most 150 lines; else B if the failures are outside the parsers; C only if both fail, or if two releases of claimcite's `sources.py` differ so much that tracking it costs more than owning 400 lines. Arm A executes third-party code in a sandbox (default yes, section 9).

### 3.7 Safe fetching (decision 7)

- **Addresses.** `http` and `https` only. The name is resolved once, every answer must be a global address (loopback, private, link-local including the cloud metadata address, carrier NAT, mapped IPv6 are refused), and the connection is made **to that validated address** with the hostname kept for TLS. About 60 lines over `http.client`; ssrfguard (Apache-2.0) is the design reference and source of test cases, not a dependency, because it has no standard-library transport. Behind an HTTP proxy the proxy resolves names, so pinning is impossible: the pre-check still runs and `fetch.guard` records `proxy`. Private hosts can be allowed only in user config, never by a call argument, so an agent cannot widen it.
- **Redirects.** Followed by hand, at most five, each re-validated and recorded.
- **Limits.** 25 MB of body after decompression (over it: `partial: truncated`); 10 s to connect, 30 s in total; a caller's deadline wins. Measured cost of a whole check: 25 quotes in 10, 13 and 30 s **[measured]**.
- **Hostile text.** Three rules. (1) No function in Sources takes direction from fetched text; the only links it ever follows are those of 3.2. (2) Every string that originated outside (page text, titles, authors, snippets, PDF metadata) is returned as data with its `source_id`; component 5 wraps it in `<untrusted_data>` before a model sees it, and a conformance test fails if any Sources field reaches a tool result outside the markers. (3) Invisible Unicode tag characters and bidirectional controls are removed at extraction. Hidden page elements are **kept**: removing them would lose collapsed sections that readers can open, and visible text can carry an injection just as well **[guess]**.
- **Offline.** `offline=True` or `<NAME>_OFFLINE=1` stops in `net.py` before any name lookup. `fetch` returns the newest stored snapshot or a `none: offline` source. A test with sockets disabled proves no connection is attempted.
- **Politeness.** One request a second per host and one connection per host; the registry intervals of 3.5; `Retry-After` honoured; one retry on 429 or 503 within the deadline and no blind retries (a second attempt changed nothing **[measured]**). Parallel researchers are separate processes, so the per-host clock is kept in Records' small key-value store under its lock; otherwise eight researchers would hit arXiv eight times as often. robots.txt is honoured by default (section 9).
- **Reuse before refetch.** `find_sources(key)` first. Within a run a snapshot is never refetched; across runs pages are refetched after 7 days, versioned arXiv PDFs never **[guess]**.

### 3.8 Search (decision 8)

One provider interface; results are `Candidate`s. A search function returns dicts with `address` or `ref`, `title`, `snippet` and optional full `text`; an item with `text` becomes a Source labelled as supplied by the app, and an item with only `ref` is never fetched. A snippet never becomes a Passage; an abstract from a registry may, as `extent: abstract`.

- **Scholarly, built in, no key:** OpenAlex, Crossref bibliographic query, arXiv, Europe PMC. Keyless OpenAlex allows about 100 searches a day per network address at the documented prices, so `providers()` suggests a free key when the budget runs out and falls back to Crossref. Semantic Scholar is optional: its keyless pool is shared by all anonymous users **[docs: semanticscholar.org/product/api]**.
- **Web search when the harness has its own tool:** the harness searches; the capture adapter already records result links as Events; `search.py` turns them into Candidates. Loom adds nothing and says nothing.
- **Web search when it does not:** `register_search(name, fn)` in Python and LangChain (the same principle as the model function: the harness supplies it), or a configured provider key in the CLI and MCP server. With neither, `search(provider="web")` raises `missing_provider`, the engine is told at `start`, and the report header says "web search was not available; scholarly indexes only". Loom never scrapes a search engine's result page.
- **Add-ons:** installed packages may register providers under an entry-point group (slice 11). Built-in names win; a broken add-on is reported in `providers()`, never silently replaced.
- **Finding passages** (`read(find=)`): keyword ranking with a relative bar, so weak passages do not fill slots.
- **Trial in slice 5:** `provider="held"` searches text this project already holds, labelled with the date read. Kept if ten follow-up questions need 20% fewer fetches with no loss of support.
- Hosted search inside a model provider stays invisible, as plan 05 says.

Which scholarly providers earn their place is **[untested]**: 40 known-item queries and 20 topic queries; merged known-item recall in the top ten of at least 90%; a provider adding under two points is removed.

### 3.9 Harness copy against Loom's copy (decision 9)

**Recommendation: two snapshots, never merged; Loom's own fetch is the reference for absence, the harness copy is evidence of presence and of what was shown.**

`adopt_event` makes a `Source` with `origin: harness_event` from an Event's verbatim text. Its part is always `partial: harness_copy`, because a harness's reader converts, shortens or pages text and Loom cannot know what it left out. Text with fidelity `ai_summary` is never adopted.

| Words located in | State and `where` (wording: `records.md` 4.1) |
|---|---|
| Loom's copy (with or without the harness copy) | `located`, `cited_source` |
| Harness copy only; Loom's fetch failed | `located`, `harness_copy_only_fetch_failed` |
| Harness copy only; Loom's copy is full | `located`, `harness_copy_only` |
| Neither; Loom's copy full | `not_located`, or `wording_differs` with the closest passage |
| Neither; Loom's copy not full | `could_not_check`, with the part and reason |

"Shown to the agent" is answered from Events alone and stays a separate check. How often the harness copy rescues a failed fetch is **[untested]** (the trial's quotes were not agent-written); 100 of 344 cloud fetches failing says the case is common.

### 3.10 Passages

Cut by block boundaries, merged up to about 300 characters, split at sentence ends above about 1,200, never across parts and never inside a sentence **[guess; in ordinary prose this gives the 4 to 8 sentences Proof needs]**. Cutting is deterministic, so ids are derivable; Passage records are written only for passages returned to an agent or matched by Proof, which keeps a run to hundreds of records, not thousands. Agents and readers never see the 16-hex id: an Alias record (`P12`, `S3`) is written per run when a passage or source is first handed out or matched.

## 4. Needs and gives

- **Records (4):** `put_text`, `add_source`, `add_passages`, `add_alias`, `add_event`, `find_sources(key)`; the key-value store for host clocks and alias counters; a layout sidecar per text hash; a Source with no text for failed fetches; `redact()` exposed as a deterministic function.
- **Proof (3):** gets `text()` with parts, marker spans and line-break hyphens; `copies()`; `adopt_event`; reason codes. Gives nothing back.
- **Engine (1):** gets `search`, `fetch`, `read`, `work_ids` and host for its two-source rule, whether web search is available, a per-run block list for the benchmark (`none: blocked_by_run_rule`). Citation chase (OpenAlex references and citing works) and code passages (a repository at a pinned commit, positions by line) come last.
- **Harnesses (5):** exposes the four operations; wraps outside text in `<untrusted_data>`.
- **Experience (6):** reads `retraction`, `existence`, `match`, `fetched_at`, `origin`, `route`, part reasons from the Source record.

## 5. Reuse

`audit.canonical` and `redact.clean_url` (moved, unchanged); `record.FIDELITIES`; the trial's `versions()` and `epmc()` as the starting logic; claimcite `net.py` for pacing, charset handling and the redirect handler shape, and `sources.py` subject to the bake-off; pypdf; ssrfguard's cases as tests. Not reused: trafilatura, `audit.plain` (shares the tag-space and word-edge faults: missed 28 of 95 true quotes on HTML pages **[measured]**), paper-qa clients (they send placeholder addresses).

## 6. Failures and what the user sees

Wording is owned by `records.md` section 4.3; the cases are:

| Case | Shown |
|---|---|
| Site refuses, bot check, timeout | `could_not_check: blocked` or `fetch_failed`, plus any copy tried; never a miss |
| One PDF page has no text | `could_not_check: image_only` naming the page; other pages still searched |
| Landing page, linked PDF unread or unreachable | `could_not_check: linked_document_not_read` |
| Script-built page | `could_not_check: script_built` |
| Registry down | "Existence not checked" / "Retraction not checked", grey |
| No record by title | "No record found in <registries>"; never "does not exist" |
| Private or local address | `blocked_address`; the agent is told it will not be fetched |
| Offline | Stored copies used; the rest "could not check: offline" |
| No web search available | One header line on the report |
| Unpaywall off | Only in `providers()` and `doctor`; not an error |

## 7. Tests

- **Net:** private, loopback, metadata, mapped-IPv6 and rebinding cases refused; redirect to a private address refused; size, time and decompression limits; offline makes no connection; no email in any recorded request; shared host clock holds across 8 processes.
- **Extraction fixtures:** the trial's faults (tag spaces, unquoted attributes, superscripts, markers, hyphen breaks); 30 PDFs (born-digital, scanned, mixed) with hand-marked page levels; injection pages.
- **Re-run of the trial through the new split** (Sources text plus matcher rules of 3.3) on sets A and B: at least as many true quotes located as the frozen checker (134 and 125), false accusations no higher (1 and 3), and **zero** altered twins accepted, including [74] against [77].
- **Set L** (3.2), **identity-120** (3.6), the version rescue count (3.5), the search recall test (3.8).
- **The test that would prove the idea wrong (set D):** 150 or more quotes written by agents in real Loom runs, 60 or more addresses, at least 25 PDFs, 20 landing pages and 15 non-English pages, run from a home network and a cloud machine. Bars: true quotes reported not located where every part is `full` at most 2% (trial: 1 of 153 tuned, 3 of 130 fresh); zero twins accepted; `could_not_check` on true quotes at most 15% from the home network (trial: 18 of 153 and 2 of 130).
- **Stop condition:** if after `build-order.md` slices 1 to 3 more than a quarter of true quotes on set D end as not located or could not check from a home network, or any false "located" survives one repair round, Loom stops claiming to re-check sources independently. Sources then shrinks to reading for agents, harness copies and identity, and the product says "located in what the agent was shown".

## 8. Build slices

The cross-component order is `build-order.md`. This component's parts, with the slice they land in:

1. **Net and HTML** (slice 1). `address`, `net`, `html`, `parts`, snapshots in Records. Done when the net tests pass and trial HTML pages re-run at the bars. Also measures how many trial addresses robots.txt would exclude.
2. **PDF and per-page levels** (slice 1). Done when the 30-PDF fixture matches hand marks and the PDF share of sets A and B holds (82 of 83).
3. **Harness copies** (slice 2): `adopt_event`, so the offline check at the end of a turn has text to search. Done when a conformance run shows the five outcomes of 3.9.
3b. **Linked PDFs** (slice 3). Done when set L passes or tier 3 is removed.
4. **Versions** (slice 3). arXiv and Europe PMC first; the other three only if the rescue count is above zero.
5. **Search and passage reading for agents** (slice 4). Scholarly providers, `register_search`, the missing-provider path, aliases.
6. **Retraction lookup** (slice 3), by DOI through Crossref. **Identity** (slice 9): bake-off, then existence and match.
7. **Citation chase, code sources** (slice 10).

## 9. Settled, and still open

Settled in `records.md` and `decisions.md`:
- The Source fields (`existence`, `retraction`, `match`, `parts`, `extent`, `origin`, `route`, `relation`, `fetch`; `complete` kept as derived) and `Candidate` as a search result that is not a Source.
- Proof takes text from `sources.text()` and uses the matcher rules of 3.3; no "not found" verdict; a miss means absence only where every part searched is `full`; on a miss Proof asks for `copies("linked")` before `copies("same_work")`; quotes pass through Records' redaction before matching.
- PDF reading is always present (3.4). Error codes `missing_provider` and `unsupported_type` exist. `register_search` is accepted by the Python API and LangChain.
- arXiv's terms forbid storing and serving its e-prints from our servers **[docs: tou page above]**: shared files and any gallery keep to short extracts, which the 300-character rule in `06-experience.md` already does. Do not relax it.

Defaults that apply unless the owner says otherwise (`decisions.md`):
1. Contact email off by default; Unpaywall therefore off until set; consent asked per service.
2. User-Agent: product name and version only.
3. Honour robots.txt for every Loom fetch, shown as `could_not_check: robots`. Cost unmeasured; counted in slice 1.
4. No built-in web search provider at first: `register_search` and the harness's own tool.
5. claimcite may be executed in a sandbox for arm A of the bake-off. If the owner says no, only arms B and C run.

Untested assumptions: every threshold in 3.1; block-aware spacing; structural marker spans; tier 3 of the landing rule; OpenAlex, Unpaywall and Crossref as version sources; the keyless OpenAlex budget on shared addresses; passage sizes; pinning behind proxies; Windows; and all of it on text that is not mostly English.
