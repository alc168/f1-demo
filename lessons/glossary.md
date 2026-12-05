# Glossary: one plain meaning per word

Use these definitions every time a word first comes up, in one clause. The library picture is in brackets.

| Word | Plain meaning |
|---|---|
| API | A web address that answers with data instead of a web page. (Books out in the world.) |
| Raw data | Data exactly as the source sent it: codes and numbers, no explanations. |
| Cloud data warehouse | One place on the internet where all of an organisation's data is kept and queried. Snowflake is one. (The library building.) |
| Database | A named collection of tables in the warehouse. Ours is `F1T_DEMO`. |
| Schema | A folder of tables inside a database, for example `F1` or `AGENTS`. (A section of the library.) |
| Table | Data in rows and columns, like a spreadsheet tab. (A shelf.) |
| Row | One line in a table: one driver in one race, say. (One book.) |
| Grain | What exactly one row stands for. Getting it wrong double-counts. |
| Warehouse (in Snowflake) | The computer power that runs questions. It costs money only while it runs; ours switches itself off after a minute. (The reading-room lights.) |
| SQL, query | The language for asking a database questions, and one such question. |
| Role | A set of permissions. People and programs get roles, not raw access. (The kind of library card.) |
| Read-only | Can look, can't change or delete anything. |
| Key pair | A login for programs instead of a password: a private half kept on the Mac, a public half given to Snowflake. |
| Connector | A small program that knows how to read one source. Fivetran runs it. |
| Sync | One run of a connector: fetch what's new or changed, and write it to the warehouse. (One delivery.) |
| Destination | Where Fivetran writes the data: your Snowflake. |
| Model (dbt) | A SQL file that turns raw tables into a clean, named table with one clear meaning. |
| Test (dbt) | An automatic check on the data, for example "every driver_id is unique". A failed test stops bad data. |
| Join | Matching rows of two tables, for example race results to driver names. The right rule matters. |
| Context layer | The written-down meaning of the data (what each table is, its grain, how tables join), kept in the warehouse for AI to read. (The catalogue.) |
| AI agent | An AI that answers by using tools step by step (look up the catalogue, run a query), not from memory. (A researcher.) |
| Tool | One thing an agent can do, like "run a read-only query". |
| MCP | A standard plug for agent tools: write them once, and Claude, Codex and others can use them. |
| Embedding | A list of numbers that captures what a passage means. Similar meanings get similar numbers. |
| Keyword search | Finds passages that contain the words you typed. |
| Vector search | Finds passages whose meaning is close to your question, even with different words. (Finding a book by topic.) |
| Citation, source_url | The link to where a quote came from, so anyone can check it. |
| Trial | A free account for a limited time. Fivetran and dbt: 14 days. |
| Prefix | The start of every name the tutorial creates (`F1T_`), so it can find and remove exactly its own things. |
