---
description: Research a question and get a brief whose every sentence opens to its source passage
argument-hint: your question
---
Research this question and finish with a page the user can check: $ARGUMENTS

Do this before any search, because Loom can only check a run that it started:

1. Load the `research-loom` skill. It explains the whole run.
2. Run `python3 "${CLAUDE_PLUGIN_ROOT}/src/rloom.py" start "<the question>"` from the user's project folder.
3. Follow the stage it prints, and run `status` after each one, until it says `check`. Then run `report`.

An answer written straight into the chat is not finished work here: the user asked for the checked page.
