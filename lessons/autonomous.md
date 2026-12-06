# Fast path: learn while I build

The learner chose **Fast path** so you do the setup while they learn. First give the project overview and ensure the
learner chose this path; then start Lesson 0. Fast changes the setup pace, not the teaching. The learner should come
away able to explain what Fivetran, Snowflake and dbt each do for the F1 feed, and why shared data context can help
an agent. Interleave lessons with the build rather than collecting all answers or waiting for the analyst to be
finished first. Use the lesson files for the details and keep the safety rules in `AGENTS.md`.

If the learner says **install everything and ask me later**, honor that pace. Give the same project overview and a
brief concept explanation when each component appears, then build and verify the pipeline. Save the predictions,
check questions and agent comparison for when they want to explore. Tell them what is ready, what is still loading,
and offer `lessons/context-experiment.md` or `lessons/explore.md` as soon as the build is usable. Lesson checks are
historical technical evidence; do not present them as proof that the learner answered a question.

After saving the learner's mode and chosen track, read `lessons/00-destination.md` and show its concept card. Unless
the learner deferred questions, ask its predict question before `bin/f1 peek`, then show the actual result and
continue Lesson 0. Do not make trial sign-ups or background work a prerequisite for this first interaction.

As the build proceeds, introduce each stage when it is relevant, and ask for trial choices, sign-ins, credentials,
consent and other required input when needed. Start independent long-running syncs and builds in the background
where the host supports it; teach the next ready concept while they run, and answer the learner promptly. Never
claim an unfinished result is complete or mark a lesson complete until its checks pass. If a needed result is not
ready, explain what is running, offer an independent concept or question, and return to the result when it is ready.

Explain that configuration is being done in their own trial with their consent. In production, apply the organisation’s permissions, review and governance requirements.

## 0. Readiness checks

1. **MCP & Browser control:** Confirm `f1t-analyst` MCP is set up (`bin/f1 setup` already ran) and test that browser
   tools work (e.g. `list_pages`). If browser tools aren't active yet, offer the option to switch to **Claude Code**
   (where browser use is likely already installed) or **Codex**, or finish the Chrome setup first (in Antigravity:
   ensure Node.js/`npx` is installed, configure `chrome-devtools` in `~/.gemini/config/mcp_config.json` with
   `--autoConnect`, have the learner enable `chrome://inspect/#remote-debugging` in Chrome, restart in a new chat if
   needed, and verify with `list_pages`).
2. **Trial tabs:** Open the relevant tab and ask the learner to sign up or log in when each service is needed:
   - Tab 1: **Snowflake** (`https://app.snowflake.com`)
   - Tab 2: **Fivetran** (`https://fivetran.com`)
   - Tab 3: **dbt** (`https://cloud.getdbt.com`)
   Use existing signed-in tabs when available. Do not require all three sign-ins before starting Lesson 0.

Also run `bin/f1 preflight openf1` and `bin/f1 preflight chat --dir <the folder this chat was opened in>` and say what they
print: OpenF1's free API locks during live F1 sessions (Lesson 2 then offers the saved sample), and the analyst's tools
(Lesson 4) load only in a chat opened in the tutorial folder.

## 1. Choices as needed

Ask one at a time, in plain words. Recommend an answer each time.

1. **Trials.** For each of Snowflake, Fivetran and dbt: "A new free trial, or one you already have?" Say what that
   means:

   | | New trial | A trial they already have |
   |---|---|---|
   | Snowflake | 30 days, free credits | Must be their own trial, with the ACCOUNTADMIN role. The tutorial only adds things named `F1T_...` |
   | Fivetran | 14 days | Uses its remaining days. Their other connections stay as they are. An account that looks like a company account is refused |
   | dbt | 14 days, one project | A trial allows **one project**. If theirs has one, you check it and suggest reusing it or deleting it (step 2) |

   A work email that already has a Fivetran or dbt login can't start a new trial: use a personal email, or `+f1`
   before the `@`. Never use a company's account (theirs, a customer's, a shared team account).
2. **How much data.** "The whole 2025 season (loads in the background over a few hours; best answers), or four races
   (ready in minutes; enough to see it work)?" Recommend the whole season.
