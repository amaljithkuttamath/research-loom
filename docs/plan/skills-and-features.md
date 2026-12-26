# Skills and features: where everything goes

Added 2026-12-26 after the owner asked what happened to the existing skills. The joined plan had folded all ten into new stage files in one sentence, named only one of them, and left the paper-writing path without a run kind of its own. This file corrects that. Where it differs from another file in this folder, this file wins.

## The ten skills stay

Each keeps its name, can be called on its own, and can be swapped for one of yours. A skill says **how** to do a stage. Code still decides what counts as evidence, so a swapped skill cannot loosen a check.

| Skill | Engine stage | What it keeps doing | What the backend adds |
|---|---|---|---|
| `research-loom` | the whole run | Starts or resumes a project and picks the next stage | `status` works out the next step from stored records |
| `research-loom-interview` | `frame` | Asks up to three useful questions at a time | Quick runs skip it and print their assumptions |
| `research-loom-narrow` | `frame` | One precise question per goal, with scope and exclusions | Records whether you confirmed it |
| `research-loom-search-plan` | `plan` | Picks sources, search terms and when to stop, including searches for contrary evidence | Splits the work only when question and budget allow |
| `research-loom-search` | `research` | Runs the searches and follows references | Records what was opened; reads PDFs; tries other versions |
| `research-loom-synthesize` | `answer`, `audit`, `fit`, `write` | Merges findings, method and validation notes, disagreements, gaps | The loose-ends list drives the next search |
| `research-loom-outline` | `outline` (paper runs) | Paper structure, with each section tied to claims | Claims carry their evidence into the outline |
| `research-loom-draft` | `draft` (paper runs) | Drafts sections without inventing results; LaTeX if you use it | Every sentence is checked like any report |
| `research-loom-review` | `review` | Reviews a manuscript, checks venue rules, answers reviewers | Starts from the loose ends, not from a blank page |
| `research-loom-eval` | release only | The gate before shipping changes to Loom | Runs the pass bars in `build-order.md` as well |

## Behaviour the joined plan dropped, now restored

1. **Swapping a skill.** The order stays as today: what you just said, environment, the goal's choice, the project's choice, the default. A chosen skill that is missing stops that stage and asks. `config.json` keeps its current stage names, and the engine uses the table above to find the skill for each stage. `guide(stage)` returns the chosen skill's text, so this also works over MCP and in Python where the skill's file can be read.
2. **Several goals in one project.** Goals stay in `config.json` with their IDs, priorities and own choices. Each goal gets its own run (`Run.goal_id`), because one run answers one question.
3. **Writing a paper.** Run kind `paper`, starting from any of: a finished brief, your own result files, or an existing manuscript. Order: outline, you confirm it, draft, check, review, then revise and check again at most twice, then back to you with what is still open. A revision never inherits the old check, and numbers it adds are listed. Results you do not have yet are marked `[pending]`. Numbers from result files are recomputed by code; settings are checked against the config file. For LaTeX, Loom checks the prose and says which parts it could not read. Reviewer comments are kept one by one with the change made, or "author must decide". The skills' rules on ethics approval, invented results and submission are unchanged.
4. **Method and validation notes.** They are recorded from step 2, as today. They stay behind the "show unmeasured opinions" switch until step 9 tests them.
5. **Systematic reviews.** Every candidate paper gets a stored include or exclude decision with a reason, so screening counts come from records.
6. **Resuming.** `status` with no arguments picks up the active run. A changed question marks the work that depended on it stale and deletes nothing.

One deliberate change: today Loom confirms the question before every search. The plan confirms only for deep runs. A project can set `confirm: always` to keep today's rule.

## Research workflows, and the step each arrives in

| Workflow | In Loom | Step |
|---|---|---|
| Deep research | The research loop; separate researchers when it splits | 2, 10 |
| Literature review | Literature review, with screening records | 10 |
| Review a paper or draft | Critique with severity and a revision plan, using `research-loom-review` | 10 (added) |
| Paper against code | The same, in both directions | 10 |
| Compare | Comparison table | 6 |
| Draft | Paper runs | 2 as skills, 10 with every sentence checked (added) |
| Summarise | One source in, a short summary with its passages out | 5 (added) |
| Replicate | Replication plan; running it is separate | 13 plan, 14 run (added) |
| Training recipes | Recipes tied to the paper, data and code they came from | 13 (added) |
| Autoresearch | A bounded experiment loop | 14 (added) |
| Session log | Already covered: every run is stored and can be listed | 5 |

## Added steps

**Step 13. Replication plans and training recipes.** Loom reads the paper and its code and writes what would be needed to repeat a result, with each detail marked stated, inferred or missing. Nothing is run. Pass bar: on 5 papers with public code, a person who knows the paper agrees with at least 80% of the stated details, and none is invented. Rethink if people find a plain agent's plan just as good.

Recipes have their own bar: each one links a result to the data, settings and code that produced it. Still to settle by test: the hard part is finding what is *missing*, so Loom and a plain agent are scored on gaps caught and details invented. If Loom does not win, step 13 ships as a skill.

**Step 14. Running experiments,** in three parts:
- **14a. Run one command and record it.** You approve the command, folder, image, network, time limit and cost. Loom starts the run itself: a container, no network during the run, no keys or environment variables from your machine, inputs read-only, one output folder, and limits on memory, processor and time. It stores the code version, inputs, outputs, seeds, exit code and full log. A money cap is claimed only where the provider enforces one. A run the agent did by itself is labelled "reported by the agent, not run by Loom".
- **14b. One replication.** Needs step 13. The success rule is fixed before the run, and "did not match" is a valid finish. The earlier bar, "result repeated", rewarded tuning until it matched.
- **14c. Change, measure, keep.** For improving something, never for replication. Every try is shown, and the winner is run again on fresh seeds or held-out data.

Pass bar for all three: every reported number traces to a stored output.

Both come after launch. They need code execution, which is a different kind of risk from reading, and nothing earlier depends on them. Whether they belong in Loom at all is owner decision 8.

All step numbers and pass bars here are proposals; none has been tested.
