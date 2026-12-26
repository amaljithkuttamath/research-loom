# Stage: review

The words are in the sources. Now someone who did not write the report checks whether they say what the sentences say. You know what you meant, so you are the wrong reader.

1. Start one separate agent with a fresh context (a general-purpose subagent). Run it in the foreground and wait for it: if your turn ends first, the user gets an unfinished answer. Give it only this, with the command and the run id that `rloom status` printed, and nothing about your reasoning or what you expect:

   > In the folder <project folder>, run `rloom review-tasks --run <run id>` and do exactly what it prints. Use no other tool than Bash, and do not search.

2. When it is done, run `rloom status`. It lists the sentences the reader questions.

Do not answer the review yourself. Only if you have no tool that starts another agent, run `rloom report`; the page then says that support was not reviewed.

A review can only raise questions. It never certifies the report.