3. **The local AI model.** Ask as Lesson 5 says (Ollama in their own Applications folder, the download sizes, removed
   by "remove the F1 tutorial"). Without it, document search falls back to keywords and Lesson 5's check stays red.
4. **The up-front OK.** "Because these are dedicated trial accounts for this tutorial, I can enter the SQL/YAML, run
   the Snowflake setup script, start the two Fivetran syncs, and commit the dbt project for you for speed (production environments need their own permissions, review and governance). May I do those configuration steps for you?" On
   yes: `bin/f1 consent`. On no: they make those clicks during the sitting below.

Ask these choices when they become relevant; do not delay the first lesson to collect them all. Explain each
upcoming person-only step briefly, and keep the learner engaged with the current lesson during background work.

## 2. The sitting: only what a person must do

Follow the order below. Name the website and tab first in every instruction, and give windows as numbered steps.
For a trial they already have, they sign in instead of signing up.

| Who | What |
|---|---|
| Tutor | Introduce Lesson 0 and the raw timing feed. Ask its prediction unless the learner deferred questions. |
| Learner | **Snowflake:** signs up (or signs in), as in Lesson 1. The tutor checks the trial banner and the ACCOUNTADMIN role, and looks for an earlier `F1T_DEMO`. |
| Tutor | `bin/f1 keys`, `bin/f1 snowflake setup-sql --copy`, pastes the script into a new SQL file in Snowsight. With `bin/f1 consent`, clicks **▾** next to **Run**, then **Run All** (otherwise the learner clicks **Run All**). |
| Tutor | `bin/f1 snowflake account <identifier>` from the result. |
| Learner | **Fivetran:** signs up (or signs in) and makes an API key (Lesson 2). |
| Learner + tutor | From a safe page, hand browser control to the learner before they navigate to API Key. They copy the key and secret privately, close the secret page, then paste each into the small Mac windows from `bin/f1 secret fivetran_api_key` and `bin/f1 secret fivetran_api_secret`. Never inspect the credential page. |
| Tutor | `bin/f1 preflight fivetran`: say its lines in plain words. Ask separately before sending the Snowflake service private key to Fivetran. Only on approval, run `bin/f1 fivetran setup --share-service-key` and `bin/f1 fivetran deploy` (four races first; it's quick and proves the path). If it says OpenF1 is locked (a live F1 session), nothing was uploaded: ask the learner once, in plain words, whether to **load the sample now** (`bin/f1 fivetran deploy --sample`: the same four races from the saved copy that ships with the tutorial; the rest of the season later) or wait for the session to end (`lessons/02-fivetran.md`, "OpenF1 is locked: the sample data"). |
| Tutor or learner | With the up-front OK: `bin/f1 fivetran start`. Without it: the learner clicks **Start initial sync** on both connections. |
| Learner | **dbt:** signs up (or signs in), skips dbt's own setup screens. The tutor runs `bin/f1 dbt host <address>`. The learner makes a personal access token (Lesson 3). |
| Learner + tutor | Hand browser control over before navigating to the token page. The learner creates and copies the token, closes its drawer, then uses `bin/f1 secret dbt_token` as above. |
| Tutor | `bin/f1 preflight dbt`. If it lists a project already there, say its suggestion: **delete** a project that looks empty (the learner's click, in dbt) or **reuse** one in use (`--reuse-project`, Lesson 3's reuse steps). Or a new trial. Follow their choice. |
| Tutor | Ask separately before sending the Snowflake service private key to dbt. Only on approval, run `bin/f1 dbt setup --share-service-key` (add `--reuse-project` if chosen). In Studio: puts in the two files (Lesson 3). With the up-front OK, the tutor clicks **Initialize dbt project** if Studio shows it, and **Commit and sync** (message `F1 tutorial`). Without it, the learner does, with numbered steps. If Studio protects `main` and shows **Create branch** instead, create `f1`, **Commit and sync**, then **Merge this branch to main**. Look at the screen again before every click. |
| Tutor | If they said yes to the local model: `bin/f1 ollama all`. If the Mac asks to allow or open Ollama, the learner clicks **Allow** / **Open**. |
| Tutor | Once person-only setup is done, continue teaching while the remaining build runs. The learner can also pause and resume later. |

## 3. Build while teaching

Continue the lesson loop below while these tasks run. Report meaningful changes, and ask the lesson's questions
without waiting for unrelated background work. If a task needs a finished sync, wait for that prerequisite.

1. `bin/f1 fivetran status` every minute or so until both connections show a last success.
   If one is still syncing, the status link's **Active sync** drawer shows the extraction stage and row counts;
   report meaningful changes, not the same "syncing" line repeatedly.
2. `bin/f1 check 0`, `bin/f1 check 1`, `bin/f1 check 2`. Fix any red line (the lesson's "Common errors").
3. If they chose the whole season: `bin/f1 fivetran widen`, then `bin/f1 fivetran start` with the up-front OK
   (otherwise ask them to click **Sync now** on both connections when they're back). If `widen` says OpenF1 is locked,
   it changed nothing: carry on with the sample (Lessons 3 and 4 work with the four races), and try `widen` again
   later. `bin/f1 status` reminds you while only the sample is loaded.
4. `bin/f1 dbt run --wait 15`, then `bin/f1 check 3`.
5. `bin/f1 mcp add analysts` (sets up `analyst/` and `analyst-no-context/` so the learner can jump straight into
   testing the working AI analyst and the with/without-context comparison right away).
6. **Embeddings (Step 2 — optional):** Once the structured AI analyst is working (or in the background after the
   learner has seen the Lesson 4 win), offer **Lesson 5 (Embeddings)** as Step 2: if they said yes to the local
   model, run `bin/f1 embed` (~389 initial passages in under a minute; ~18,000 passages after full-season documents
   sync) and `bin/f1 check 5`.
7. Whole season: it keeps loading. Say so, and when it's done (`bin/f1 status`, or when they come back): run
   `bin/f1 refresh` to wait for both syncs, rebuild dbt and update document search, then continue. While it loads, offer
   `lessons/explore.md`: a look around what was built in each account.

## 4. Teach alongside the build

Unless the learner deferred questions, walk through the six stages in order, one lesson at a time, on their chosen
track. If they deferred them, offer their own F1 question or a context comparison when the build is ready. For each
lesson they choose to visit:

1. `bin/f1 map N` and one line: what this stage does.
2. The concept card, starting with the F1 team picture. Use at most three bullets on Express and offer more detail.
   Explain how the stage solves a problem caused by the previous stage and what it passes to the next.
3. Ask the lesson's prediction and wait for the learner's guess before the key step.
4. **The win: show it when ready, then ask about it.** Show it where it lives, in the browser panel, as the
   lesson's **Show it** line says (`AGENTS.md`, step 6), and point at the value that matters. Say what you did to
   get there in two lines. The `bin/f1` win commands (`bin/f1 fivetran raw-winner`, `bin/f1 dbt winner`,
   `bin/f1 dbt context`, `bin/f1 search ...`) tell you which value to look for.
5. The "talking to the team principal" line.
6. The first check question on Express, or both on Deep, about what is on screen; save the learner's answers.
7. Once its checks pass, recap what the learner saw, what was built or proven in that lesson, and its key concepts
   in plain language. Connect the stage to why context matters for AI agents, using the guidance in `AGENTS.md` step
   9. Do not claim a lesson is complete before its checks pass or overstate what its evidence proves.
8. Offer **next** or one or two named concepts to explore in simple terms with an example from the data or setup
   (`AGENTS.md`, step 10). For a chosen concept, show an actual example in the relevant product UI whenever possible,
   identifying the specific value; use an observed tool result or clear learner directions if the UI is unavailable.
   Include the lesson's **Learn more** material if it has any. Wait for the learner's choice.

Lessons 4 and 6 need the learner: in Lesson 4 they write their own question here and ask it again in the
`analyst-no-context` folder; in Lesson 6 they ask the second agent and do the teach-back. Run those steps as the
lessons say, then `bin/f1 check 4` and `bin/f1 check 6`. Finish with `lessons/finish.md` (the lessons are finished: what was learned,
the hypothesis and conclusion, ideas to explore, and stop, continue later, or delete the tutorial). The demo script is
optional.
