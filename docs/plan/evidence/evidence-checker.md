# Evidence: quote finder trial (one machine, one day, mostly English; quotes not written by agents)
283 true quotes from 124 URLs, 283 altered twins, 59 invented. Rules frozen before A; repaired; refrozen; B is fresh URLs.
| Rules, set | True found | False "not found" | Could not check |
|---|---|---|---|
| Original, A (153) | 108 | 28 | 17 |
| Original, B (130) | 112 | 16 | 2 |
| Repaired, A (tuned) | 134 | 1 | 18 |
| Repaired, B (fair test) | 125 | 3 | 2 |
- Altered/invented under repaired rules (342): 315 caught, 26 unchecked, 1 accepted ([74] -> [77], markers are stripped).
- Landing pages: 7 of 9 quotes that are in a linked PDF came back "not found". Worst hole. Untested idea: follow the page's PDF link once.
- Causes: spaces left by removed tags, CJK word edges, [3] markers, superscripts, script-built pages. Current repo audit.py shares the tag-space and word-edge flaws (missed 28 of 95 true quotes on HTML pages, some because text was not served).
- False accusations A/B when a rule is removed (1/3 with all): ignore spaces 19/13; rejoin hyphen breaks 10/13; strip citation markers 6/3; other versions 1/4. No effect: trying twice, PDF "most pages", short-page/bot check, 20k-char paper cutoff (last two cheap insurance).
- pypdf = pdfium (1 of 83 missed each); trafilatura worse (13/10): drops text.
- 12 of 121 URLs refused this machine; real rate higher (about 10 sites dropped). Europe PMC rescued open papers.
- 25 quotes: 10, 13, 30 s.
- Recommendation: no "Not found" verdict. "Wording differs" (overlap >= 30%, threshold picked after seeing data: 222/258 altered, 0/57 invented, 0/7 landing) beside the closest passage; else neutral "Not located in the text retrieved". Any HTTP failure = could not check. Count quotes located, not claims; always show the passage.
- Code: swarm/checker/check_v2_frozen.py, A/B/C.json, A3.out, B2.out, C.out, abl.log, timing.log.
