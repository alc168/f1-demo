# Lesson 3: dbt makes it trustworthy

The learner starts a dbt trial and makes a token. The tutor creates the dbt project by API, types two small files in
dbt Studio, and the learner commits them and runs the job. dbt turns the raw F1 data into tested, described tables,
and writes the context layer the agent will read in Lesson 4.

## Concept card

Picture: dbt is the race engineers. They check the raw feed, turn car numbers into drivers and teams for that season,
work out positions, places gained, overtakes and points, and write the briefing notes that say what each table shows
and how the data fits together.

- **Raw versus modelled:** Fivetran's copy is faithful but raw (car 4, not a name). **dbt** turns it into clean,
  tested tables in the language fans and commentators use: drivers and teams, positions, overtakes, and drivers'
  and constructors' points. One clear meaning each: one row per driver per race, names attached.
- A dbt project is **SQL plus descriptions plus tests**, kept in git. The **dbt platform** runs it on a schedule,
  keeps the history, and gives the team one place to edit, review and see what ran.
- **The identity problem:** car numbers get reused and drivers change teams between seasons. So our project builds a
  `driver_id` from the driver and the season, records the team for every session, and tests that it is unique.
- **Descriptions and grain** ("what one row means") are written next to the SQL. They help people today, and they
  are exactly what an AI agent needs.
- At the end of each run, our project **publishes that knowledge** to four small tables (schema `AGENTS`): the
  context layer.

## Steps

| Who | What |
|---|---|
| Tutor | Opens https://www.getdbt.com/signup in the browser. Says: "Use an email that doesn't already have a dbt login, so this trial stays separate from any company account." |
| Learner | Signs up and confirms the email. If dbt offers to set up a project or connect a warehouse, they click **Skip** (or close it): the tutor creates the project. |
| Tutor | Reads the address in the browser's address bar (for example `https://ab123.us1.dbt.com/...`; it isn't secret) and runs `bin/f1 dbt host <that address>`. |
| Learner | Makes a token. Say: "Click the **gear** or **your name** (top or bottom left), then **Account settings**, then **API tokens** → **Personal tokens**, then **Create personal access token**. Any name is fine." dbt shows the token once: take **no screenshot** of that page, and read none of its text, until they say they have copied it and moved on. |
| Tutor | `bin/f1 secret dbt_token`. Say: "Click the **copy** icon next to the token. In the small Mac window (check behind your browser if you don't see it), click in the box, press **Cmd+V**, then **Save**. I never see it." |
| Tutor | Ask separately: "May I send the Snowflake service user’s private key to dbt so it can connect?" Only on yes, run `bin/f1 dbt setup --share-service-key`: creates the project `F1T F1 analyst`, the Snowflake connection (as the service user, with its key read from your Mac and never shown), a dbt-managed git repository, two environments and a job. It first checks the trial has no other project; if it has one, see Common errors. Say one line per object, in plain words. |
| Tutor | **If setup says the account already has a project** (a trial allows one), stop and offer the three options below in plain words, then follow the learner's choice. |
| Learner | Opens the **studio** link that setup printed (the tutor clicks it in the browser if it can). If Studio shows **Initialize dbt project**, the learner clicks it. |
| Tutor | Puts in the two files, in the browser: `bin/f1 dbt files --copy dbt_project.yml`, opens `dbt_project.yml` in Studio's file list, clicks in the editor, presses Cmd+A then Cmd+V. Then `bin/f1 dbt files --copy packages.yml`, creates a file named `packages.yml` at the top level (next to `dbt_project.yml`) and pastes the same way: click the **Save As** button at the top right of the editor (Cmd+S alone may do nothing for a new file); in the **Save As** box at the top, replace the suggested name (it may read `/packages:.sql`) with `/packages.yml` and click **OK** (Return may not confirm). Pasting from the browser pane usually does nothing here: say "Click inside the editor, then press **Cmd+A** and **Cmd+V**" at once, then check with a screenshot. Show the two short files and explain each in one line. |
| Learner | Saves the work to the project's history. Give these as numbered steps, one message, then wait for "done": "In the **dbt** tab (titled 'dbt Studio'): 1. On the left, under **Version control**, click the button **Commit and sync**. 2. A window opens with a box for a message. Type `F1 tutorial`. 3. Click the button at the bottom of that window that commits (**Commit Changes**). 4. When it's done, the button on the left changes to **Create a pull request on GitHub** (or **Merge this branch to main**). Don't click that one; just tell me 'done'." If Studio first asks for a **branch** (dbt protects `main`): "Type `f1` as the branch name and click **Create**", then the same steps, then **Merge this branch to main**. |
| Learner | Answers the predict question. |
| Tutor | `bin/f1 dbt run --wait 15`: starts the job (`dbt build`) and waits, usually 2 to 4 minutes. Open the **job** link in the browser so the learner can watch the steps go green. Meanwhile, the team principal question or "tell me more". |
| Tutor | `bin/f1 dbt winner`: the Singapore winner, now with a name. |
| Tutor | `bin/f1 dbt context`: the four context tables, one join rule (`qualifying_to_race`) and the start of the dataset guide. Point at the join's description: "That sentence is written for an AI. It's a line of the briefing notes." |
| Tutor | `bin/f1 check 3` |
| Tutor | If the full season is still loading (`bin/f1 status`), suggest pausing here: "Lesson 4 is better with the whole season. Come back later and say **Start the F1 tutorial**." Meanwhile, offer `lessons/explore.md`. |

