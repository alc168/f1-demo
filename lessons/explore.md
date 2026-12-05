# Explore what was built

A self-guided tour of the learner's own Snowflake, Fivetran and dbt accounts: what the tutorial configured in each,
and where to see it. Offer it when the learner says **explore** or asks "what was built?", while a sync is loading
(for example the full season), and at the end of Lesson 6.

How to run it:
- One stop at a time. Open the page in the browser panel, in that tool's tab (see "Showing something in Snowflake"
  in `AGENTS.md` for queries), point at what to look at, say one line of the F1 team picture, then wait for **next**
  (or a question).
- If the learner prefers to explore alone, give them this whole list in one message instead.
- Everything here only **reads**. Say once at the start: don't **pause** a Fivetran connection, **edit files** in
  dbt Studio or click **Run** on the dbt job; that would stop or change the build. Never run SQL that writes.
- Names below use the prefix `F1T`; if the learner changed it (`bin/f1 prefix`), use theirs.

## Snowflake: mission control

The **Snowflake** tab (app.snowflake.com). Queries go in a new SQL file, with the role **ACCOUNTADMIN** and the
warehouse **F1T_WH**.

1. **The four parts of the database.** Left menu → **Catalog** → **Database Explorer** → `F1T_DEMO`:
   `F1T_OPENF1` and `F1T_DOCUMENTS` are the raw feed, exactly as the data link (Fivetran) delivered it; `F1` is the
   race engineers' clean tables (dbt); `AGENTS` is the briefing notes.
2. **Raw against modelled.** Open the same table in both places, for example `F1T_OPENF1.SESSION_RESULT` and
   `F1.SESSION_RESULT`. The raw one still has Fivetran's own `_fivetran_synced` column. Lesson 2's "show me more"
   examples go deeper.
3. **The briefing notes the AI reads:**

       select join_name, description from F1T_DEMO.AGENTS.DBT_JOINS;

       select table_name, description from F1T_DEMO.AGENTS.DBT_TABLES;

4. **The passes.** `F1T_SVC` is the login for Fivetran and dbt, `F1T_AGENT` the AI's. The AI's whole pass is SELECT
   and USAGE; compare it with the data link's:

       show users like 'F1T%';

       show grants to role F1T_ANALYST;

       show grants to role F1T_LOADER;

5. **Everything the AIs did.** Left menu → **Monitoring** → **Query History**, filtered by the user **F1T_AGENT**:
   every query Claude and Codex ran, with and without the briefing notes (Lesson 4's experiment as it happened).
   Filter by **F1T_SVC** to see Fivetran's loads and dbt's builds.
6. **The cost controls.** Left menu → **Admin** → **Warehouses** → `F1T_WH`: X-Small, suspends after 60 seconds.
   **Admin** → **Cost Management** shows how much of the free credits has been used.

## Fivetran: the data link

fivetran.com/dashboard → **Connections**. Both connections are in the destination group `F1T_DEMO`.

1. **The two connections:** `f1t_openf1` (race data) and `f1t_documents` (FIA documents). Both are custom connectors
   built with the Connector SDK: one small Python file each, in this folder under `connectors/`.
2. **Status:** the sync running now (if any) and the history of earlier ones.
3. **Logs:** what the connector does step by step, for example each OpenF1 request (about one every 2 seconds).
4. **Schema:** every table and column it loads; this is where a table could be switched off.
5. **Setup:** the configuration (four races or the whole season) and how often it syncs (every 6 hours).
6. **Destinations** (left menu): the learner's Snowflake. Fivetran signs in as `F1T_SVC` with a key, not a password.

## dbt platform: the race engineers

The **dbt** tab (the learner's dbt address, as `bin/f1 dbt host` saved it). The project is **F1T F1 analyst**.

1. **Orchestration → Jobs → F1T build.** Open the last run: `dbt deps`, then `dbt build`, with every model and every
   test, and how long each took.
2. **The tests.** In that run's log, search for `unique` or `not_null`: the checks that stop a wrong join, such as two
   drivers sharing one `driver_id`.
3. **Catalog.** Search for `session_result` or `drivers`: the description, what each column means, the tests on it,
   and the **lineage** from the raw Fivetran table through the staging models to the clean table. These descriptions
   are what gets published as the briefing notes.
4. **Studio.** `dbt_project.yml` and `packages.yml`, the two small files that were committed. The models themselves
   (about 30, each a SQL file with a YAML file of descriptions and tests) come from the tutorial's package; they are
   also in this folder under `dbt/models`.
5. **Orchestration → Environments:** development and **F1T production**, and the Snowflake connection
   **F1T Snowflake**.
6. **Version control** in Studio: the commit `F1 tutorial`, the start of the project's history.

## On the Mac

- `analyst/` and `analyst-no-context/`: the folders the second analysts run in (with and without the briefing notes).
- `logs/mcp-calls.jsonl`: one line per tool call (the tool and the time, not the question). `bin/f1 experiment`
  counts these.

A good first stop: Snowflake's **Query History** filtered by **F1T_AGENT**. It shows the experiment as it really
happened: a few queries with the briefing notes, more exploring without them.
