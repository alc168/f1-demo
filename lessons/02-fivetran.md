# Lesson 2: Fivetran loads the data

The learner starts a Fivetran trial and makes an API key. The tutor connects Fivetran to their Snowflake and uploads
two connectors; the learner starts the first sync. A few minutes later the raw F1 data is in Snowflake.

## Concept card

Picture: Fivetran is the data link from the track to the factory. After every session it sends the feed back by
itself, exactly as recorded, and next time only what's new. Nobody types anything in or keeps it running.

- **Fivetran** copies data from where it lives (apps, databases, APIs, files) into the warehouse, and keeps the copy
  up to date on a schedule. Nobody writes or babysits the pipeline.
- A **connector** knows one source. Fivetran has hundreds ready-made; for anything else, the **Connector SDK** lets
  you write a small Python connector and Fivetran runs it for you. Ours read the OpenF1 API and the FIA website.
- The **destination** is where data lands: their Snowflake, signing in as the loader user with its key.
- After the first sync, each sync only fetches what's **new or changed**, and picks up where it stopped if a source
  refuses for a while (OpenF1 does, during live races).
- Fivetran copies the data **as it is**: the race result still says car 4, not a driver or a team. Making it meaningful is
  Lesson 3.

## Steps

| Who | What |
|---|---|
| Tutor | Opens https://fivetran.com/signup in the browser. Says: "Use an email that doesn't already have a Fivetran login, so this trial stays separate from any company account." |
| Learner | Signs up, confirms the email, and finishes the welcome screens. They don't need to add a connector or destination there: the tutor does that by API. |
| Learner | Makes an API key. Say: "Bottom left, click **your name**, then **API Key**, then **Generate API key**." Fivetran shows a key and a secret, once; keep that page open. |
| Tutor | `bin/f1 secret fivetran_api_key`. Say: "In Fivetran, click the **copy** icon next to the **key**. A small Mac window has opened (if you don't see it, it may be behind your browser): click in its box, press **Cmd+V**, then **Save**. It goes straight into your Mac's Keychain; I never see it." Wait for "done". |
| Tutor | `bin/f1 secret fivetran_api_secret`, with the same words for the **secret**. If the Mac asks whether `security` may use the Keychain, the learner clicks **Allow**. |
| Tutor | Ask separately: "May I send the Snowflake service user’s private key to Fivetran so it can connect?" Only on yes, run `bin/f1 fivetran setup --share-service-key`: creates the destination `F1T_DEMO` pointing at their Snowflake, and Fivetran tests the connection. Show the setup test lines. |
| Tutor | `bin/f1 fivetran deploy`: first asks OpenF1 whether it is open, then uploads both connectors with the small configuration (four 2025 races and the 2023 Singapore press conferences). They start paused. **If OpenF1 is locked** (a live F1 session; HTTP 401), deploy uploads nothing and says so: see "OpenF1 is locked: the sample data" below, and ask the learner that one question before going on. |
| Learner | Answers the predict question. |
| Learner | Opens each connection (the tutor gives the links from `bin/f1 fivetran status`) and clicks **Start initial sync**. That starts the trial's clock, which is why it's the learner's click. |
| Tutor | `bin/f1 fivetran status` every minute or so, until both show a last success (usually 2 to 5 minutes). Meanwhile, use "tell me more" material or the team principal question. |
| Tutor | `bin/f1 fivetran raw-winner`: the 2025 Singapore race winner, straight from the raw table. |
| Tutor | Recommends the full season now: "Shall I switch both connectors to the whole 2025 season? It loads in the background over a few hours, so it's ready by Lesson 4. I recommend yes." On yes: `bin/f1 fivetran widen`, then the learner opens each connection and clicks **Sync Now** (top right). On no: Lesson 4 works with the four races, and you can widen later. If OpenF1 is locked, `widen` refuses and changes nothing: say so, and offer it again once the live session is over (`bin/f1 status` reminds you while only the sample is loaded). |
| Tutor | `bin/f1 check 2` |
| Tutor | If the full season is loading, suggest a natural stopping point: "Lesson 3 is next. After it, a good place to pause is before Lesson 4, so the season can finish loading." |

## Predict

Before the first sync: "Fivetran will copy the race results into Snowflake. When we ask Snowflake who won in
Singapore, will we get a name?"

