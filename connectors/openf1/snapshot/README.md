# Saved copy of the OpenF1 data (four 2025 races)

**This is a non-commercial software package for educational purposes only.** The data in this folder may be used
only for non-commercial, educational purposes.

## What this is

A copy of the OpenF1 data for the four 2025 races that the tutorial's small configuration loads
(`connectors/openf1/configuration.small.json`): the 2025 meetings and sessions lists, and for each race the
endpoints listed there. Each file holds the rows of one API request, as gzipped JSON in OpenF1's own field names and
types. `manifest.json` lists every request, its row count and a checksum.

This copy was rebuilt from the tables Fivetran loaded from OpenF1 into Snowflake (an export taken on 2026-12-04),
because OpenF1's API was locked at the time. As a check, the connector's
`race_control.message_id` is a fingerprint of the original API row: all 382 rebuilt race-control rows give the same
fingerprint. `dev/snapshot_openf1.py` in the tutorial's repository makes the same files straight from the API when it is open.

It is a backup for when the OpenF1 API can't serve the data, for example while a live F1 session is on (OpenF1 locks
its free API then). The connector (`../connector.py`) reads it when its configuration's `data_source` says so: `saved_copy` (the
tutorial's `configuration.sample.json`, chosen with `bin/f1 fivetran deploy --sample`) or `api_then_saved_copy` (the
API first, the copy if OpenF1 answers 401). It marks those rows `*_saved_copy` in the `sync_status` table.

## Credits

- **Data:** [OpenF1](https://openf1.org) ([github.com/br-g/openf1](https://github.com/br-g/openf1)), a free,
  unofficial, community-run API for Formula 1 data. Thank you to the OpenF1 project.
- OpenF1 is an unofficial project. It is not associated with, affiliated with, endorsed or sponsored by Formula One
  World Championship Limited, Formula One Management, Formula One Licensing B.V., or any of their subsidiaries.
- F1, FORMULA ONE, FORMULA 1 and related marks are trademarks of Formula One Licensing B.V. Neither OpenF1 nor this
  tutorial claims ownership of Formula 1 data, trademarks or broadcasts.

## Licence

The data in this folder comes from OpenF1, which is licensed under the
**Creative Commons Attribution-NonCommercial-ShareAlike 4.0 International** licence (CC BY-NC-SA 4.0):
<https://creativecommons.org/licenses/by-nc-sa/4.0/> (legal code:
<https://creativecommons.org/licenses/by-nc-sa/4.0/legalcode>). See `LICENSE` in this folder.

This copy is shared under the same licence:

- **Attribution:** credit OpenF1 as above and link to the licence.
- **NonCommercial:** no commercial use. OpenF1 states its data is intended for non-commercial analysis, education,
  personal learning, research and fan engagement; for other uses, contact OpenF1 (https://openf1.org).
- **ShareAlike:** if you change or build on this data and share it, share it under CC BY-NC-SA 4.0 too.

Changes made: rebuilt from Fivetran's load into Snowflake, as described above. Fivetran's own columns were dropped,
field names and value types put back as the API gives them, and rows stored as compact, key-sorted, gzipped JSON.
No values were changed.

The tutorial's code is under its own licence (see the tutorial's `LICENSE`); that licence does not cover this data.
