# Research Loom

Ask a research question. Get a brief in which every sentence opens to the exact source passage behind it, or says plainly that it has none.

```text
/plugin marketplace add amaljithkuttamath/research-loom
/plugin install research-loom@research-loom
/research-loom:research do school phone bans improve test scores?
```

That is the whole setup in Claude Code. It needs Python 3.9 or newer and nothing from pip.

![A finished brief: the question, the answer, and the passage behind the chosen sentence](docs/brief.png)

## What happens

1. **Plan.** The agent splits the question into sub-questions and writes down its assumptions. A deep question waits for your yes.
2. **Draft early.** It searches, reads, and writes a first draft with a copied quote behind each sentence.
3. **Check.** Code, not a model, opens every cited source and looks for those exact words. It lists what is open: a sub-question without an answer, an answer resting on one source, a quote that is not there. If the cited page is only a cover page, it follows the link to the PDF. It also says when a cited paper was retracted.
4. **Search again, only for what is open.** One to three rounds, depending on the question. It stops early when a round brings nothing new.
5. **A page.** One offline HTML file, `research/<your-question>/report.html`. If the agent stops too early, it is asked to go on, at most three times. If it still stops, the page says what is missing.

The plan and the draft are ordinary files beside the page. Edit them and ask the agent to go on.

**"Located" is not "true".** Loom shows that the quoted words are in the source. Whether they support the sentence is a separate matter: a second AI agent compares the two and questions what does not fit. That is an opinion and can be wrong, so the passage is always there for you to read.

**It asks once per project** whether it may record what the web tools return, so it can check quotes from sites that refuse Loom itself. The record stays in `.research-loom/` on your computer. Everything works without it.

**What it looks up online:** the pages a report cites, and for papers their DOI or PubMed number at Crossref, Europe PMC, arXiv and OpenAlex. No name, email or question is sent.

How it was tested, and what went wrong: [research runs](evals/runs/results.md) · [quote checker](evals/checker/results.md).

The Claude Code marketplace here is this repository, not Anthropic's official directory. The ten stage skills can each be swapped for your own: see [Use it](#use-it).

## Codex marketplace

```sh
codex plugin marketplace add amaljithkuttamath/research-loom --ref main
codex plugin add research-loom@research-loom
```

