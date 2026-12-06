# Automated mode: build it for me, explain after

The learner chose **Automated mode** to let you build while they focus on learning how it works. Your job: verify
MCP and browser control are working up front, have them open their 3 logged-in trial tabs, ask everything up front,
configure the rest as quickly as possible, then walk them through what was built. The lesson files still hold the
detail (exact buttons, errors, what to say); this file only sets the order. Keep the safety rules in `AGENTS.md`.

Make sure the learner understands: **because these are dedicated free trial accounts for learning, it is okay for
Antigravity, Claude or Codex to do the configuration entries for speed. In any production environment, you should
never let an agent do this.**

## 0. Up-front readiness check (do this first)

1. **MCP & Browser control:** Confirm `f1t-analyst` MCP is set up (`bin/f1 setup` already ran) and test that browser
   tools work (e.g. `list_pages`). If browser tools aren't active yet, offer the option to switch to **Claude Code**
   (where browser use is likely already installed) or **Codex**, or finish the Chrome setup first (in Antigravity:
   ensure Node.js/`npx` is installed, configure `chrome-devtools` in `~/.gemini/config/mcp_config.json` with
   `--autoConnect`, have the learner enable `chrome://inspect/#remote-debugging` in Chrome, restart in a new chat if
   needed, and verify with `list_pages`).
2. **3 trial tabs open and logged in:** Ask the learner to open **3 tabs** in Chrome and sign up / log in to their
   dedicated free trials:
   - Tab 1: **Snowflake** (`https://app.snowflake.com`)
   - Tab 2: **Fivetran** (`https://fivetran.com`)
   - Tab 3: **dbt** (`https://cloud.getdbt.com`)
   Once all 3 tabs are logged in and visible to your browser tools, move to step 1.

## 1. Questions up front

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
   the Snowflake setup script, start the two Fivetran syncs, and commit the dbt project for you for speed (in any
   production environment, you should never let an agent do this). May I do those configuration steps for you?" On
   yes: `bin/f1 consent`. On no: they make those clicks during the sitting below.

Then say the plan in at most five lines: what they'll do now, what you'll do after, and that they can leave once
you say "that's everything I need from you".

## 2. The sitting: only what a person must do

Follow the order below. Name the website and tab first in every instruction, and give windows as numbered steps.
For a trial they already have, they sign in instead of signing up.

| Who | What |
|---|---|
| Tutor | `bin/f1 peek` (Lesson 0's live look; no need to show it yet). |
| Learner | **Snowflake:** signs up (or signs in), as in Lesson 1. The tutor checks the trial banner and the ACCOUNTADMIN role, and looks for an earlier `F1T_DEMO`. |
| Tutor | `bin/f1 keys`, `bin/f1 snowflake setup-sql --copy`, pastes the script into a new SQL file in Snowsight. With `bin/f1 consent`, clicks **▾** next to **Run**, then **Run All** (otherwise the learner clicks **Run All**). |
| Tutor | `bin/f1 snowflake account <identifier>` from the result. |
| Learner | **Fivetran:** signs up (or signs in) and makes an API key (Lesson 2). |
| Learner + tutor | `bin/f1 secret fivetran_api_key` and `bin/f1 secret fivetran_api_secret`: the learner copies each value and pastes it into the small Mac window. |
| Tutor | `bin/f1 preflight fivetran`: say its lines in plain words. Then `bin/f1 fivetran setup` and `bin/f1 fivetran deploy` (four races first; it's quick and proves the path). |
| Tutor or learner | With the up-front OK: `bin/f1 fivetran start`. Without it: the learner clicks **Start initial sync** on both connections. |
| Learner | **dbt:** signs up (or signs in), skips dbt's own setup screens. The tutor runs `bin/f1 dbt host <address>`. The learner makes a personal access token (Lesson 3). |
| Learner + tutor | `bin/f1 secret dbt_token`, as above. |
| Tutor | `bin/f1 preflight dbt`. If it lists a project already there, say its suggestion: **delete** a project that looks empty (the learner's click, in dbt) or **reuse** one in use (`--reuse-project`, Lesson 3's reuse steps). Or a new trial. Follow their choice. |
| Tutor | `bin/f1 dbt setup` (or `--reuse-project`). In Studio: puts in the two files (Lesson 3). With the up-front OK, the tutor clicks **Initialize dbt project** if Studio shows it, and **Commit and sync** (message `F1 tutorial`). Without it, the learner does, with numbered steps. If Studio protects `main` and shows **Create branch** instead, create `f1`, **Commit and sync**, then **Merge this branch to main**. Look at the screen again before every click. |
| Tutor | If they said yes to the local model: `bin/f1 ollama all`. If the Mac asks to allow or open Ollama, the learner clicks **Allow** / **Open**. |
| Tutor | Say: "That's everything I need from you. I'll build the rest now. You can watch, or come back later and say **Start the F1 tutorial**." |

## 3. Build on your own

No questions to the learner here unless something fails. Report progress in one line per stage.

1. `bin/f1 fivetran status` every minute or so until both connections show a last success.
2. `bin/f1 check 0`, `bin/f1 check 1`, `bin/f1 check 2`. Fix any red line (the lesson's "Common errors").
3. If they chose the whole season: `bin/f1 fivetran widen`, then `bin/f1 fivetran start` with the up-front OK
   (otherwise ask them to click **Sync now** on both connections when they're back).
4. `bin/f1 dbt run --wait 15`, then `bin/f1 check 3`.
5. `bin/f1 mcp add analysts` (sets up `analyst/` and `analyst-no-context/` so the learner can jump straight into
   testing the working AI analyst and the with/without-context comparison right away).
6. **Embeddings (Step 2 — optional):** Once the structured AI analyst is working (or in the background after the
   learner has seen the Lesson 4 win), offer **Lesson 5 (Embeddings)** as Step 2: if they said yes to the local
   model, run `bin/f1 embed` (~389 initial passages in under a minute; ~18,000 passages after full-season documents
   sync) and `bin/f1 check 5`.
7. Whole season: it keeps loading. Say so, and when it's done (`bin/f1 status`, or when they come back): run
   `bin/f1 dbt run --wait 15` (and `bin/f1 embed` if they opted into Step 2), then continue. While it loads, offer
   `lessons/explore.md`: a look around what was built in each account.

## 4. Explain after

Walk through the six stages in order, one lesson at a time, on the Express track. For each lesson:

1. `bin/f1 map N` and one line: what this stage does.
2. The concept card, at most three bullets, starting with the F1 team picture.
3. **The win, already built: show it, then ask about it.** Show it where it lives, in the browser panel, as the
   lesson's **Show it** line says (`AGENTS.md`, step 6), and point at the value that matters. Say what you did to
   get there in two lines. The `bin/f1` win commands (`bin/f1 fivetran raw-winner`, `bin/f1 dbt winner`,
   `bin/f1 dbt context`, `bin/f1 search ...`) tell you which value to look for.
4. The "talking to the team principal" line.
5. The first check question, about what is on screen; save the answer with `bin/f1 answer N q1 "..."`.
6. Offer the lesson's **Learn more** section, if it has one (`AGENTS.md`, step 10). Wait for "next" or
   "show me more".

Lessons 4 and 6 need the learner: in Lesson 4 they write their own question here and ask it again in the
`analyst-no-context` folder; in Lesson 6 they ask the second agent and do the teach-back. Run those steps as the
lessons say, then `bin/f1 check 4` and `bin/f1 check 6`. Finish with Lesson 6's demo script.
