# Harness tests: what was actually run (one run per scenario; shows the mechanism works, not how often)
Scripts and logs: the session's working files (not kept)

- Claude Code Stop hook: blocks, reason reaches the model, model fixes the report, stops after two asks. Input lists background_tasks.
- "Was a report written this session?" is unreliable: transcript Write/Edit misses reports written through Bash; file times also catch a person's edits and wrongly blocked an interview question twice. Chat-only reports are missed by both.
- A twice-per-session limit is wrong: a second report would never be blocked.
- PostToolUse on Write|Edit: 10 lines, no session detection, but Bash writes bypass it and it has no limit of its own.
- LangChain after_agent can jump back to the model in 4 lines, only with can_jump_to=["model"]; without it the run silently ends. LangGraph check node: 4 lines. Scripted models.
- MCP: an 11-line server; Claude Code called `check` unprompted and fixed the text. One tool is enough to check, not to read papers. It must accept text.
- Codex CLI 0.180.0 runs without an account against a scripted local model. The same stop_hook.py worked unmodified. Untrusted hooks are skipped with no warning. No background_tasks in its input. MCP tool needs pre-approval in `codex exec`. Real model untested. Hosted web search is not hooked. Skills load from .agents/skills (docs only).
- Proposed, untested stop rules: watch one known report path; two asks per turn; remember the hash of a report it gave up on; say that chat-only reports are not covered.
