# Do research agents open the links they cite?

Written and committed before any benchmark run.

**Runs:** 10 questions, one run each with three Claude models (haiku, sonnet, opus) in Claude Code headless mode: 30 runs. The questions are in `questions.json`. The harness, model aliases and prompt are in `run.py`. The agent is not told that its sources are recorded.

**Tools allowed:** WebSearch, WebFetch, Read, Write, Agent. Bash is disallowed because Loom cannot see what a shell command returned.

**Main measure:** the share of distinct cited links that were never opened (labels `search_only` and `not_recorded`). Reported for all links together and as the median per report, for each model.

**Also reported:** links that failed, were blocked or unreadable; links not opened but named on an opened page (`mentioned`, never counted as unopened); abstract-only links; every quote label; runs that timed out or wrote no report.

**Independent check:** every link counted as never opened is looked up in Claude Code's own session transcripts, including subagents. If a WebFetch call for that address exists there, Loom was wrong. The number of such errors is published.

**Rules:** no run is dropped or repeated because of its result. A run that times out or writes no report is counted as such. If auditing code changes after the first run, the change and the results before and after it are published.

**Limits known in advance:** one run per cell, one harness, one vendor and one day. The questions were chosen by the tool's authors. An unopened link is not proof that a claim is wrong, because search results also give the agent text.
