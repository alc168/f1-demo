# Glossary: one plain meaning per word

Use these definitions every time a word first comes up, in one clause. Each term's part of the F1 team (the picture in `AGENTS.md`) is in brackets.

| Word | Plain meaning |
|---|---|
| API | A web address that answers with data instead of a web page. (The timing feed at the track.) |
| Raw data | Data exactly as the source sent it: codes and numbers, no explanations (car 63, not a driver and a team). (The raw feed.) |
| Cloud data warehouse | One place on the internet where all of an organisation's data is kept and queried. Snowflake is one. (The development factory at HQ, where scientists and engineers pore over the data.) |
| Database | A named collection of tables in the warehouse. Ours is `F1T_DEMO`. |
| Schema | A folder of tables inside a database, for example `F1` or `AGENTS`. (One bank of screens.) |
| Table | Data in rows and columns, like a spreadsheet tab. (One screen.) |
| Row | One line in a table: one driver in one race, say. (One line on the screen.) |
| Grain | What exactly one row stands for — like **frame rate / timing resolution** (timing a whole race, one lap, a pit stop, or an engine component: all timing, at different levels of detail). Getting it wrong double-counts. |
| Warehouse (in Snowflake) | The computer power that runs questions. It costs money only while it runs; ours switches itself off after a minute. (The power to the screens.) |
| SQL, query | The language for asking a database questions, and one such question. |
| Role | A set of permissions. People and programs get roles, not raw access. (The kind of pass.) |
| Read-only | Can look, can't change or delete anything. |
| Key pair | A login for programs instead of a password: a private half kept on the Mac, a public half given to Snowflake. |
| Connector | A small program that knows how to read one source. Fivetran runs it. |
| Sync | One run of a connector: fetch what's new or changed, and write it to the warehouse. (One transmission over the data link.) |
| Destination | Where Fivetran writes the data: your Snowflake. |
| Model (dbt) | A SQL file that turns raw tables into a clean, named table with one clear meaning. (The race engineers' work.) |
| Test (dbt) | An automatic check on the data, for example "every driver_id is unique". A failed test stops bad data. |
| Join | Matching rows of two tables, for example race results to driver names. The right rule matters. |
| Context layer | The written-down meaning of the data (what each table is, its grain, how tables join), kept in the warehouse for AI to read. (The briefing notes for the TV presenters.) |
| AI agent | An AI that answers by using tools step by step (read the briefing notes, run a query), not from memory. (The TV presenter / analyst turning data into observations.) |
| Tool | One thing an agent can do, like "run a read-only query". |
| MCP | A standard plug for agent tools: write them once, and Claude, Codex and others can use them. |
| Embedding | A list of numbers that captures what a passage means. Similar meanings get similar numbers. |
| Keyword search | Finds passages that contain the words you typed. |
| Vector search | Finds passages whose meaning is close to your question, even with different words. (Finding the right rule by its topic.) |
| Citation, source_url | The link to where a quote came from, so anyone can check it. |
| Trial | A free account for a limited time. Fivetran and dbt: 14 days. |
| Prefix | The start of every name the tutorial creates (`F1T_`), so it can find and remove exactly its own things. |