(No: we get `driver_number`, exactly as the API sent it. Fivetran doesn't change the data; it copies it faithfully
and keeps it fresh. Turning numbers into names, safely, is dbt's job in Lesson 3.)

## Win

Real F1 data in their own warehouse, loaded and kept fresh without code, and a row that shows each piece of data was
stamped with when it arrived (`_fivetran_synced`).

**Show it:** in the **Snowflake** tab, a new SQL file (see `AGENTS.md`, "Showing something in Snowflake"):

    select m.meeting_name, r.position, r.driver_number, r._fivetran_synced from F1T_DEMO.F1T_OPENF1.SESSION_RESULT r join F1T_DEMO.F1T_OPENF1.SESSIONS s on s.session_key = r.session_key join F1T_DEMO.F1T_OPENF1.MEETINGS m on m.meeting_key = s.meeting_key where m.country_name = 'Singapore' and s.session_name = 'Race' and r.position <= 3 order by r.position;

Point at the first row: position 1 is a car number, with no name. Then at `_fivetran_synced`: when Fivetran
delivered it. This is the raw feed (`F1T_OPENF1`), exactly as the data link delivered it.

## Talking to the team principal

"Fivetran keeps an up-to-date copy of every source in one place, automatically, so nobody spends their week writing
and fixing pipelines."

If they ask: "Couldn't our engineers just write scripts for this?"
Answer: For one source, yes. But each script must handle changes in the source, retries, rate limits, outages (like
OpenF1 refusing during live races), loading only what's new, and alerting, and then someone must keep it working.
Fivetran does that for hundreds of sources, and the Connector SDK covers the rare ones, as we did here.

## Check yourself

1. "The race result in Snowflake still says car 81 or car 4, not a name. Did Fivetran do something wrong? Why or
   why not?"
   Good answers mention: no, it copies the source faithfully; the meaning is added later (modelling, Lesson 3).
2. "Tomorrow Fivetran syncs again. Does it load the whole season from scratch? How can you tell when a row arrived?"
   Good answers mention: no, only new or changed data, picking up where it stopped; the `_fivetran_synced` column.

## Expected output

`bin/f1 fivetran setup --share-service-key` ends with `destination status: CONNECTED` (or `connected`).

`bin/f1 fivetran raw-winner` prints one raw row and then:

    So the winner of the Singapore Grand Prix was... car <number>. Still a number, not a name.

`bin/f1 check 2` shows green lines for the key, the destination, both first syncs, three tables with rows, and
`_fivetran_synced`, then "Lesson 2 is complete." After a sample load it also shows a line saying the race data is the
sample (four races, from the saved copy).

## OpenF1 is locked: the sample data

OpenF1 locks its free API while a live F1 session is on (race weekends), so the race data can't be fetched. That is
a real-world limit, and the reason pipelines load on a schedule. The tutorial ships a **saved copy** of the four
races it loads first (OpenF1 data, saved from an earlier load), so a lock never has to stop a learner. In plain words,
ask one question, with both choices:

- **Load the sample now (recommended if they're keen to continue):** the same four 2025 races, from the saved copy
  that ships with the tutorial. Everything after works as normal, because the tables are the same ones. The rest of
  the season comes later, once OpenF1 is open: nothing is thrown away.
- **Wait** until the live session is over, then run `bin/f1 fivetran deploy` again. Meanwhile, the documents
  connection can still load, and Lesson 3's dbt sign-up can wait.

On the sample: `bin/f1 fivetran deploy --sample` (it updates the connection if it exists; documents load their usual
small configuration). The learner starts both first syncs as usual. Be honest in the lesson: this data is a saved
copy, not a live pull. Rows from the copy are marked `available_saved_copy` in `F1T_OPENF1.SYNC_STATUS`: **Show it**
with `select endpoint, status, row_count from F1T_DEMO.F1T_OPENF1.SYNC_STATUS limit 5;`, and point at the `status`
column. Then carry on with the lesson (the Singapore result, `bin/f1 fivetran raw-winner`, is in the copy).

**The rest later.** While only the sample is loaded, `bin/f1 status` says so. When OpenF1 is open again (a quick
`bin/f1 fivetran widen`; it refuses while OpenF1 is still locked and changes nothing), offer the whole season as in
the steps above: deploy the full configuration, then the learner clicks **Sync Now**. The four sample races are already
loaded and are not fetched again. The saved copy covers those four races only: it never stands in for the full
season, so the full configuration always needs OpenF1.

Credit and licence: the saved copy is OpenF1's data under CC BY-NC-SA 4.0, for non-commercial, educational use (see
`connectors/openf1/snapshot/README.md`). This tutorial is an educational project, so it fits; mention it if asked.

## Common errors

- **The learner already uses a Fivetran API key somewhere** (their own trial, used by another project).
  Generating a new key replaces the old one and breaks whatever used it. Paste the existing key and secret instead.
  The key box also accepts the single combined value that Fivetran's deploy tool uses (base64 of `key:secret`); then
  the secret window isn't needed.
- **The secret window closes straight away** without saving. Something clicked **Cancel** or pressed Esc (often while
  switching windows to copy). Copy the value first, then run the step again.
- **"Fivetran didn't accept the API key".** The key or secret was pasted wrongly, or a new key was generated
  afterwards (that cancels the old one). Generate a key and save both again.
- **"this Fivetran account already has N connections".** The API key belongs to a company account, not a new trial.
  Sign up again with a personal email.
- **A setup test fails** in `bin/f1 fivetran setup --share-service-key`. Usually Lesson 1's script didn't finish. Run `bin/f1 check 1`
  first; when it's green, run `bin/f1 fivetran setup --share-service-key` again.
- **`bin/f1 fivetran deploy` says OpenF1 is locked.** A live F1 session is on (HTTP 401), and OpenF1 locks its free
  API until it ends. Nothing was uploaded. Give the learner the choice in "OpenF1 is locked: the sample data" below.
- **The openf1 sync fails with HTTP 401 (the lock started after the deploy).** The connection's error reads
  `401 Client Error: Unauthorized for url: https://api.openf1.org/...`; no rows were loaded and nothing is wrong in
  Snowflake. Give the learner the same choice: wait (the connection retries by itself every 6 hours, or **Sync Now**
  after the session ends), or `bin/f1 fivetran deploy --sample`, which updates the same connection to read the saved
  copy; then the learner clicks **Sync Now** (or **Start initial sync**, if it never ran).
- **A sync is still running after 15 minutes.** The first sync of the small configuration takes minutes, not hours.
  Check the connection's log in Fivetran for an error and say what it shows.

## Learn more: raw data lands, but it isn't ready

Offer this after the check question (`AGENTS.md`, step 10): "say **next**, or **show me more** to see why the raw
feed needs race engineers". Then show one example at a time in the **Snowflake** tab, in a new SQL file (see `AGENTS.md`,
"Showing something in Snowflake"). Each has a raw query that shows the problem, then a modelled query that shows how
Lesson 3 fixes it. Before Lesson 3 has run, show only the raw query and say "Lesson 3 fixes this". Ask after each
one: "another one, or **next**?"

