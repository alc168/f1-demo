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

**When OpenF1 is locked: the sample.** OpenF1 locks its free API during live F1 sessions (HTTP 401).
[`openf1/snapshot/`](openf1/snapshot/README.md) holds OpenF1's responses for the small configuration's four races, so a
learner can load those now and the rest later. `openf1/configuration.sample.json` is the small configuration with
`"data_source": "saved_copy"`; `bin/f1 fivetran deploy --sample` uploads it (the documents connector uses its small
configuration). The copy is uploaded with the connector, so it works on Fivetran's servers, and rows loaded from it are
marked `*_saved_copy` in `sync_status.status`. `bin/f1 fivetran deploy` and `widen` ask OpenF1 first and stop with a
plain message if it is locked. The copy covers the four races only; the full configuration always needs OpenF1.
`data_source` is `api` (small and full: never the copy), `saved_copy` (sample) or `api_then_saved_copy` (the API, and
the copy if it answers 401). The data is OpenF1's, under CC BY-NC-SA 4.0: non-commercial, educational use only. Refresh
it with `dev/snapshot_openf1.py` when OpenF1 is open.

`bin/f1 fivetran deploy` uploads these folders to the learner's own Fivetran account; the connection names come
from the prefix (for example `f1t_openf1`, which becomes the schema `F1T_OPENF1` in Snowflake).