### If the dbt account already has a project

A dbt trial allows one project. Say: "Your dbt account already has a project, `<name>`. We can (1) reuse it, (2)
delete it if you don't need it, or (3) start a new dbt trial with another email. Reusing changes nothing you already
have." Recommend 1 if they use the project, 2 if it's an empty one from dbt's welcome screens.

1. **Reuse it.** `bin/f1 dbt setup --share-service-key --reuse-project`. The tutorial adds its own connection, an environment called
   `F1T production` that reads only a branch called `f1-tutorial`, and a job. On that branch the tutorial's
   `dbt_project.yml` replaces theirs and skips their own models and macros, so they can't clash with the tutorial's. Their main branch, environments and jobs
   stay as they are, and removal later deletes only what the tutorial added. Then:

   | Who | What |
   |---|---|
   | Learner | Opens the **studio** link. Say: "In the **dbt** tab (titled 'dbt Studio'), top left: click the branch name, then **Create branch**, type `f1-tutorial`, then **Create**." (If `f1-tutorial` already exists, check it out instead.) |
   | Tutor | Reads the branch name Studio now shows at the top left. Studio sometimes picks its own name (for example `<user>-patch-1`): then run `bin/f1 dbt branch <that name>` so the tutorial's environment reads that branch. |
   | Tutor | On that branch only, replaces `dbt_project.yml` and adds `packages.yml`, exactly as in the main steps above (copy, Cmd+A, Cmd+V, then Save As `/packages.yml` with the **Save As** button). Nothing is deleted: the new `dbt_project.yml` tells dbt to skip the project's own models and macros, so only the tutorial's models are built. Say first: "This only changes the new branch. Your main branch keeps all your files." |
   | Learner | Commits, with the same numbered steps as above. **Don't merge this branch, and don't create a pull request**: it stays separate from main. |
   | Tutor | Continues with the predict question and `bin/f1 dbt run --wait 15` below. |

2. **Delete it.** Only if the learner doesn't need it: the deletion is their click. Say: "**Account settings** →
   **Projects** → the project → **Delete**, then confirm." Then `bin/f1 dbt setup --share-service-key` again and carry on as normal.
3. **New trial.** The learner signs up again with another email (for example with `+f1` before the `@`), signs in,
   makes a token; then `bin/f1 dbt host <new address>`, `bin/f1 secret dbt_token` and `bin/f1 dbt setup --share-service-key`.

The two files say: "use the F1 models from the tutorial's public repo" (`packages.yml`) and "the prefix is F1T"
(`dbt_project.yml`). Everything else (about 30 models, their tests and descriptions) comes from that package.

## Predict

Before the run: "Lesson 2 showed the Singapore winner as a car number. Could we just look that number up in the
list of drivers to get the name? What could go wrong?"

(It works for one season, but car numbers move: a number is retired, given back, or used by someone else in
another year. Joining on the number alone can attach the wrong person. Our models build `driver_id` from the driver
and the season and test that it is unique, so a wrong join fails the run instead of giving a wrong answer.)

## Win

The Singapore winner has a name, the tests passed, and the context layer exists: plain-language descriptions, the
grain of every table and the right join rules, sitting in Snowflake next to the data.

**Show it:** in the **Snowflake** tab, a new SQL file (see `AGENTS.md`, "Showing something in Snowflake"). The same
question as Lesson 2, now on dbt's tables:

    select m.meeting_name, r.position, r.driver_number, d.full_name from F1T_DEMO.F1.SESSION_RESULT r join F1T_DEMO.F1.SESSIONS s on s.session_key = r.session_key join F1T_DEMO.F1.MEETINGS m on m.meeting_key = s.meeting_key join F1T_DEMO.F1.SESSION_ENTRIES e on e.session_key = r.session_key and e.driver_number = r.driver_number join F1T_DEMO.F1.DRIVERS d on d.driver_id = e.driver_id where m.meeting_name ilike '%Singapore%' and s.session_name = 'Race' and r.position <= 3 order by r.position;

Point at the new `full_name` column. Then the briefing notes themselves:

    select table_name, description from F1T_DEMO.AGENTS.DBT_TABLES;

Point at the `session_result` row: one plain sentence saying what one row is. The AI reads this before it writes SQL.

## Talking to the team principal

