# The lessons are finished

Run this when Lesson 6 is complete (`bin/f1 status` says so), or when the learner asks "am I done?" or "what now?".
If Lesson 4's check is still red only on the full-season line (OpenF1 was locked, so only the four-race sample is
loaded), the lessons are still finished: say that plainly and offer `bin/f1 fivetran widen` as one of the next steps.
Never claim a result the learner's own account doesn't show.

Say it in this order, keeping each part short. This is a learning wrap-up: no demo, no rehearsal, no selling.

## 1. Say the lessons are finished

One line: "The lessons are finished. You built an F1 analyst from your own Snowflake, Fivetran and dbt trials."
Then, if anything is unfinished, name it in one line (for example: only four races loaded, no FIA regulations or
glossary yet, Lesson 4's full-season check waiting on OpenF1).

## 2. What you learned

Use the F1 team picture, one line per stage, and say what the learner actually saw in their own account:

- **Source:** the timing feed is exact but speaks in car numbers and codes (raw data).
- **Fivetran (the data link):** loads it into Snowflake as recorded, and next time only what is new.
- **Snowflake (the factory):** one governed place to store it, with a read-only pass for the AI.
- **dbt (the race engineers):** turns car numbers into drivers and teams, tests them, and writes the briefing notes.
- **Context layer (the briefing notes):** what each table shows, what one row is, how tables join.
- **Embeddings (search by meaning):** find a quote or rule by what it is about, not only its exact words.
- **The analyst (an agent through MCP):** reads with a read-only pass, shows its SQL, cites its sources.

## 3. The hypothesis and the conclusion

**The hypothesis the tutorial set out to test** (from George Fraser's talk): *an AI agent answers questions from data
more reliably, and with less work, when the data team gives it context (plain descriptions of tables, rows and joins)
as well as access.*
Four parts: (1) context reduces guessing about joins and meaning; (2) that means fewer queries and lower token spend
for the same question; (3) any agent that gets the same tools, data and
context starts from the same place; (4) documents add the "why" that numbers alone can't.

**The conclusion: write it from the learner's own results, never from this file.** Read what was recorded
(`bin/f1 experiment --id <id from Lesson 4>`, and `bin/f1 status`), then say, in plain words:
- what the **with-context** analyst did (calls made, the join it was told about) and what the **without-context**
  analyst did (calls made, what it explored or guessed, what it flagged as uncertain);
- whether the numbers matched, and if they differed, why (for example, one reading of the question versus another);
- what the second agent (Codex or another model) did with the same context;
- what the search comparison showed (which query keyword search missed and meaning search found).

Then state honestly what that evidence supports and what it can't. Typically: it supports "context made the analyst's
path more direct and its assumptions explicit, and different agents reached the same numbers once the question was
read the same way". It cannot show that context is *necessary* (an agent without it can reach the same answer on a
small, clear case), that it is *cheaper*: the run counted tool calls, not tokens or query cost, so a difference in calls is an
observation, not a measured saving (Snowflake Query History and the agent's token usage are the real measures), or that answers are *guaranteed correct*. Name the
limits of this run: a four-race sample if that is what is loaded, one question, a handful of agents, and how much the
wording of a question changes the answer. Say the data team's job in one line: write the definitions and joins once,
test them, and check what each agent shows.

## 4. Ideas to explore next (offer two or three that fit what they saw)

- **Test the hypothesis harder:** ask three different questions with and without context, and compare the SQL, not
  only the answer. Pick one where the join is easy to get wrong.
- **Break the context on purpose:** in dbt Studio, change or remove one join description, rebuild, and ask the same
  question again to see what moves. (Only in this trial.)
- **Add your own definition:** write a description for a column you care about, rebuild, and see whether the analyst
  uses it.
- **Widen the data:** when OpenF1 is open, `bin/f1 fivetran widen` loads the full season and the FIA documents, then
  run the dbt job and `bin/f1 embed`. Then the answer card's questions 2 and 3 (overtakes, the tyre regulations) work.
- **Compare more agents:** another model or tool on the same context. Check the SQL each one shows.
- **A tour of what was built:** say **explore** (`lessons/explore.md`).
- **Mind the seasons:** the press-conference transcripts and the race data can come from different years; always
  check the source and date before combining them.

## 5. What would you like to do now? (offer exactly these three)

1. **Stop here.** Nothing else is needed. Nothing is broken by stopping. Say plainly what keeps running in their
   cloud accounts: Fivetran syncs on its schedule until the trial ends or they pause it, and the Snowflake warehouse
   suspends itself after 60 seconds of no use. The Fivetran and dbt trials last 14 days and Snowflake's 30.
2. **Continue later.** Say "where am I?", **explore**, or ask a question in this folder any time; `bin/f1 status`
   shows where things stand. Remind them the trials expire, and that a new chat must be opened in this folder for the
   analyst's tools to load.
3. **Delete the tutorial and its files.** Follow "Removing the tutorial" in `AGENTS.md`: run `bin/f1 remove --all`
   without `--yes`, read the plan in plain words, confirm each cloud deletion with the learner, and only then run it
   with `--yes`. Say first what goes (the tutorial's `F1T_` objects in Snowflake, Fivetran and dbt, the keys, Ollama's
   model and this folder), that it cannot be undone, and that closing the trial accounts themselves stays their own
   choice. If the learner chooses this, they can close this chat afterwards.

Wait for their choice. Never delete anything without that choice and the confirmations above.
