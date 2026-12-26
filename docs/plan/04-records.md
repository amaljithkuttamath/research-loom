# Component 4: Records

Integrated version. The shared records, their fields and who may write them are defined in `records.md`; this plan owns how they are stored. Settled conflicts are in `decisions.md`; the build sequence is `build-order.md`.

Throwaway code and raw numbers: `the session's working files (not kept)` (`gen.py`, `q.py`, `w.py`, `mig.py`, `gt/`). Everything marked **measured** was run there; everything marked **untested** was not.

## 1. Job

Records keeps every shared record of a project on disk, lets many writers add to it at once without loss, and gives readers (UI, engine, proof) one way to ask for it. It also owns migration of old projects, redaction, retention and deletion.

It refuses to: decide any result, fetch anything, parse a report, or offer any call by which a model can write a record marked `by: code`.

## 2. The storage decision

**Files are the truth. No SQLite in the first release. The storage interface leaves room for a rebuildable SQLite index, added only when a stated number is crossed.**

Queries each reader needs, timed on a synthetic project (one run = 2,061 records, 60 source texts of 30 KB; project = 100 runs, 206,100 records, 45 MB of logs; "big" = one run ten times larger). Best of 5, warm cache, new file handle or connection each time.

| # | Query | Who | Files | SQLite |
|---|---|---|---|---|
| U1 | List runs, 100 runs | UI | 1.7 ms from `run.json` heads (599 ms if every log is re-read) | 244 ms |
| U2 | Open a report: claims in order, latest check each, passages | UI, proof | 6.4 ms (big: 73 ms) | 4.5 ms (big: 48 ms) |
| U3 | One sentence → passages, text, source, events, cold | UI | 6.3 ms (big: 70 ms) | 0.7 ms (big: 4.4 ms) |
| U4 | What changed since my cursor | UI live | 0.04 ms | 0.13 ms |
| U5 | Failing claims in a run | UI, engine | 5.9 ms | 1.4 ms |
| E1 | Have we already got this address, across 100 runs | engine, sources | 23–57 ms | 0.35 ms |
| P2 | Scan all text shown in a run for a quote | proof | 7.4 ms | same (text is in files either way) |
| W1 | One record from a cold hook process | capture | 20.5 ms (Python start alone: 12.1 ms) | 18.1 ms |
| W2 | 8 processes × 250 records | researchers | 43 ms, 2,000/2,000 kept | 389 ms, 2,000/2,000 kept |
| — | Rebuild an index from 100 run logs | — | — | 2.7 s |

What this shows: both keep every write. SQLite is faster on single lookups, but files answer every query in under 75 ms even for a run ten times normal size, and a UI server folds a run once and then tails it. Speed does not decide it. These do:

- **Git.** Two worktrees appended to the same committed log; with `merge=union` git merged them with no conflict and every line parsed (**measured**, `gt/`). Without the attribute the same merge conflicts. A SQLite file cannot be merged or diffed.
- **Existing code.** `record.py` already appends JSONL under a lock, with 37 tests and a benchmark built on it.
- **Live updates.** A byte offset is a complete cursor.
- **Where it runs.** SQLite's WAL mode needs shared memory and fails on some network mounts; claimcite's changelog records a fallback for exactly this. Loom runs in cloud sandboxes. **Untested** by us.
- Related projects split by shape: servers use a database (gb369rtl: SQLite/Postgres), skills and CLIs use files (another research agent, verified-research). Mareforma's signed SQLite graph is the costly end and we cut that (section 6).

**When to add the index:** when E1 or U1 exceeds 100 ms on a real project (by these numbers, past roughly 200–400 runs), or the UI needs free-text search across runs. It is a cache: delete it and it rebuilds in seconds.

## 3. Public interface