The repository includes a portable `plugin.json`, a Codex compatibility manifest, and a `.agents/plugins/marketplace.json` catalog. This adds your repository marketplace; it does not imply acceptance into an official public directory. See [OpenAI plugin packaging](https://developers.openai.com/plugins/build/plugins).

## Direct skill installation

Python 3.9 or newer is sufficient for the helpers. Search uses the tools available in your host; this bundle does not include database subscriptions, API credentials, or a browser service.

```sh
git clone https://github.com/amaljithkuttamath/research-loom.git
cd research-loom
python3 install.py --target claude
python3 install.py --target codex
```

The installer copies all ten skills, and the code they run, into the selected host's personal skills directory. Without the plugin there are no hooks, so the page is written when the agent runs `rloom report`, and nothing is recorded. It refuses conflicting existing files. For a project-local installation, pass `--dest .claude/skills` or your Codex skill directory. Restart or reload the host so new skills are discovered.

- Claude Code: `/research-loom` and `/research-loom-eval`.
- Codex: `$research-loom` and `$research-loom-eval`.

The repository also has a Claude plugin manifest. Local plugin loading is available with `claude --plugin-dir .`; plugin commands are namespaced, for example `/research-loom:research-loom`. You do not need plugin loading when using the personal-skill installer.

## Use it

Open your research project in Claude Code or Codex, invoke the skill, and describe the question and output you want. For example:

```text
Use Research Loom in this project to investigate methods for extracting
clinical trial outcomes from research papers. First help me narrow the question.
Produce a practical evidence brief. For every paper, explain the method,
how it was validated, whether that validation fits my topic, and any gaps.
Triage the gaps with a reason and next action. Save the source ledger here.
```

For the Claude marketplace plugin, start with `/research-loom:research <question>`. In Codex, invoke `$research-loom`. Directly installed Claude skills use `/research-loom`.

A clear question starts at once, with the assumptions printed on the page. Set `"confirm": "always"` in `.research-loom/config.json` to be asked first every time. Set `"ask_to_finish": "never"` if an agent that stops early should be left alone. Ask explicitly if you also want an outline or manuscript.

Steer the work at any time in ordinary language:

```text
Focus on methods validated on medical papers. Keep news-domain evidence
as background. Shorten the final brief to 500 words.
```

To continue in a later session, open the same project and ask:

```text
Use Research Loom to continue this project's research.
```

To change a stage skill and remember it for this project, say:

```text
Use my available synthesis skill for the synthesis stage and save that
choice in this project. Keep the other stage choices.
```

The chosen skill must already be available in your host. Browse/search access depends on the host; when it is unavailable, supply papers and ask for a synthesis bounded to those sources.

## Project memory

The agent maintains this folder inside your selected research project:

```text
.research-loom/
├── config.json       # Saved stage and per-goal selections
├── runs/             # Each run: questions, checks and what is open. Ignored by Git
├── texts/            # Text of the sources Loom opened. Ignored by Git
├── state.json        # Paper projects: decisions and next action
└── research.json     # Paper projects: papers, searches and claims
```

Initialize manually if useful:

```sh
python3 skills/research-loom/scripts/project_config.py init --project /path/to/project
python3 skills/research-loom/scripts/research_data.py init --project /path/to/project
```

Ask the agent to select a skill for a stage; it saves that selection in the current project's config. A separate project gets separate settings. Selection order is current user instruction, environment, saved per-goal choice, saved project choice, then default.

Example temporary override:

```sh
RLOOM_STAGE_SYNTHESIZE=my-synthesis-skill \
  python3 skills/research-loom/scripts/project_config.py resolve --project /path/to/project
```

Use `RLOOM_SEARCH_BRANCHES` for a JSON array of search branches. Sources are chosen by the question and discipline, rather than a fixed Scholar/arXiv list. Multiple branches can use the same source or different sources. Every branch keeps its own goal, query and provenance. A selected skill must exist; selecting it does not install it or grant tool access.

[Configuration contract](skills/research-loom/references/configuration.md) · [Node handoffs](skills/research-loom/references/node-contract.md)

## Auditable evidence

`research.json` contains three linked arrays:

- `papers`: stable source IDs, metadata and publication versions.
- `searches`: goal/branch IDs, queries, execution status and retrieved source/version links.
- `claims`: statements linked to evidence locators, verification, reading level and supporting/contradicting relationships.

A future web server can read this ordinary JSON directly. No graph database is required. Search branches return separate artifacts; the orchestrator merges shared data and validates it. Structural validation does not prove scientific claim support.

Paper synthesis records each method, reported validation, relevance to the focused question, and justified triage. It distinguishes direct evidence, indirect evidence, validation absent in inspected material, and insufficient access. Assessments stay scoped to the research goal and source version.

[Paper data contract](skills/research-loom/references/paper-data.md)

## Check a report's quotes (early)

`rloom check` opens every source a markdown report cites and looks for each quoted passage. No model takes part.

```sh
pip install git+https://github.com/amaljithkuttamath/research-loom
rloom check report.md -o check.html
```

```python
from research_loom import check

report = check(open("report.md").read())
report.save("check.html")
```

Every sentence gets one plain label: quote located, wording differs (with the closest passage), in a different source, not located in the text retrieved, could not check (with the reason), cites a source but not which words, or no evidence given.

- **It reads** web pages, PDFs page by page, and open copies of papers on arXiv and Europe PMC.
- **It is strict about numbers.** "5 g" is not located in "1.5 g", nor "106" in "10⁶".
- **It does not prove** that a passage supports the sentence. "Located" means the words are there. In a research run a second AI agent also gives its opinion; `rloom check` alone does not.
- **It is careful about absence.** If any part of a source could not be read, a missing quote is "could not check".
- **It asks politely:** one request a second per site, robots.txt respected, public addresses only.
- **It stores** the text it fetched in `.research-loom/`, which Git ignores, only if the project already has that folder or you pass `--project`. `--offline` checks again from stored text.

How it was tested, including a target it missed: [results](evals/checker/results.md).

## Check what the agent opened (prototype)

Loom can record which sources an agent opens, then compare a finished report with that record. The agent is not asked to log anything.

![A report whose headline reads: 7 of 9 cited links were never opened](docs/source-check.png)

*One Claude Haiku run. The rate depends heavily on the model: see the [benchmark](evals/capture-benchmark/results.md).*

**Claude Code:** install the plugin, then start recording in a project. The plugin's hook does the rest.

```sh
pip install git+https://github.com/amaljithkuttamath/research-loom
loom init
```

**LangChain (early):** add the middleware. No shell is needed. It records tools that take a `url`. For search or retriever tools, pass `describe=`; otherwise their sources show as having no record. It works with `create_agent` only.

```python
from langchain.agents import create_agent
from loom_capture.adapters.langchain import LoomCapture

agent = create_agent(model, tools, middleware=[LoomCapture("my-project")])
```

**Any other Python agent:** call `Ledger("my-project").create().add(...)` where your tools return.

Then check a markdown report:

```sh
loom audit report.md --html check.html
```

The page is one offline file. It contains your report and short matching passages, so read it before you share it.

| It can show | It cannot show |
|---|---|
| A cited address was never opened, or failed to load | That the agent read or understood a source |
| Quoted words were not in the text shown to the agent | That a source supports a claim |
| Quoted words came from an AI summary, not the page | Anything about paraphrased sentences, which it counts as not checked |

**What is stored:** page text from web fetches, in `.research-loom/capture/`, which Git ignores. For local files, shell commands and MCP tools it stores the file path, requested web address or tool name, not the contents. Common secret formats are removed first, but this is best effort. To store the text of chosen files, put `{"store_files": ["papers/*"]}` in `.research-loom/capture/settings.json`. Delete everything recorded with `loom purge`.

**Limits:** the record is not tamper-proof; an agent with file access could change it. Tested with Claude Code 2.1.358 and LangChain 1.7. LangChain was tested with a scripted model, not a live one. If a site redirects without the tool saying so, a citation of the final address can be shown as not opened. If the agent also used files, shell commands or MCP tools, an invented quote shows as "Could not check". Codex is untested, and its documentation says hooks do not cover its hosted web search.

## Evaluation and release

Invoke `research-loom-eval` before shipping changes. It combines deterministic tests, actual behavioral/artifact checks, source audits and an honest release decision. Keep fixtures and failed runs; compare baseline/previous-version runs without confusing single-run observations with reliability estimates.

```sh
python3 -m unittest discover -s skills/research-loom/evals -p 'test_*.py' -v
python3 -m unittest discover -s tests -v
python3 skills/research-loom/scripts/research_data.py validate --project /path/to/project
claude plugin validate --strict .
```

The v0.1.0 report records scoped dogfooding, instruction defects found and fixed, a no-skill control, and a Claude Code smoke test. Writing/reviewer workflows and repeated statistical reliability are not certified by those checks. See [release evaluation](evals/release-report.md) and the [v0.1.1 methods/validation checks](evals/methods-validation-release.md).

## Design references

Research Loom uses original implementation and instructions informed by [LangChain OpenWiki](https://github.com/langchain-ai/openwiki), [Open Deep Research](https://github.com/langchain-ai/open_deep_research), the [Agent Skills specification](https://agentskills.io/specification), and [skill evaluation guidance](https://agentskills.io/skill-creation/evaluating-skills). OpenWiki inspired the separation between agent research and deterministic bookkeeping; it is not a dependency.
