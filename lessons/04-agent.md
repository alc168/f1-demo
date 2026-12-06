# Lesson 4: Give an agent the keys

The tutor gives your AI app three tools that read the learner's Snowflake (an MCP server running on their Mac). The
learner writes their own question, then asks it again with the context hidden and counts the queries.

## Concept card

Picture: the AI agent is the analyst on the pit wall, with a read-only pass. With the briefing notes, it goes
straight to the right screens; without them, it opens every screen and works out what each one means.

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
| Tutor | `bin/f1 fivetran status` and `bin/f1 check 1` (verifies `F1T_AGENT` can sign in to Snowflake so the first question doesn't hit a stale-key error). If the full season isn't loaded yet, say so and offer: carry on with the four races now (fine for this lesson), or widen now and come back later. If it has finished loading since dbt last ran, `bin/f1 dbt run --wait 15` first. |
| Tutor | `bin/f1 mcp add analysts` (or `claude`): sets up the `analyst-no-context` folder for the experiment (and the `analyst` folder for Lesson 6) for Claude Code and Antigravity. This chat already has the analyst's tools. |
| Learner | Writes their own first question, here in this chat. Give a quick plain-English cheat sheet so they don't stare at a blank box: *"Ask about drivers, teams, positions, or points — for example: 'Which drivers gained the most places from qualifying to the race in 2025?' or 'Which team scored the most points in hot races?'"* If the app asks to allow the analyst's tools, they click **Allow**. |
| Tutor | Answers with the tools only (see "The analyst's tools in this chat" in your rules): `get_context` first, then `run_sql`; show the SQL and the answer. |
| Learner | Answers the predict question. |
| Learner | Opens a **new session** in the `analyst-no-context` folder — or asks the tutor to launch it for them. Say: "In Claude Code, start a new session in the Code tab and choose `<full path>/analyst-no-context` (in Antigravity, open `<full path>/analyst-no-context` as a new workspace and start a chat), allow the tools if asked, and ask the exact same question below — then come back here and say **done**. Or just **say the word and I'll launch an agent with 'no context' and run this prompt for you**." Give the question as one line they can copy. If they ask you to launch it (and you have `agy` or `claude` CLI available), run it in `<full path>/analyst-no-context` with only their question, word for word, and no hints from this chat. While it runs, open the Snowflake `F1T_AGENT` Query History tab so they can watch the exploratory queries (`SHOW TABLES`, `DESCRIBE`, trial-and-error joins) pile up in real time, and explain what it is doing. |
| Tutor | `bin/f1 experiment`: one line per chat, with the number of SQL queries each needed. Compare the two, and the answers: besides the count, look for what the no-context answer missed (teams, a caveat) or claimed without a query. |
| Tutor | **Keep experimenting.** Tell the learner they now have two analysts side by side and the second one stays open: this chat **with** the briefing notes, and the `analyst-no-context` session (same tools, same data, same read-only pass) **without** them, because there `get_context` returns only the rules. They can ask the same question in both as often as they like, compare the answers and the SQL, and say **count queries** for `bin/f1 experiment`. Suggest questions where the notes matter most: "Which team gained the most places from qualifying to the finish?" (grid and result are filed under different sessions), "What local time did the Singapore Grand Prix start?" (times are UTC), "How many overtakes did Lando Norris make?" (pit-stop and penalty swaps count too), "Who led the constructors' championship after Singapore?" (points are running totals; adding them double-counts). Every question only reads. |
| Tutor | `bin/f1 check 4` (it needs the full season loaded and modelled; if it isn't yet, say the lesson finishes once it is, and offer to go on to Lesson 5 meanwhile) |

Expected answers:
- **Four races** (the small load): the top gainer in our run was Albon, +20 net places. Trust the agent's SQL over
  this note: the exact list depends on what has loaded.
- **Full season**: Hülkenberg +75, Bearman +73, Albon +66 (then Ocon +61, Hamilton and Stroll +53). If the numbers
  differ, look at the SQL: did it use the `qualifying_to_race` join?

## Predict

Before the second chat: "Without the context, the agent sees only table names and columns. Will it get the same
answer? How many more queries do you think it will need?"

(Usually it gets there, with several times the queries: it explores tables, guesses joins, checks them. In our tests
it needed about 4 times as many, 78 against 17. Sometimes it gets a join wrong and the answer differs: a good reason
to keep the context.)

## Win

An answer to the learner's own question, grounded in SQL they can see, and a measured difference: the same question
with and without context, side by side.

**Show it:** once the learner has asked their question in both chats, open the AI user's query history in the
**Snowflake** tab: the Snowsight address with `#/compute/history/queries?user=NAMED%3AF1T_AGENT&preset=PRESET_LAST_DAY&type=relative`
after the account part (for example `https://app.snowflake.com/<org>/<account>/`). Orient the learner in one line
(*"Each row in this table is one SQL query your AI analyst ran, showing its read-only `F1T_AGENT` user and `F1T_WH`
warehouse"*), and point at the queries each chat ran: fewer, and simpler, with the context. Every query the AI runs is
on record there.

## Talking to the team principal

"Context doesn't just make AI correct, it makes it efficient and repeatable: fewer queries, lower cost, and the same
answer every time."

If they ask: "Is it safe to let an AI query our data?"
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

`bin/f1 mcp add claude` prints two lines, one per folder, then "This chat already has the tools...".

`bin/f1 experiment` prints lines like:

    WITHOUT context  run_sql  41   get_context 0   search_documents 0
    WITH context     run_sql  11   get_context 1   search_documents 0

`bin/f1 check 4` shows the tools here and in the no-context folder, one chat with and one without context, and the
full season (about 24 races), then "Lesson 4 is complete."

## Common errors

- **The tools don't show up** in this chat. It wasn't opened in the `f1-tutorial` folder, or the tools weren't
  allowed when the app asked. Start a new session in the `f1-tutorial` folder and say **Start the F1 tutorial**.
- **The tools don't show up** in the no-context chat. It wasn't opened in exactly the `analyst-no-context` folder.
- **A tool says "the agent user can't sign in"**. Lesson 1's script didn't finish; run `bin/f1 check 1`.
- **`bin/f1 experiment` shows only one kind of chat**. One of the two questions was asked somewhere without the
  tools, or the tools weren't allowed there.
- **Only a few races** in check 4. The full season is still syncing, or dbt hasn't run since. Check
  `bin/f1 fivetran status`, then run the dbt job again.

## Tell me more (Deep track)

- The server is `f1/mcp_server.py` (about 100 lines). It runs on the Mac, started by Claude Code when the session
  opens, and talks to Snowflake as `F1T_AGENT` with the `F1T_ANALYST` role.
- `get_context` returns the rules plus the four AGENTS tables as text. In `analyst-no-context` it returns only the
  rules, so the agent must explore with `SHOW TABLES` and `DESCRIBE`.
- This chat counts as the "with context" side of the experiment. It's a fair comparison only because the answer
  comes from the tools, not from what the tutor has read.
- Each tool call is logged locally (tool name and time, not the question) in `logs/mcp-calls.jsonl`: that's how
  `bin/f1 experiment` counts.
- Extra question for the full season: "How many overtakes did Hamilton make in the first half of 2025 versus the
  second?" (133 against 151 in our run. Ask the agent what counts as an overtake in this data: position changes from
  pit stops and penalties count too.)
