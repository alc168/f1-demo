# F1 analyst: dbt project (Snowflake)

Models that turn the raw OpenF1 and FIA tables loaded by Fivetran (`<prefix>_OPENF1`, `<prefix>_DOCUMENTS`) into
clean tables in the `F1` schema. They also publish four small context tables (`root`, `dbt_tables`,
`dbt_columns`, `dbt_joins`) in the `AGENTS` schema.

In the tutorial this project runs on the **dbt platform**, as a package. The learner's dbt-managed repository holds
only two files:

- `dbt_project.yml`, with `vars: {f1_prefix: F1T}`
- `packages.yml`, pointing at this folder (`git: https://github.com/alc168/f1-demo.git`, `subdirectory: dbt`)

`bin/f1 dbt setup` creates everything else by API:

- **Connection:** Snowflake, database `<prefix>_DEMO`, warehouse `<prefix>_WH`, role `<prefix>_TRANSFORMER`, key-pair
  sign-in as `<prefix>_SVC`.
- **Environments:** Development uses schema `F1_DEV`; Production uses schema `F1`.
- **Job:** `dbt build`.

The `on-run-end` hook builds the AGENTS tables. It runs only when the run succeeded and only for schema `F1`.

The prefix comes from `var('f1_prefix')` (default `F1T`): it sets the source schemas and the analyst role in the
grants.

Adapted from https://github.com/fivetran/f1-demo (MIT licence), ported from BigQuery to Snowflake SQL.
