# Explore the context layer with one question

Use this whenever the learner asks to investigate agent context, including after an install-first run. No lesson
check or teach-back is required. Explain the question's data in one or two lines, then let the learner choose the
question. A useful example is: "Who gained the most places from qualifying to the race in 2025?"

## A fair comparison

1. Check `bin/f1 status`. If raw Fivetran data is newer than the dbt build, ask whether to refresh first; on yes,
   run `bin/f1 refresh`. State the actual coverage and whether document search is current.
2. The context-on chat must be opened in the tutorial folder. Before using answers, call its `get_identity` and
   verify `F1T_DEMO`, the tutorial's agent user and analyst role, and `context: on` (use the configured prefix).
   If this chat's server is absent or fails identity, do not substitute `bin/f1 sql` or another installation's
   server for a live agent comparison. Help open the installed tutorial folder as a project, trust it if prompted,
   and continue there.
3. Record the exact question, then run `bin/f1 experiment --start` **before either agent answers**. If an answer
   was already given, say that it is useful background but cannot be counted as a blinded comparison. Start both
   sides fresh. Use the same question verbatim, same modeled data and the same Snowflake read-only user.
4. In the context-on chat, call `get_context`, then the relevant `run_sql` or `search_documents` tool. Show the
   result, SQL, source links when documents are used, and any limitations. Read the context rule that shaped the
   SQL. For qualifying versus race results, main Qualifying and Race have different session keys; connect through
   meeting_key and match the driver identity to the Race entry. Note that qualifying position need not include a
   later grid penalty.
5. Open a **separate** chat in `analyst-no-context/`. Give it only the original question and the instruction to
   use its F1 analyst tools and show SQL. Verify `get_identity` reports the same database, user and role but
   `context: off`. Do not paste the first answer, its SQL, the join rule or hints into this chat.
6. Run `bin/f1 experiment --stop`. Put the two answers and SQL statements side by side. Compare: result, meaning
   of the metric, join and filters, unsupported claims, tool calls and elapsed time. Check Snowflake Query History
   for actual queries if investigating cost. Call counts alone do not prove lower cost or speed; concurrent calls
   can also enter the experiment window.
7. Tell the learner what changed and what did not. If both agents were correct, say so. If they disagreed, locate
   the cause in SQL or definitions before concluding the context helped. Offer a second question involving
   `overtakes` (which includes pit-stop and penalty position changes) or a rule citation.

The learner can stop after this comparison. If they want it recorded as Lesson 4, save their observation with
`bin/f1 answer 4 comparison "..."` and run `bin/f1 check 4`; otherwise leave lesson progress as it is.