1. **One driver, many rows.** In the raw data each driver appears once for every race loaded:

       select full_name, count(*) as rows_in_raw from F1T_DEMO.F1T_OPENF1.DRIVERS group by full_name order by full_name limit 5;

   Count drivers from this and you count every one several times. The same query on dbt's `F1.DRIVERS` gives one
   row per driver:

       select full_name, count(*) as rows_after_dbt from F1T_DEMO.F1.DRIVERS group by full_name order by full_name limit 5;

2. **Numbers stored as text.** The gap to the race leader is usually seconds, but thousands of readings say
   `+1 LAP` instead, so the whole column arrives as text, which can't be added up or averaged:

       select gap_to_leader, count(*) as readings from F1T_DEMO.F1T_OPENF1.INTERVALS where try_to_double(gap_to_leader) is null group by 1 order by 2 desc;

   dbt keeps the label and adds a number column next to it, empty where there's no number:

       select gap_to_leader, gap_to_leader_seconds from F1T_DEMO.F1.INTERVALS where session_key = 9896 and gap_to_leader in ('+1 LAP', '54.213') group by 1, 2;

3. **The obvious join finds nothing.** The starting grid is stored under the *qualifying* session; the result under
   the *race*. Joining them on the session, as anyone would first try, matches no rows at all:

       select count(*) as matches from F1T_DEMO.F1T_OPENF1.STARTING_GRID g join F1T_DEMO.F1T_OPENF1.SESSION_RESULT r on r.session_key = g.session_key and r.driver_number = g.driver_number;

   The briefing notes dbt writes tell the AI the right way to join them:

       select join_name, description from F1T_DEMO.AGENTS.DBT_JOINS where join_name = 'qualifying_to_race';

4. **Time without a place.** Times are stored in UTC, with the local offset as a separate piece of text:

       select session_name, date_start, gmt_offset from F1T_DEMO.F1T_OPENF1.SESSIONS where session_key = 9896;

   Add the offset and the race started at 20:00 local time. dbt's briefing notes say so, so the AI doesn't report the
   wrong hour:

       select column_name, description from F1T_DEMO.AGENTS.DBT_COLUMNS where table_name ilike '%.sessions' and column_name = 'gmt_offset';

Close with one line: Fivetran's job is a faithful copy; turning it into something you can count, join and trust is
the transformation layer's job, and that is Lesson 3. Session 9896 is the Singapore race; with another race
configuration, pick a race from `F1T_OPENF1.SESSIONS`.

## Tell me more (Deep track)

- *(Deep)* The race connector's configuration has a `data_source` key: `api` (the default for the small and full
  configurations: never the saved copy), `saved_copy` (the sample configuration) or `api_then_saved_copy` (use the API,
  and the copy if OpenF1 answers 401). The copy is uploaded with the connector, so it works on Fivetran's servers.
- *(Deep)* The connectors live in `connectors/` in the tutorial folder: one Python file each. Fivetran runs them on its
  servers on a schedule (every 6 hours here) and keeps their place (the *state*), so a failed sync resumes.
- The connection name `f1t_openf1` becomes the schema `F1T_OPENF1` in Snowflake: one table per OpenF1 endpoint.
- Fivetran adds `_fivetran_synced` (when the row arrived) and keeps deleted rows marked rather than losing them, so
  you can always explain where a number came from.
- The OpenF1 connector waits 2.1 seconds between calls and skips car telemetry; the documents connector obeys the FIA
  site's robots.txt and waits 10 seconds between pages. Being a polite client is part of building connectors.


## Guided product tour

Use `lessons/ui-learning.md` for this stage: show the learner an observed example in the product UI, offer
concept choices or **next**, and recap what was learned, built and verified before continuing.

If preflight finds a same-named destination not recorded by this tutorial, inspect it with the learner. For a fresh
build use a new prefix; reuse it only if the learner chooses that and explicitly add `--reuse-existing`.
