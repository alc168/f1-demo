# Lesson 4: Give an agent the keys

Claude gives Claude Code three tools that read the learner's Snowflake (an MCP server running on their Mac). The
learner writes their own question, then asks it again with the context hidden and counts the queries.

## Concept card

- An **AI agent** answers by using tools, step by step, not from memory. Ours has three: read the context, run a
  read-only SQL query, and search documents.
- **MCP** (Model Context Protocol) is a standard plug for agent tools: write the tools once, and Claude, Codex and
  others can all use them.
- The agent **reads the warehouse directly**, as its own user with a read-only role. No copy of the data, and
  Snowflake enforces what it may see.
- The **context layer** (Lesson 3's AGENTS tables) tells the agent what the tables mean and how they join, before it
  writes any SQL.
- Without context, a capable agent can still get there, but it explores: more queries, more time, more cost, more
  chances to guess a join wrong.

## Steps

| Who | What |
|---|---|
| Claude | `bin/f1 mcp add claude`: makes two small folders in the tutorial folder, `analyst` (with context) and `analyst-no-context` (the same tools, context hidden). Each tells Claude Code how to start the tools and allows only them. |
| Learner | Opens a **new Code session** in the `analyst` folder (in the Claude app: new session → choose folder → the `f1-tutorial/analyst` folder). Claude gives the full path. When asked, they allow the analyst's tools. |
| Learner | Writes their own first question there. If they want a suggestion: "Which drivers gained the most places from qualifying to the race in 2025?" |
| Learner | Comes back to this chat and answers the predict question. |
| Learner | Opens a new Code session in `analyst-no-context` and asks exactly the same question. |
| Claude | `bin/f1 experiment`: one line per chat, with the number of SQL queries each needed. Compare the two, and the answers. |
| Claude | `bin/f1 fivetran status`. If the full season isn't loaded yet (Lesson 2's widen step), offer to widen now, or pause here. When both connections show a success after widening, the learner clicks **Run now** on the dbt job again and Claude runs `bin/f1 dbt status --wait 15`. |
| Learner | Asks, in the `analyst` session, the season question below. |
| Claude | `bin/f1 check 4` |

The season question, once the full season is loaded: "Which drivers gained the most places from qualifying to the
race over the 2025 season?" Expected: Hülkenberg +75, Bearman +73, Albon +66 (then Ocon +61, Hamilton and Stroll
+53). If the learner's numbers differ, look at the SQL the agent showed: did it use the `qualifying_to_race` join?

## Predict

Before the second chat: "Without the context, the agent sees only table names and columns. Will it get the same
answer? How many more queries do you think it will need?"

(Usually it gets there, with several times the queries: it explores tables, guesses joins, checks them. In our tests
it needed about 4 times as many, 78 against 17. Sometimes it gets a join wrong and the answer differs: a good reason
to keep the context.)

## Win

An answer to the learner's own question, grounded in SQL they can see, and a measured difference: the same question
with and without context, side by side.

## Talking to a business leader

"Context doesn't just make AI correct, it makes it efficient and repeatable: fewer queries, lower cost, and the same
answer every time."

If they ask: "Is it safe to let an AI query our warehouse?"
Answer: It signs in as its own user with a read-only role, so the warehouse itself refuses anything else, and every
query is logged. It sees only what that role is granted. And because it reads the warehouse directly, there's no
extra copy of the data to secure.

## Check yourself

1. "The agent without context also answered. So why bother with the context layer?"
   Good answers mention: many more queries (cost, time), more room for wrong joins, answers that vary; with context
   it's fast and consistent.
2. "What stops the agent from changing or deleting data?"
   Good answers mention: its own user and a read-only role in Snowflake (enforced by the warehouse), plus the tool's
   own SELECT-only check.

## Expected output

`bin/f1 mcp add claude` prints two lines, one per folder, then "Open the analyst folder in a new Code session...".

`bin/f1 experiment` prints lines like:

    WITHOUT context  run_sql  41   get_context 0   search_documents 0
    WITH context     run_sql  11   get_context 1   search_documents 0

`bin/f1 check 4` shows the folders, one chat with and one without context, and the full season (about 24 races),
then "Lesson 4 is complete."

## Common errors

- **The tools don't show up** in the new session. The session wasn't opened in the `analyst` folder itself, or the
  tools weren't allowed. Open a new session in exactly that folder.
- **A tool says "the agent user can't sign in"**. Lesson 1's script didn't finish; run `bin/f1 check 1`.
- **`bin/f1 experiment` shows no chats**. The question was asked somewhere else (for example in this chat).
- **Only a few races** in check 4. The full season is still syncing, or dbt hasn't run since. Check
  `bin/f1 fivetran status`, then run the dbt job again.

## Tell me more (Deep track)

- The server is `f1/mcp_server.py` (about 100 lines). It runs on the Mac, started by Claude Code when the session
  opens, and talks to Snowflake as `F1T_AGENT` with the `F1T_ANALYST` role.
- `get_context` returns the rules plus the four AGENTS tables as text. In `analyst-no-context` it returns only the
  rules, so the agent must explore with `SHOW TABLES` and `DESCRIBE`.
- Each tool call is logged locally (tool name and time, not the question) in `logs/mcp-calls.jsonl`: that's how
  `bin/f1 experiment` counts.
- Extra question for the full season: "How many overtakes did Hamilton make in the first half of 2025 versus the
  second?" (133 against 151 in our run. Ask the agent what counts as an overtake in this data: position changes from
  pit stops and penalties count too.)
