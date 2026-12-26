# Trial: how agents attach evidence (24 real runs, 3 questions, small and mid model, one vendor)
Raw files: the session's working files (not kept) (PROTOCOL.md, runs/, score.json)

| small / mid model | plain | footnotes asked for | quotes added after by a second agent | passage IDs |
|---|---|---|---|---|
| All sentences with evidence (automatic count) | 5/76, 10/60 | 23/50, 44/59 | 11/76, 32/60 | 40/72, 51/68 |
| Quote found in source | 6/6, 8/11 | 26/28, 55/58 | 11/11, 45/51 | by construction |
| Evidence fully supports claim, hand-read | - | 9/12, 9/12 | 7/9, 9/9 | 10/12, 12/12 |
| Invented quotes | 0 | 0 | 0 | 0 |
| Mean cost USD | .05, .37 | .06, .54 | plain + .04, .47 | .05, .44 |

- Footnotes need one prompt sentence and no server: 6/6 runs complied (small sample; buried in a long skill or session is untested).
- Passage IDs did slightly better, but with the agent's own web reader removed. Whether agents would choose Loom's reader when their own is available was NOT tested. Difference 22/24 v 18/24 could be chance. The raw file is unreadable without rendering.
- Adding evidence afterwards suits finished reports; good with the mid model, poor with the small one.
- All 4 "not found" results on new reports were checker faults: one PDF page with no extractable text among good pages (so completeness must be judged PER PAGE), and a quote paired with the wrong link. Older small-model reports had 3 real errors: two altered quotes, one wrong source.
- A five-word minimum rejected genuine short quotes. A strict footnote pattern accepted 75/84, a lenient one 82/84.
- The harness's own web reader tells agents to keep quotes to 125 characters; typed quotes ran 10-19 words, passages about 50.
- Weak evidence was mostly thin or partial, not irrelevant.
Coordinator's suggestion, not a decision: footnotes and passage IDs are two ways in to the same Passage record, so everything after that point is one pipeline.
