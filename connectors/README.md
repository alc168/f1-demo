# Connectors

Two Fivetran Connector SDK connectors, copied from Fivetran's public demo
[fivetran/f1-demo](https://github.com/fivetran/f1-demo) (commit d4dcc18) under its MIT licence
([LICENSE-fivetran-f1-demo](LICENSE-fivetran-f1-demo)).

- `openf1/`: race data from the free OpenF1 API, one table per endpoint. At most one call every 2.1 seconds, no
  car telemetry (`car_data`, `location`).
- `documents/`: FIA regulations, glossary pages and press-conference transcripts. Obeys robots.txt and waits 10
  seconds between calls to fia.com.

Each has two configurations. `configuration.small.json` loads a little (4 races; the Singapore documents) so the first
sync takes minutes. `configuration.full.json` loads the whole 2025 season and all documents, which can take hours;
`bin/f1 fivetran widen` switches to it.

`bin/f1 fivetran deploy` uploads these folders to the learner's own Fivetran account; the connection names come
from the prefix (for example `f1t_openf1`, which becomes the schema `F1T_OPENF1` in Snowflake).
