# F1 analyst: learn the context layer for AI, hands-on

An interactive way to learn about the **context layer for AI**: the plain descriptions of your data (what each table
means, what one row is, how tables join) that help an AI agent answer questions correctly and cheaply (lower token and
query costs). You test that idea yourself, and see what it does and doesn't show.

To show it working, your coding agent (Try Claude) walks you through setting up a real solution with **free trial
accounts** (Fivetran, dbt and Snowflake). Fivetran loads 2025 Formula 1 data into Snowflake, dbt models it and writes
the context layer, and an AI coding agent on your laptop uses that context to answer your questions. Along the way you
compare actual answers and SQL with and without context.

The Coding Agent is your tutor and does the technical work; you learn what each piece does and why. You don't need to
code or use a command line. The whole tutorial takes anywhere from 20 minutes to a couple of hours, depending on your
choices.

> **Status: Still in development.** The tutorial has been run several times, start to finish, in real trial accounts,
> and it keeps changing as those runs show what to fix. Expect rough edges.

## The idea

This tutorial is a hands-on version of George Fraser's talk
**[The New Job of the Data Team Is Providing Context to AI](https://www.youtube.com/watch?v=jluFLznjXSo)**
(YouTube).

The idea: AI agents can write SQL, but they only give trustworthy answers when the data team gives them **context**,
meaning what each table means, what one row is, and how tables join. If that context lives in the warehouse next to
the data, any AI tool can use it, and different AI tools start from the same place. They can still read a question
differently or make mistakes, so you compare the SQL each one shows rather than trusting an answer.

It is based on Fivetran's public demo **[fivetran/f1-demo](https://github.com/fivetran/f1-demo)** (MIT licence),
which uses BigQuery and Gemini. This version uses Snowflake, and it gives the analyst to Claude Code and Codex
through MCP, an open standard that lets AI tools use outside tools.

## What you build

```mermaid
flowchart LR
    O[OpenF1 API<br/>race data] --> F[Fivetran<br/>loads the data]
    D[FIA rules, glossary,<br/>interview transcripts] --> F
    F --> S[Snowflake<br/>stores it]
    S --> M[dbt<br/>models it and writes the context]
    M --> E[Embeddings<br/>made with Ollama on your Mac,<br/>stored in Snowflake]
    M --> A[MCP server<br/>read-only analyst tools]
    E --> A
    A --> C1[Claude Code]
    A --> C2[Codex]
```

| Lesson | What you do |
|---|---|
| 0 See where we're going | Ask a live F1 data service a question and see how raw the answer is |
| 1 Snowflake | Start a free trial (or use a trial you have); set up a warehouse with a read-only user for the AI |
| 2 Fivetran | Start a free trial; load four races, then the whole season in the background (if OpenF1 is locked, from a saved four-race sample first) |
| 3 dbt | Start a free trial; turn raw data into trusted tables and the AI's context layer |
| 4 The agent | Use the analyst's tools in the chat; ask your own question; compare it with a second analyst that has the context switched off, and read the SQL each one ran |
| 5 Embeddings | Search rules and interviews by meaning, on your own Mac, and compare it with keyword search |
| 6 Prove it | Get the same question answered by a second agent (Codex, or Claude on another model); explain the whole thing back |
| Finish | A closing page: what you learned, the hypothesis and a conclusion written from your own results, ideas to explore next, and a choice to stop, continue later, or delete the tutorial and its files |

Fivetran loads the data with two small custom connectors built with the Connector SDK, one Python file each
(`connectors/openf1` and `connectors/documents`). OpenF1 is a free public API, so the source needs no login; the only
credentials in the pipeline are the keys of the Snowflake users that Fivetran, dbt and the AI sign in as.

### Build first, explore when you are ready

You can ask the tutor to **install everything and leave questions for later**. It will still explain the project
and each component during setup, then show installation readiness separately from unfinished lesson checks with
`bin/f1 status`. You can explore the context layer or ask an F1 question without completing every lesson.
For a direct, controlled comparison of the same question with and without context, say **"Compare with and without
context"**; the tutor follows [`lessons/context-experiment.md`](lessons/context-experiment.md).

Fivetran syncs on its own schedule. The tutorial's dbt job and local document embeddings do not: after a new raw
sync, the tutor can run `bin/f1 refresh` to wait for both feeds, rebuild dbt, update the document search index and
verify the result. `bin/f1 status` points out when a newer raw sync has not reached the models yet. Before using
an existing Fivetran or dbt trial, `bin/f1 preflight all` inventories those accounts without changing them.
`bin/f1 remove --all` prints an ordered cleanup preview; it only removes resources this tutorial created when
the learner later approves `--yes`. Reused resources, logins and Snowflake defaults stay in place.

## What a real run showed

In one real run (four-race sample, one question: which drivers gained the most places from qualifying to the race?):

- **With the context,** the analyst answered with one `run_sql` call, using the qualifying-to-race join the context
  describes. **Without it,** another analyst made 15 calls exploring the tables, said it was guessing the join, and
  could not tell whether the grid was penalty-adjusted.
- **Both reached the same underlying numbers.** Where answers looked different (single-race gains against season
  totals) the cause was how the question was read, and the SQL each showed made that visible. Codex, given the same
  context, matched on season totals: Albon +20, Ocon +11 and Sainz +10 over the four races.
- **Search by meaning** found a press-conference quote ("sat in the sauna") for a plain-words question that keyword
  search missed.

What this does **not** show: that context is necessary (the analyst without it also got the right numbers), that it is
cheaper (call counts are not cost), or that answers are guaranteed correct. It is one question, four races and a few
agents. Your own run is the evidence you get to judge.

## Get started

You need:
- a Mac
- the [Claude desktop app](https://claude.ai/download) with a plan that includes Claude Code
- a personal email address for three free trials (Snowflake, Fivetran and dbt). If your work email already has a
  Fivetran or dbt login, use a personal one.

Good to know before you start:
- You choose how to build it: **together**, lesson by lesson, with each step explained as it happens; or **fast**,
  where the tutor handles the setup and teaches you while it builds. Both paths begin with the project overview and
  teach what Snowflake, Fivetran, dbt and agent context contribute, using predictions, real examples and questions
  to check your understanding. You answer questions and handle sign-ins, credentials and other person-only steps as
  they come up.
- You can use new free trials or ones you already have; Claude checks existing ones first and suggests what, if
  anything, to reuse or delete.
- The Fivetran and dbt trials last 14 days, so do Lessons 2 and 3 within two weeks of each other.
- OpenF1, the free source of the race data, locks its API during live F1 sessions (race weekends). If that happens
  in Lesson 2, you're offered a **sample**: the same four 2025 races, from a saved copy that ships with the tutorial,
  so you can carry on now and load the rest of the season later, once OpenF1 is open again.
- Websites open in a browser panel next to the chat. Claude points at the buttons; you type your own details and
  passwords.
- Now and then the app or your Mac asks you to **Allow** something (a website, a small Keychain window, the
  analyst's tools). Claude tells you first which ones to expect.

Then:
1. Open the Claude desktop app, go to the **Code** tab, and start a session in a folder of your choice (your
   Documents folder is fine).
2. Choose the model before your first message: **Opus 5.5**, with effort set to **High**. The tutorial drives a
   browser, follows safety rules and builds across three services, so it needs a capable model; High gives it room
   to think on the multi-step parts without the extra time and usage of the levels above it. **Sonnet 5.5** at
   **High** also works and uses less of your plan. Avoid Haiku: it is too light for this. Use the same setting in the
   `f1-tutorial` session you open later.
3. Paste this and press Enter:

   ```
   Install and start the F1 tutorial from https://github.com/alc168/f1-demo
   ```

The prompt above authorizes a new tutorial run. The tutor first explains the aim, the Fast and Step by step paths,
what it will install and where, and how much space it needs. It then creates a folder called `f1-tutorial` inside
the folder you chose and asks which path you want before Lesson 0. If a tutorial is already installed there, the
tutor reuses its files and starts the lessons again; it keeps any account resources already created. **Start the F1
tutorial** in an existing installation resumes your current run instead.
The tutor starts the lessons in the same chat if it can access the installed folder. If a needed tool or
permission cannot be loaded there, it explains how to open the tutorial folder in a new session. To carry on another
day, open that folder and say **Start the F1 tutorial** (or **where am I?**). It remembers where you stopped.

### Using Codex or Antigravity instead

The tutorial is built and tested in the Claude app (where browser use is usually already installed). Codex and
Antigravity read the same tutor instructions (from `AGENTS.md`), and you start it the same way: open a folder, paste
the line above. You can also switch between Claude Code, Codex, and Antigravity at any time by opening the
`f1-tutorial` folder in that app and typing **Start the F1 tutorial**. Expect a few differences:
- **Codex** keeps internet access off unless a folder allows it. Approve the download when it asks; after setup, trust
  the `f1-tutorial` folder when Codex asks, so the lessons can reach your trials.
- **Antigravity** asks before running each command unless you add `bin/f1` to the allow list in its settings. Before
  starting Lesson 0, the tutor checks that Chrome browser control works (using Node.js/`npx`, the `chrome-devtools`
  MCP server in `~/.gemini/config/mcp_config.json`, and `chrome://inspect/#remote-debugging` enabled in Chrome) and
  walks you through anything missing — or you can switch to Claude Code or Codex instead.
- If your app can't drive a browser, you open the websites yourself and the tutor walks you through each step.
- `bin/f1 setup` and `bin/f1 mcp add claude` wire up the analyst's MCP tools for Claude Code, Codex, and Antigravity
  (`.agents/plugins/f1-analyst/`), so Lessons 4 to 6 work across all three.

## What it does on your Mac and in your accounts

- **On your Mac:** everything goes in the `f1-tutorial` folder, including its own copy of Python: about 300 MB. No
  admin password, no Homebrew, no developer tools. Lesson 5 asks before installing Ollama (to search documents by
  meaning on your Mac), which adds about 1 GB.
- **Secrets:** API keys go into a Mac dialog and are stored in your Keychain. They never appear in the chat.
- **In the cloud:** only in your own trial accounts: new ones, or for Snowflake a trial you already have.
  Everything it creates there is named `F1T_...`, and removal touches nothing else.
  You make every sign-up, every "start" click and every deletion yourself; Claude points at the button.
- **Cost:** the trials are free. Snowflake uses its smallest warehouse, which switches itself off after a minute.
- **Removing it:** say **remove the F1 tutorial**. Claude shows what will be deleted, asks you, and then removes the
  `F1T_` objects and the folder. The trials expire on their own.

## For the AI tutor (Claude, Codex or Antigravity): starting the tutorial

Treat **"Install and start the F1 tutorial from ..."** as authorization to install and begin a **new** learning
run. Do not ask for the same installation permission again. **"Start the F1 tutorial"** in an existing installation
resumes progress; **"start again"** begins a new run. In Codex, the download needs network access: if the sandbox
blocks it, request the required network approval for the step 3 commands.

**1. Work out where it will go.** The install folder is `f1-tutorial` inside the folder this chat was opened in
(run `pwd`). Then:
- If the chat folder is itself an installed tutorial (it has `bin/f1` and `.f1-installed`), skip to step 4.
- If `f1-tutorial` already exists there, say so, skip the download, and go to step 3 (setup only).
- If the chat folder is inside a git repository (a `.git` folder in it or in a folder above it), propose
  `~/f1-tutorial` instead: the tutorial's remove command won't delete folders inside a git repository.

**2. Explain before installing.** In a few short sentences of your own, tell the user:
- **what it is:** an interactive way to learn about the context layer for AI (the plain descriptions of data that help
  an AI agent answer questions correctly and cheaply, with fewer queries and lower token spend; an idea the tutorial
  tests, not a result it promises), inspired by George Fraser's talk linked above;
- **how it shows it:** you'll walk them through setting up a working solution with free trial accounts (Snowflake,
  Fivetran, dbt) that loads and models 2025 Formula 1 data, so an agent on their laptop can use the context layer;
  along the way they'll see real examples of the context in action (a comparison of answers and SQL);
- **the paths:** Fast means "learn while I build"; Step by step means "build it together". The learner chooses
  before Lesson 0. Do not choose a path for them or infer one from the install prompt;
- **what gets installed, and where:** a new folder, `f1-tutorial`, at the full path from step 1. It holds the
  lessons and a small helper (under 1 MB, from this repository) and a private copy of Python with the packages the
  tutorial needs (official downloads). **About 300 MB.** Nothing is installed anywhere else, and no admin password
  is needed;
- **later:** a few lessons ask before adding anything more. The largest is Lesson 5, which offers Ollama (a free app
  that runs AI models on the Mac, about 700 MB, in their Applications folder) and its search model (about 300 MB).
  If they do every lesson, **about 1.5 GB in all**;
- **removing it is easy:** at any time they can say "remove the F1 tutorial". You show exactly what will be deleted,
  ask, and then remove the folder and everything the tutorial added, on the Mac and in the trial accounts;
- **how long:** anywhere from 20 minutes to a couple of hours, depending on their choices. Don't give any other
  durations.

Check available disk space before discussing it. Say how much is available and whether it meets the approximately
2 GB needed for the full tutorial. If it does not, say so and explain that space must be freed before the optional
local model; if the check fails, say the space is unknown.

Use the current folder unless the learner specifies another location. Ask about location only if it is unclear or
the proposed location would be unsuitable. The install prompt itself is the clear yes to install.

**3. Install.** Set `DEST` to the chosen folder, then run these commands (macOS; they use only
built-in tools):

```sh
DEST="$PWD/f1-tutorial"   # or the folder the user agreed to
if [ -e "$DEST" ]; then echo "Already installed in $DEST"; else
  TMP=$(mktemp -d)
  curl -fsSL -o "$TMP/f1.zip" https://codeload.github.com/alc168/f1-demo/zip/refs/heads/main
  unzip -q "$TMP/f1.zip" -d "$TMP"
  mv "$TMP/f1-demo-main" "$DEST"
  date -u +%Y-%m-%dT%H:%M:%SZ > "$DEST/.f1-installed"   # marks a folder the installer made (used by removal)
  rm -rf "$TMP"
fi
sh "$DEST/bin/f1" setup
```

**4. Start in this chat.** Read `AGENTS.md` in the install folder and follow its tutor instructions here. If the
install prompt found an existing run, run `<install folder>/bin/f1 restart` first; this clears learning progress but
keeps installed files and account resources. Confirm the full overview and path choices were given in this chat,
presenting any missing part, then record
`<install folder>/bin/f1 introduced`. Do not use a saved `introduced` flag as proof of what the learner saw in this
chat. Wait for their path choice before running `bin/f1 mode`. Run the helper by its full path if this
chat is open elsewhere. Project settings or analyst tools may require a chat opened in the install folder; verify
access when needed. Only if a required capability cannot be made available here, explain the problem and ask the
learner to open that folder as a project or workspace, trust it if prompted, start a new chat and say **Start the
F1 tutorial**. Offer to open it for them if the app permits.

## Credits

- Race data from [OpenF1](https://openf1.org) ([github.com/br-g/openf1](https://github.com/br-g/openf1)), a free,
  unofficial, community-run API, licensed under
  [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). Thank you to the OpenF1 project. The saved
  copies in this package ([`connectors/openf1/snapshot/`](connectors/openf1/snapshot/README.md) and
  `lessons/data/british-gp-2025.json`) are OpenF1 data under that same licence.
- Documents from the [FIA](https://www.fia.com/regulations) (regulations and press-conference transcripts).
- Original demo: [fivetran/f1-demo](https://github.com/fivetran/f1-demo).
- This is an unofficial learning project. Neither it nor OpenF1 is associated with, affiliated with, endorsed or
  sponsored by Formula One World Championship Limited, Formula One Management, Formula One Licensing B.V. or the FIA.
  F1, FORMULA ONE and FORMULA 1 are trademarks of Formula One Licensing B.V.

## Licence

**This is a non-commercial software package for educational purposes only.**

- **Code:** [MIT](LICENSE); keep the copyright notice. Parts adapted from
  [fivetran/f1-demo](https://github.com/fivetran/f1-demo) keep Fivetran's MIT notice as well.
- **OpenF1 data** (the saved copies listed under [Credits](#credits)):
  [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/): credit OpenF1, no commercial use, and share
  any changed version under the same licence. See [`connectors/openf1/snapshot/LICENSE`](connectors/openf1/snapshot/LICENSE).