```python
store = records.open(start='.')            # NotAProject, SchemaTooNew
records.init(project, capture='ask', commit='none')   # capture: 'ask' | 'on' | 'off'; commit: 'none' | 'records'
records.set_consent(project, capture: bool)

# read (anyone)
store.runs() -> list[Run]                  # from run.json heads
store.view(run_id) -> RunView              # the fold: run, branches, claims with current checks, passages, sources, aliases, layout, latest report
store.get(record_id) -> dict               # UnknownRecord
store.resolve(run_id, alias) -> str | None # alias -> full id
store.passage_text(passage_id) -> str | None   # None: text deleted or no longer matches its hash
store.passages(ids, context=300) -> list[dict] # passage text with up to `context` characters either side
store.events(run_id=None, session=None, source_key=None) -> (list[Event], bad_lines)
store.find_sources(key=None, work_id=None) -> list[Source]     # across runs
store.changes(cursor=None) -> (list[dict], cursor)             # live updates
store.text(sha256) -> str
store.storage_summary() -> dict            # per run: records, text bytes, oldest text

# write: four objects, each stamps `by` itself
code = store.code_writer(component)        # add_source, add_passages, add_alias, add_check, add_event, put_text, put_report
props = store.proposals(run_id, author)    # add_claim, revise_claim, add_opinion, set_layout
person = store.person(name)                # add_check, revise_claim
engine = store.engine(run_id)              # start_run, set_stage, set_plan, add_branch, set_branch, end_run

# small values under the store lock (records.md section 3)
store.kv.get(key) ; store.kv.set(key, value) ; store.kv.next(counter) -> int

# upkeep
records.redact(text) -> (text, count)      # deterministic; Proof runs quotes through it before matching
records.migrate(project) -> MigrationReport
store.verify() -> list[Problem]
store.prune(older_than_days) ; store.delete_run(run_id) ; store.scrub(pattern) ; store.purge()
```

`RunView` is the raw fold of stored records. It is not the `View` export record, which Experience assembles from it (`records.md` section 2).

Errors: `NotAProject`, `SchemaTooNew`, `InvalidRecord` (names the field), `UnknownReference` (a claim names a passage that code never made), `UnknownRecord`, `Busy` (lock not obtained in 30 s). Every write returns the stored record.

## 4. How it works inside

```
.research-loom/
  project.json                 id, schema version, commit mode, retention days, capture consent (on | off | unasked)
  config.json                  stage → skill choices (unchanged, owned by the engine)
  .gitignore  .gitattributes   written by init
  runs/<run_id>/records.jsonl  Run, Branch, Source, Passage, Alias, Claim, Check, Layout, Report, Legacy, Removal
  kv.json                      small values (host clocks, counters, active run, stop state, heartbeat); ignored by git
  runs/<run_id>/run.json       small head for listing; a cache, rebuilt if missing or stale
  runs/<run_id>/report.md
  capture/events.jsonl         Event; path and v1 format unchanged
  capture/sources/<sha256>.txt what the agent was shown, only after `loom init`
  texts/<sha256>.txt           text Loom fetched itself; separate, because capture/ existing means consent to record
  legacy/                      untouched copies of migrated files
```

**One envelope.** Every line: `{"v":2, "t":<type>, "id", "rev", "at", "by", "writer", ...fields}`. `research.json`, `state.json` and the ledger become one thing in this sense: one envelope, one interface, one folder. Events stay in their own file because the hook does not know the run; a Run lists its `sessions`, and an Event carries `run_id` when the harness sets `<NAME>_RUN` or the project's active run is known from the key-value store.

**Current state is a fold.** A record changes by appending a full new line with the same `id` and a higher `rev`. Highest `rev` wins, ties by `at`; line order is never trusted, so a union merge is safe. Checks are never replaced: the current one per (subject, kind, by) is the latest, earlier ones stay as history.

**IDs.**
- Source `s-` + 16 hex of sha256(canonical address, text hash). One Source is one snapshot; two versions of a page are two Sources sharing `key`.
- Passage `p-` + 16 hex of sha256(text hash, start, end). Code can remake it; a model cannot invent one that resolves.
- Neither id is ever shown to an agent or a reader. An Alias record (`P12`, `S3`) per run maps a short name to the full id; the counter is `kv.next`, so parallel researchers never issue the same alias twice.
- Two researchers who fetch the same text write the same ids, so no coordination is needed.
- Claim `c-` + 10 random hex, never derived from its text, so it can survive rewording (how Proof decides a re-parsed sentence is the same claim: `records.md`, Claim). A Check records the `subject_rev` it looked at; a check of revision 1 is not shown for revision 2.
- Run `r-<utc date>-<6 hex>`; Branch `b-`; Event keeps today's 12 hex.

