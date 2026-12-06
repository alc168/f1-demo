# Explore what was built

A self-guided tour of the learner's own Snowflake, Fivetran and dbt accounts: what the tutorial configured in each,
and where to see it. Offer it when the learner says **explore** or asks "what was built?", while a sync is loading
(for example the full season), and at the end of Lesson 6.
If they want to test whether the context layer changes an agent's answer, follow `lessons/context-experiment.md`
directly; they need not finish the lesson sequence first.

How to run it:
- **Be a teacher and coach, from first principles:** explain foundational concepts (what a database, schema, table, row, or column is) before pointing at UI elements, and walk through actual data rather than just listing names. Adapt your pace and depth — go deeper when the learner is curious, lighter when they want the big picture, and match their speed.
- One stop at a time. Open the page in the browser panel, in that tool's tab (see "Showing something in Snowflake"
  in `AGENTS.md` for queries), point at what to look at, say one line of the F1 team picture, then wait for **next**
  (or a question).
- If the learner prefers to explore alone, give them this whole list in one message instead.
- Everything here only **reads**. Say once at the start: don't **pause** a Fivetran connection, **edit files** in
  dbt Studio or click **Run** on the dbt job; that would stop or change the build. Never run SQL that writes.
- Names below use the prefix `F1T`; if the learner changed it (`bin/f1 prefix`), use theirs.

## Snowflake: the development factory at HQ

The **Snowflake** tab (app.snowflake.com). Queries go in a new SQL file, with the role **ACCOUNTADMIN** and the
warehouse **F1T_WH**.

1. **The four parts of the database (and what a schema is).** Start from first principles: a **database** (`F1T_DEMO`) is **the development factory at HQ** (where analysts, scientists, and engineers pore over the data), and a **schema** is **one bank of screens** inside it that groups related tables (screens) and keeps raw data separate from finished data. Left menu → **Catalog** → **Catalog Explorer** → `F1T_DEMO`:
   `F1T_OPENF1` and `F1T_DOCUMENTS` are the raw feed, exactly as the data link (Fivetran) delivered it; `F1` is the
   race engineers' clean tables (dbt); `AGENTS` is the briefing notes for the TV presenters.
   Walk through actual data: have the learner expand **`F1T_OPENF1`** → **Tables** → click **`SESSION_RESULT`** → click **Data Preview** to see real rows, and point out interesting things to look for in the raw feed:
   - **`DRIVER_NUMBER`** (e.g. `4` or `1`) with no driver name or team — the timing feed only knows car numbers.
   - **`SESSION_KEY`** and **`MEETING_KEY`** (opaque IDs like `9947` and `1277`) with no race name or circuit — you have to join two other tables just to know which Grand Prix a row belongs to.
   - **`DURATION`** in raw seconds (e.g. `5835.735`) and **`GAP_TO_LEADER`** mixing numbers with text like `"+1 LAP"` — awkward for calculations or AI queries until cleaned up.
   - **`_FIVETRAN_SYNCED`** at the far right — the timestamp Fivetran stamped when it delivered the row.
   Then compare with **`F1`** → **Tables** → **`SESSION_RESULT`** (or **`DRIVERS`**) to see how dbt turned those raw numbers into clean, named records.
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

5. **Everything the AIs did.** Left menu → **Monitoring** → **Query History**. Clear your own username from the **User** filter first (Snowflake filters by the signed-in user by default), then filter by **`F1T_AGENT`**:
   every query Claude and Codex ran, with and without the briefing notes (Lesson 4's experiment as it happened).
   Filter by **`F1T_SVC`** to see Fivetran's loads and dbt's builds, and explain in plain words what each type of row is:
   - **`PUT` / `COPY INTO` / `MERGE` into `F1T_OPENF1` or `F1T_DOCUMENTS`** (role `F1T_LOADER`): Fivetran automatically moving accurate data where it's needed and keeping it in sync — either a new packet of car telemetry from the track with no data lost (`F1T_OPENF1`), or synced reference documentation (`F1T_DOCUMENTS`) ready for when the engineers need it.
   - **`CREATE OR REPLACE` in `F1`** (role `F1T_TRANSFORMER`): dbt turning raw tables into clean, named tables.
   - **Test `SELECT` queries** (role `F1T_TRANSFORMER`): dbt's automatic checks (making sure IDs are unique and not null).
   - **Writes to `AGENTS.*`**: dbt publishing the briefing notes for the TV presenters at the end of the build.
6. **The cost controls.** Left menu → **Admin** → **Warehouses** → `F1T_WH`: X-Small, suspends after 60 seconds.
   **Admin** → **Cost Management** shows how much of the free credits has been used.

## Fivetran: the data link

fivetran.com/dashboard → **Connections**. Both connections are in the destination group `F1T_DEMO`.

1. **The two connections:** `f1t_openf1` (race data) and `f1t_documents` (FIA documents). Both are custom connectors
   built with the Connector SDK: one small Python file each, in this folder under `connectors/`.
2. **Status:** the sync running now (if any) and the history of earlier ones.
3. **Sync logs (inside Status):** click a sync in **Sync History** (or open **Logs** if shown on your connection) to see what the connector does step by step, for example each OpenF1 request (about one every 2 seconds).
4. **Schema:** every table and column it loads; this is where a table could be switched off.
5. **Setup:** the configuration (four races or the whole season) and how often it syncs (every 6 hours).
6. **Destinations** (left menu): the learner's Snowflake. Fivetran signs in as `F1T_SVC` with a key, not a password.

## dbt platform: the race engineers

First, switch to your **dbt** browser tab (or open your saved dbt address, e.g. `https://xz616.us1.dbt.com`) and make sure the project **`F1T F1 analyst`** is selected.

**What dbt is doing:** It takes the raw data delivered by Fivetran and automatically enriches and transforms it — turning codes (like car numbers) into names (drivers and teams) and formatting every table for consistency at scale.

1. **Where status is read (Orchestration → Jobs → F1T build):** Open the **dbt** tab (or give the direct `job` URL printed by `bin/f1 dbt setup`), click **Orchestration** in the left menu → **Jobs** → **`F1T build`**, then click the latest completed run: `dbt deps`, then `dbt build`, with every model, every test, and how long each took. Ask the learner to reflect on the complexity being handled automatically (building ~30 tables in the right order, testing every key) and the certainty this gives compared to manual coding. Offer clickable links to **Studio** (for version control) and `dbt/models` (locally or on GitHub) for learners who want to inspect the SQL and YAML instructions themselves.
2. **The tests.** In that run's log, search for `unique` or `not_null`: the checks that stop a wrong join, such as two
   drivers sharing one `driver_id`.
3. **Catalog.** In the left sidebar click **Catalog**, make sure **Production** is selected at the top of the asset tree (`Model 32`, `Source 26`), and click **`drivers`** in the **All models** table. Draw the learner's attention to the **Description** on the `drivers` page — those plain-English notes are what dbt publishes to `AGENTS` as the briefing notes for the TV presenters — along with its **Columns** and **Lineage** (from the raw Fivetran source through the staging models to the clean `drivers` table).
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
