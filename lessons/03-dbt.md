# Lesson 3: dbt makes it trustworthy

The learner starts a dbt trial and makes a token. Claude creates the dbt project by API, types two small files in
dbt Studio, and the learner commits them and runs the job. dbt turns the raw F1 data into tested, described tables,
and writes the context layer the agent will read in Lesson 4.

## Concept card

Picture: dbt is the librarian. It checks every book that arrives, puts a proper label on it, and writes the
catalogue that says what each shelf holds and which books go together.

- **Raw versus modelled:** Fivetran's copy is faithful but raw (car 4, not a name). **dbt** turns it into clean,
  tested tables with one clear meaning each: one row per driver per race, names attached.
- A dbt project is **SQL plus descriptions plus tests**, kept in git. The **dbt platform** runs it on a schedule,
  keeps the history, and gives the team one place to edit, review and see what ran.
- **The identity problem:** car numbers get reused by different drivers over the years. So our project builds a
  `driver_id` from the driver and the season, and tests that it is unique.
- **Descriptions and grain** ("what one row means") are written next to the SQL. They help people today, and they
  are exactly what an AI agent needs.
- At the end of each run, our project **publishes that knowledge** to four small tables (schema `AGENTS`): the
  context layer.

## Steps

| Who | What |
|---|---|
| Claude | Opens https://www.getdbt.com/signup in the browser. Says: "Use an email that doesn't already have a dbt login, so this trial stays separate from any company account." |
| Learner | Signs up and confirms the email. If dbt offers to set up a project or connect a warehouse, they click **Skip** (or close it): Claude creates the project. |
| Claude | Reads the address in the browser's address bar (for example `https://ab123.us1.dbt.com/...`; it isn't secret) and runs `bin/f1 dbt host <that address>`. |
| Learner | Makes a token. Say: "Click the **gear** or **your name** (top or bottom left), then **Account settings**, then **API tokens** → **Personal tokens**, then **Create personal access token**. Any name is fine." dbt shows the token once. |
| Claude | `bin/f1 secret dbt_token`. Say: "Click the **copy** icon next to the token. In the small Mac window, click in the box, press **Cmd+V**, then **Save**. I never see it." |
| Claude | `bin/f1 dbt setup`: creates the project `F1T F1 analyst`, the Snowflake connection (as the service user, with its key read from your Mac and never shown), a dbt-managed git repository, two environments and a job. It first checks the trial has no other project; if it has one, see Common errors. Say one line per object, in plain words. |
| Learner | Opens the **studio** link that setup printed (Claude clicks it in the browser if it can). If Studio shows **Initialize dbt project**, the learner clicks it. |
| Claude | Puts in the two files, in the browser: `bin/f1 dbt files --copy dbt_project.yml`, opens `dbt_project.yml` in Studio's file list, clicks in the editor, presses Cmd+A then Cmd+V. Then `bin/f1 dbt files --copy packages.yml`, creates a file named `packages.yml` at the top level (next to `dbt_project.yml`) and pastes the same way. Then deletes the `models/example` folder (right-click → Delete). If pasting doesn't work, say: "Click inside the editor, then press **Cmd+A** and **Cmd+V**." Show the two short files and explain each in one line. |
| Learner | Saves the work to the project's history. Say: "Top left, click **Commit and sync**, type `F1 tutorial` as the message, then click **Commit changes**." If Studio first asks for a **branch** (dbt protects `main`): "Type `f1` as the branch name and click **Create**. Then **Commit and sync**, then **Merge this branch to main**." Wait for "done". |
| Learner | Answers the predict question. |
| Claude | `bin/f1 dbt run --wait 15`: starts the job (`dbt build`) and waits, usually 2 to 4 minutes. Open the **job** link in the browser so the learner can watch the steps go green. Meanwhile, the business leader question or "tell me more". |
| Claude | `bin/f1 dbt winner`: the Singapore winner, now with a name. |
| Claude | `bin/f1 dbt context`: the four context tables, one join rule (`qualifying_to_race`) and the start of the dataset guide. Point at the join's description: "That sentence is written for an AI. It's the catalogue entry." |
| Claude | `bin/f1 check 3` |
| Claude | If the full season is still loading (`bin/f1 status`), suggest pausing here: "Lesson 4 is better with the whole season. Come back later and say **Start the F1 tutorial**." |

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

## Talking to a business leader

"dbt is where the business meaning of the data lives: what each table means, how they join, and the tests that prove
it. The same meaning becomes the AI's context, so the AI gets the same answers as the dashboards."

If they ask: "Why pay for the dbt platform when dbt Core is free?"
Answer: dbt Core is the engine. The platform runs it reliably on a schedule, keeps the history of every run, gives
the team one place to edit and review changes without installing anything, and adds what larger teams need (CI
checks before a change goes live, documentation, the semantic layer, access control). It's the difference between a
script on someone's laptop and a service the business can depend on.

## Check yourself

1. "The raw data said 'car 4 won'. Why is that not good enough for an analyst, or an AI?"
   Good answers mention: numbers are reused and mean nothing to a reader; the name has to be joined in the right
   way, per season; dbt does that once, tested, for everyone.
2. "Where does the AI's context come from, and who keeps it up to date?"
   Good answers mention: the descriptions, grains and joins the data team writes in dbt; they are published on every
   run, so the context changes when the models change.

## Expected output

`bin/f1 dbt setup` ends with:

    ✓ job: F1T build (runs dbt build; you start it)

`bin/f1 dbt run --wait 15` starts the job and ends with `✔ dbt job: Success (...)`.

`bin/f1 dbt winner` prints the meeting, the winner's full name, the car number and the `driver_id`.

`bin/f1 check 3` shows the job's last run, four AGENTS tables with rows, and the named winner, then "Lesson 3 is
complete."

## Common errors

- **"this dbt account already has a project"**. The trial allows one project. If dbt's welcome screens made one,
  the learner deletes it (Account settings → Projects → the project → Delete); then run `bin/f1 dbt setup` again.
- **Typing in Studio's editor doesn't work** in the browser. The learner clicks in the editor and presses Cmd+A,
  then Cmd+V (Claude has already copied the file).
- **"dbt didn't accept the token"**. The token was pasted wrongly, or it's a service token. Make a personal access
  token and save it again.
- **The job ran the old files.** The commit is on a branch, not on `main`. In Studio click **Merge this branch to
  main**, then `bin/f1 dbt run --wait 15` again.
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