**Modules** (standard library only, to keep the hook's 12 ms start):
- `schema.py` field lists and `validate(record)`.
- `log.py` locked append and tolerant read from an offset, lifted from `Ledger.add` / `Ledger.events`.
- `texts.py` from `Ledger._store` / `Ledger.read`.
- `locate.py` project discovery.
- `store.py` fold, `view`, `changes`, incremental tail.
- `writers.py`.
- `migrate.py`.
- `upkeep.py` verify, prune, delete, scrub.

**Worktrees and parallel researchers.** Ignored files do not travel between worktrees. `locate.py` uses `git rev-parse --git-common-dir` (**measured**: returns the main checkout from a linked worktree), so all worktrees of a repo write to one store; `<NAME>_HOME` overrides. Parallel writers append under `flock`. A host with no project folder (a notebook, a server process) passes `project=` or sets `<NAME>_HOME`; with neither, the store is made in a fresh temporary folder and the first result says where. There is no in-memory store: a process with no writable disk at all cannot run Loom, and the error says so.

**Git.** Default `commit: none`: `init` ignores the whole folder, as today, because questions, addresses and page text may be private. `commit: records` commits `project.json`, `config.json`, `runs/*/records.jsonl` and `report.md` with the union attribute, and still ignores `capture/`, `run.json` and any index. Passages carry their own text, so committed records show the cited words without the full page.

**Who may write what.**
1. `by` is stamped by the writer object and is not an argument.
2. `Proposals` has no method for Source, Passage, Alias, Event, Report or a code Check.
3. `add_claim` rejects evidence that names a passage code did not create; `set_layout` stores the agent's blocks as given, and only a code Check (`layout_valid`) says whether they are used.
4. A code Check must name its `checker` and version.
5. A test parses `src/` and fails if any module outside an allow-list calls `code_writer`, or if any harness tool module imports it.

**Honest limits on tampering.** These rules stop a model from writing a code result through Loom. They do not stop a process with a shell from editing the files. `verify()` catches accidents and clumsy edits: bad lines, broken references, text that no longer matches its hash. A Report stores a digest of its run's records and cited text, so anyone holding the folder can confirm a shared page matches them; it says nothing about whether they were honest before the run closed. Only a copy outside the agent's reach (a pushed commit) dates them. No signatures and no hash chains.

**Live updates.** `changes(cursor)` returns the lines added since an opaque cursor (file sizes plus a generation number that changes when a file is rewritten). The UI server polls it (0.04 ms **measured**) and pushes to the browser. No file-watching dependency.

**Consent.** `project.json` holds `capture: on | off | unasked`. The capture hook writes an Event only when it is `on`; every other record type is written whenever a run exists, because the user asked for that run. `init(capture=...)` and `set_consent` are the only writers (`05-harnesses.md` 3.6).

**Redaction, retention, deletion.** `redact()` and `clean_url()` run on every string before hashing or writing, now including claim and report text.
- `prune` deletes text older than the project's setting and appends a `Removal` record; Proof then reports `could_not_check: text_deleted`, never a miss.
- `delete_run` removes the run folder, its sessions' events, and text no other run uses.
- `scrub` deletes matching text files and masks matching fields by rewriting the logs under the lock.
- Limits to state in the UI: redaction is pattern-based and misses personal data; anything already committed stays in git history.

## 5. Needs and gives

- **Engine**: writes Run and Branch (`store.engine`) and its code Checks; reads `view`, `find_sources`.
- **Sources**: `put_text`, `add_source`, `add_passages`, `add_alias`, `add_event`; the key-value store; reads `find_sources` to skip a repeat fetch.
- **Proof**: reads `view`, `passage_text`, `events`, `resolve`; writes Check (code) and Report; relays Claims and opinions through `proposals`.
- **Harnesses**: hooks call `add_event`; tools expose only `proposals` and reads; the key-value store holds stop state and the heartbeat.
- **Experience**: `runs`, `view`, `passages`, `changes`, `storage_summary`, `events(source_key=...)`. These are the only read calls the app and page use.

Whether a sentence cites by footnote or by alias changes nothing here: `Claim.evidence` holds full passage ids either way. A final Report is written by the `report` operation, or by the Stop rules' last allowed stop when the agent never calls it (`05-harnesses.md` 3.1).

## 6. Reuse

`record.py` (`Ledger.add`, `_store`, `read`, `events`, `find_ledger`, `unreadable`) moves into `log.py`/`texts.py`; `Ledger` remains as a thin wrapper so hooks and tests are untouched. `redact.py` unchanged. `atomic_json` from `skills/research-loom/scripts/project_config.py` for `run.json` and `project.json`. `audit.canonical` supplies `Source.key` (to be owned by Sources). `research_data.validate` becomes the pre-migration check. Libraries: none. Not taken: mareforma's signing and transparency log.

## 7. Failures and what the user sees

| Case | Shown |
|---|---|
| Unreadable line in a log | Line skipped, counted; "N records could not be read" on the run |
| Text file gone or altered | `could_not_check: stored_text_changed` or `text_deleted` |
| Lock not obtained | Hook exits 0 and logs once; never blocks the agent. Coverage shows a gap |
| Store written by a newer Loom | Refuses to write, reads what it understands |
| Claim cites an unknown passage | Proposal rejected with the reason; the model may retry |
| Migration meets an unknown shape | Stops before writing; originals untouched |
| Committed log conflicts (attribute missing) | `verify` says so and gives the one-line fix |

## 8. Tests

- Fold: any shuffle of a log's lines gives the same state (property test). This is what union merge relies on.
- Eight processes, 2,000 records, none lost, for records and events.
- Two worktrees write one store; two branches merge with no conflict.
- Migration on the real fixtures `evals/evidence/live` and `matched-treatment`, plus the `edge/*-before*.json` files: each old file is rebuilt identically from the new store. **Measured** with the earlier mapping: 162+205 and 85+149 values, all four files identical. The mapping of old "supported" has since changed (next line), so this must be re-run; it should hold, because the old value is kept whole in `Claim.legacy`.
- No old "verified" or "supported" becomes a Check of any kind, by code or by model. It becomes `Claim.legacy` (`records.md` 4.6), and the old file is still rebuilt identically from it.
- Writer rules: the source-parsing test; a proposal can never yield `by: code`.
- Delete, then search the folder for a planted secret: zero hits.
- **The test that would prove the idea wrong:** generate a 500-run project and time U1, U2, U3 and E1 through the real interface. If U2 or U3 exceeds 100 ms at normal run size, or flock loses a record on the cloud sandbox's filesystem, files alone are not enough and the index (or SQLite as truth) comes forward.

## 9. Build slices

The cross-component order is `build-order.md`. This component's parts, with the slice they land in:

1. **Store core** (slice 1): envelope, log, texts, fold, `open/init/view/get`. Done when the Ledger's 37 tests pass through the wrapper and the fold test passes.
2. **Writers, rules, aliases, key-value store, consent** (slice 2). Done when the writer tests pass and Sources and Proof can write a full synthetic run.
3. **Listing, `changes`, worktree discovery** (slice 5). Done when a tailing reader sees every record from eight writers, in order per writer.
4. **Upkeep** (slice 5): verify, prune, delete, scrub, report digest. Done when the planted-secret test passes.
5. **Migration** (slice 11). Done when the fixtures rebuild identically and `<name> migrate` runs twice with the same result.
6. **Index, only if the 500-run test demands it.**

## 10. Settled, and still open

Settled in `records.md` and `decisions.md`: every field this plan asked for (Source `key`, `text_sha256`, `fetched_at`; Passage `start`, `end` inside `position`; Claim `rev`, `branch_id`; Check `id`, `subject_rev`, `checker`; Event `run_id`; Run `sessions`); the `Legacy` and `Removal` records; Run and Branch written by the engine; old "supported" claims migrated as unreviewed legacy, not as a reviewer's opinion.

Defaults that apply unless the owner says otherwise:
1. Records are not committed to git (`commit: none`); `<name> init --commit records` is one flag away.
2. Page text is kept until the user prunes, and `init` says so.
3. Windows uses `msvcrt.locking` in place of `flock`. **Untested.**

Untested assumptions: flock on network mounts; Windows; behaviour past 100 runs; real (not synthetic) record sizes once Sources decides how many passages it cuts per source.
