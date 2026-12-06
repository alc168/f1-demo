# Lesson 4: Give an agent the keys

The learner asks a real question, sees the SQL, and compares what happens with and without the data team's briefing
notes. Follow `lessons/ui-learning.md` for the live product tour and each lesson's recap and choices.
For a learner who wants the comparison without following every lesson, use `lessons/context-experiment.md` directly.

## Concept card

- An AI agent uses tools to answer; MCP is a standard way to connect those tools to an AI app.
- The Snowflake role controls access; the context layer describes the data and its joins. Both matter.
- Context can reduce guessing, but it does not guarantee correctness, fewer calls, faster answers or lower cost.

## Steps

1. Check sync and dbt status; say if the data is still loading or the model needs rebuilding. A smaller load is fine
   for the lesson; do not imply the full season is ready. Set up the separate analyst folders with `bin/f1 mcp add
   analysts` when needed.
2. Check that this chat has the tutorial's analyst tools (the server is named after the prefix, `f1t-analyst` for `F1T`). They load only in a chat opened in the tutorial folder, so a chat started in the folder above it, or elsewhere, will not have them, and `bin/f1 mcp add analysts` cannot change that. If they are missing, say so plainly and ask the learner to open the **tutorial folder itself** (not `analyst/`) as a project in a new chat, trust it if prompted, and say **Start the F1 tutorial**; it resumes here. Do not use another installation's analyst server. Then call the current server's `get_identity`. Verify the actual database, user, role and context mode against the
   configured prefix and the learner's tutorial. If missing, wrong or failing, explain and fix the connection before
   using its answers; a different installation's server is not evidence about this one.
3. Ask the learner to choose a question, for example “Which drivers gained the most places from qualifying to the
   race in 2025?” Ask what context might be needed. Run `bin/f1 experiment --start` **before either answer**.
4. In this chat, call `get_context`, then `run_sql`. Show the actual result and SQL and explain the join. Show the
   corresponding Snowflake query in Query History filtered to the actual tutorial agent user.
5. For an isolated comparison, open a separate session in `<tutorial>/analyst-no-context`, or offer to run one if the
   host supports it and the learner requests it. Give it exactly the same question, without hints from this chat.
   Verify `get_identity` reports the same database and user but context **off**. The host may need folder trust or a
   fresh session to load the tools; explain only if necessary. Compare its answer and SQL with the first.
6. Run `bin/f1 experiment --stop`, noting the comparison ID. To see it later use `bin/f1 experiment --id <id>`.
   Record what matched or differed with `bin/f1 answer 4 comparison "<observations>"`. Run `bin/f1 check 4` when
   its prerequisites are ready; if they are not, continue teaching and return to the check later.

The report counts completed MCP tool calls in the marked interval, including failed `run_sql` calls. It cannot prove
that the questions were identical; compare them yourself. Other concurrent calls in the interval are also included.
`get_context` may itself run multiple Snowflake queries, and retries or other queries aren't represented by a simple
`run_sql` count. Use Snowflake Query History to inspect actual queries; do not claim a cost saving from call counts.
Older unmarked logs are grouped by server process, not necessarily by chat or question, and their outcomes may be
unknown.

## Explore or continue

Offer **how does an agent use context?**, **inspect the SQL and join**, **try another question**, or **next**.
For each choice, point to an actual value in the relevant UI and explain it simply. At the end recap what the learner
saw and what was verified, including any disagreement or incomplete work: context describes the data; Snowflake's
role provides read-only access; neither makes an answer automatically correct.