"dbt is where the meaning of the data lives: what each table means, how they join, and the tests that prove
it. The same meaning becomes the AI's context, so the AI gets the same answers as the team's own reports."

If they ask: "Why pay for the dbt platform when dbt Core is free?"
Answer: dbt Core is the engine. The platform runs it reliably on a schedule, keeps the history of every run, gives
the team one place to edit and review changes without installing anything, and adds what larger teams need (CI
checks before a change goes live, documentation, the semantic layer, access control). It's the difference between a
script on someone's laptop and a service the team can depend on.

## Check yourself

1. "The raw data said 'car 4 won'. Why is that not good enough for a commentator, an analyst, or an AI?"
   Good answers mention: people talk in drivers and teams, not numbers; numbers are reused and drivers change teams; the name has to be joined in the right
   way, per season; dbt does that once, tested, for everyone.
2. "Where does the AI's context come from, and who keeps it up to date?"
   Good answers mention: the descriptions, grains and joins the data team writes in dbt; they are published on every
   run, so the context changes when the models change.

## Expected output

`bin/f1 dbt setup --share-service-key` ends with:

    ✓ job: F1T build (runs dbt build; you start it)

`bin/f1 dbt run --wait 15` starts the job and ends with `✔ dbt job: Success (...)`.

`bin/f1 dbt winner` prints the meeting, the winner's full name, the car number and the `driver_id`.

`bin/f1 check 3` shows the job's last run, four AGENTS tables with rows, and the named winner, then "Lesson 3 is
complete."

## Common errors

- **"this dbt account already has a project"** (dbt: "You can only have 1 active project on this plan"). Offer the
  three options above.
- **Reused project: "dbt found two resources with the database representation ..."**. The branch's `dbt_project.yml`
  is not the tutorial's, so dbt still reads the learner's own models. Paste the tutorial's version again
  (`bin/f1 dbt files --copy dbt_project.yml`), commit, and run again.
- **The job ran the old files (reused project).** The environment reads a different branch from the one the learner
  committed to. Run `bin/f1 dbt branch <the branch name shown in Studio>` and run again.
- **Someone merges `f1-tutorial` into main** by mistake. That would replace the learner's project on main. Revert the
  merge in their git provider, or ask for help; the tutorial never merges it.
- **Typing in Studio's editor doesn't work** in the browser. The learner clicks in the editor and presses Cmd+A,
  then Cmd+V (the tutor has already copied the file).
- **`bin/f1 secret dbt_token` says "nothing saved: ... too short".** The **Copy** button hadn't copied the token, so
  something else was pasted (it may have been an old code). Ask them to click **Copy** again next to the token and run
  the command again. Don't open the token page to look.
- **"dbt didn't accept the token"**. The token was pasted wrongly, or it's a service token. Make a personal access
  token and save it again.
- **The job ran the old files (or finished in ~18 seconds with "Nothing to do").** The commit is on a branch, not on `main` (or Studio showed **Create branch** because `main` is protected, so edits were saved without being committed). In Studio, create/switch to branch `f1`, **Commit and sync**, then click **Merge this branch to main**, and run `bin/f1 dbt run --wait 15` again.
- **The run fails at "dbt deps"**. `packages.yml` is wrong or in a folder. It must be at the top level, next to
  `dbt_project.yml`, with exactly the text from `bin/f1 dbt files`.
- **The run fails with a Snowflake permission error**. Lesson 1's script didn't finish; `bin/f1 check 1` shows what
  is missing.
- **A test fails**. Read the test's name in the run log aloud: that's the point of tests. Usually the data is still
  syncing; wait for `bin/f1 fivetran status` to show a success, then `bin/f1 dbt run --wait 15` again.

## Tell me more (Deep track)

- The package's models are in `dbt/models` in the tutorial folder: staging models rename and type the raw columns;
  the F1 models join them into facts (results, laps, pit stops, weather). Open one with the learner.
- Each model has a YAML file with descriptions, the grain (`primary_key`) and tests (`unique`, `not_null`,
  relationships). `meta.agent_catalog` marks the ones the agent may see.
- The `publish_agents_schema` macro runs at the end of a successful production run and writes `AGENTS.ROOT`,
  `DBT_TABLES`, `DBT_COLUMNS` and `DBT_JOINS`, then grants the analyst role read access. A development run in Studio
  writes to `F1_DEV` and doesn't publish.
- Production runs as the service user with the transformer role; the agent will read as a different user with a
  read-only role. Separating who builds from who reads is basic governance.


## Guided product tour

Use `lessons/ui-learning.md` for this stage: show the learner an observed example in the product UI, offer
concept choices or **next**, and recap what was learned, built and verified before continuing.

For a custom prefix, the generated root project grants the matching `<PREFIX>_ANALYST` role and the job passes
`f1_prefix`. Existing jobs and Studio files are not rewritten by an update: inspect them in dbt, update the two
generated files and job command if needed, then rerun. Check the observed result before claiming the build passed.
