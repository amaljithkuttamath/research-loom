# Comparison with 16 similar projects

Read on 2026-12-26 from shallow clones. **Nothing was run**, so this describes code and the projects' own documents, not observed behaviour. Five readers each took one area; the claims marked † were checked a second time against the code or by a test. Stars were not treated as evidence.

Projects: hyperresearch, Auto-claude-code-research-in-sleep (ARIS), AI-Research-SKILLs, gpt-researcher, open_deep_research, dzhng/deep-research, STORM, Ai2 ScholarQA, grounded, lit-review-skill, citation-check-skill, OpenDraft, AI-Scientist-v2, PaperTeam, auto-researcher (OpenAGS), latex-arxiv-SKILL.

## What it changed about our position

- **hyperresearch is the closest.** It researches and checks citations inside Claude Code and Codex. Its quote gate accepts a match in any stored note, not the one cited †, and its citation review is only required if the agent marked that step done †.
- **grounded already ties each sentence to a quote that code checks** †, more strictly than ours on numbers and signs. It relies on the agent running its scripts.
- So "code-checked passages per sentence" is not new. What we did not find together: a check that does not depend on the agent, a record of what the agent was shown, named reasons when something could not be checked, and following a landing page to its PDF. We have not built these yet.

## Taken now

| Idea | Seen in | Step |
|---|---|---|
| A quote may not cut off a sign, decimal, percent or unit. Our checker accepted 7 of 7 such changes † | grounded | 1 |
| Put each fixed fault back once to prove a test catches it | lit-review-skill | 1 |
| A link with no quote is its own state, not "cited nothing" | our own gap | 1 |
| Prove a hook's message reaches the model. One project's reminder never did † | hyperresearch | 2 |
| Record from the store whether the loop was followed | hyperresearch | 2, 7 |
| Look briefly before planning | gpt-researcher, early open_deep_research | 2 |
| Ask once when a run stops unfinished | hyperresearch (on Codex) | 3 |
| Retraction lookup early, with expressions of concern | grounded, lit-review-skill | 3 |
| Search tools may return full text, including private files | gpt-researcher, STORM | 4 |
| Record subagents through a callback, since they do not inherit middleware † | read in deepagents | 4 |
| Notes to a running agent; the draft visible while it works | PaperTeam, Co-STORM, ScholarQA | 5 |
| A public sample before the install line; Markdown and BibTeX export | hyperresearch, gpt-researcher | 5 |
| The reviewer must account for the whole sentence | grounded | 8 |
| Recompute result numbers from the author's file | PaperTeam † | 10 |
| Stored screening decisions; a real paper workflow | our own gap, PaperTeam | 10 |
| Installable search add-ons | gpt-researcher | 11 |
| Experiments in three parts; "did not match" is a valid finish | auto-researcher | 14 |

## To be tried before keeping

| Idea | Test | Step |
|---|---|---|
| Search text the project already holds | 10 follow-up questions, 20% fewer fetches, no loss of support | 5 |
| Count copies of one article once | 30 pairs of copies, 30 of separate articles; catch 24, merge none wrongly | 6 |
| Short table cells | Readers faster, no more errors, no misleading clip | 6 |
| A model names what is missing | Coverage rises at equal cost | 7 |
| Restore every cited passage before writing | 20 fixed runs, with and without | 7 |
| "Shares no key words with the sentence" note | 8 in 10 flags judged weak by a person | 8 |
| A 25-case screen that can only reject a reviewer | Failing it predicts failing the large test | 8 |

## Left out, and why

- Sixteen fixed steps, triple drafts, four critics, compulsory cross-vendor review: no controlled comparison found that they help.
- Section-by-section review of papers: PaperTeam's own test found no reliable gain at 33 times the calls.
- Mind map, chat with the report, comparing two runs: no evidence, and nothing earlier needs them.
- Copying code from AI-Scientist-v2: its licence restricts use †.

## Warnings for our own test

- gpt-researcher's repository holds three saved runs on recent topics. The plain agent won all three (0.833 to 0.583, 0.786 to 0.702, 0.821 to 0.643) and the benchmark page does not mention them †. We publish every run.
- That test counted outer steps as equal and did not count model calls inside the research tool. We count them.
- hyperresearch's 77.7 is self-reported, on 10 tasks, for its hosted version.

## What held up

Drafting, listing what is weak and searching again: none of the four research-loop projects re-checks its finished report against sources. Also: one writer rather than parallel section writers, the next step worked out from stored records, "could not check" kept apart from a miss, a fixed backend with a flexible view (nobody else does this, so there is no evidence either way), and running experiments only after launch.
