# F1 analyst: learn the context layer for AI, hands-on

An interactive way to learn about the **context layer for AI**: the plain descriptions of your data (what each table
means, what one row is, how tables join) that let an AI agent answer questions correctly, and cheaply.

To show it working, Claude walks you through setting up a real solution with **free trial accounts**. Fivetran loads
2025 Formula 1 data into Snowflake, dbt models it and writes the context layer, and an AI agent on your laptop uses
that context to answer your questions. Along the way you see real examples of what the context saves: the same
answer with far fewer queries.

Claude is your tutor and does the technical work; you learn what each piece does and why. You don't need to code or
use a command line. The whole tutorial takes anywhere from 20 minutes to a couple of hours, depending on your
choices.

> **Status: early.** Every lesson is written. One full run in the Claude app, in "build it for me" mode, has gone
> from install to removal; the lesson-by-lesson mode hasn't had a full run yet. Codex and Antigravity are untested
> (see [Using Codex or Antigravity instead](#using-codex-or-antigravity-instead)).

## The idea

This tutorial is a hands-on version of George Fraser's talk
**[The New Job of the Data Team Is Providing Context to AI](https://www.youtube.com/watch?v=jluFLznjXSo)**
(YouTube).

The idea: AI agents can write SQL, but they only give trustworthy answers when the data team gives them **context**,
meaning what each table means, what one row is, and how tables join. If that context lives in the warehouse next to
the data, any AI tool can use it, and different AI tools give the same answers.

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
    M --> E[Embeddings<br/>search documents by meaning]
    M --> A[MCP server<br/>read-only analyst tools]
    E --> A
    A --> C1[Claude Code]
    A --> C2[Codex]
```

| Lesson | What you do |
|---|---|
| 0 See where we're going | Ask a live F1 data service a question and see how raw the answer is |
| 1 Snowflake | Start a free trial (or use a trial you have); set up a warehouse with a read-only user for the AI |
| 2 Fivetran | Start a free trial; load four races, then the whole season in the background |
| 3 dbt | Start a free trial; turn raw data into trusted tables and the AI's context layer |
| 4 The agent | Connect Claude Code; ask your own questions; compare answers with and without the context |
| 5 Embeddings | Search rules and interviews by meaning, on your own Mac |
| 6 Prove it | Get the same answers from Codex; explain the whole thing back |

## Get started

You need:
- a Mac
- the [Claude desktop app](https://claude.ai/download) with a plan that includes Claude Code
- a personal email address for three free trials (Snowflake, Fivetran and dbt). If your work email already has a
  Fivetran or dbt login, use a personal one.

Good to know before you start:
- You choose how to build it: **together**, lesson by lesson, with each step explained as it happens; or **for
  you**, where you answer a few questions and do the few person-only steps (sign-ups, two keys, one click in
  Snowflake) in one sitting, Claude builds the rest, then explains what it built.
- You can use new free trials or ones you already have; Claude checks existing ones first and suggests what, if
  anything, to reuse or delete.
- The Fivetran and dbt trials last 14 days, so do Lessons 2 and 3 within two weeks of each other.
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

Before downloading anything, Claude explains what the tutorial is, what it will install and where, and how much
space it needs, then asks you. If you say yes, it creates a folder called `f1-tutorial` inside the folder you chose.
Then it asks you to open a new session in that `f1-tutorial` folder and say **Start the F1 tutorial**: the lessons
run there. To carry on another day, open that folder in the Code tab again and say **Start the F1 tutorial** (or
**where am I?**). It remembers where you stopped.

### Using Codex or Antigravity instead

The tutorial is built and tested in the Claude app. Codex and Antigravity read the same tutor instructions (from
`AGENTS.md`), and you start it the same way: open a folder, paste the line above. Expect a few differences:
- **Codex** keeps internet access off unless a folder allows it. Approve the download when it asks; after setup, trust
  the `f1-tutorial` folder when Codex asks, so the lessons can reach your trials.
- **Antigravity** asks before running each command unless you add it to the allow list in its settings.
- If your app can't drive a browser, you open the websites yourself and the tutor walks you through each step.
- Lessons 4 to 6 need the Claude app or Codex for now: Lesson 4 compares answers in a Claude Code session, and
  Antigravity doesn't get the analyst's tools yet.
- Neither app has had a full run yet. In "build it for me" mode, expect the build to pause for approvals (the
  Keychain window, the private keys, Ollama), so stay nearby.

## What it does on your Mac and in your accounts

- **On your Mac:** almost everything goes in the `f1-tutorial` folder, including its own copy of Python: about 300 MB.
  No admin password, no Homebrew, no developer tools. A few things go elsewhere, and removal takes them too:
  - the private keys for the tutorial's two Snowflake users, in a hidden `~/.f1-tutorial` folder only you can read;
  - your API keys, in your Mac's Keychain;
  - Ollama (to search documents by meaning on your Mac), in your own Applications folder, about 1 GB. Lesson 5 asks
    first;
  - if you use Codex as the second agent in Lesson 6, one marked entry in Codex's settings.
- **Secrets:** API keys go into a Mac dialog and are stored in your Keychain. They never appear in the chat.
- **In the cloud:** only in your own trial accounts: new ones, or for Snowflake a trial you already have.
  Everything it creates there is named `F1T_...`, and removal touches nothing else.
  You make every sign-up, every "start" click and every deletion yourself; Claude points at the button. That
  includes Snowflake's setup and teardown scripts: Claude puts each one in a worksheet, and you click **Run All**.
- **Cost:** the trials are free. Snowflake uses its smallest warehouse, which switches itself off after a minute.
- **Removing it:** say **remove the F1 tutorial**. Claude shows what will be deleted and asks you. You delete the
  Snowflake objects with one **Run All** on a teardown script. Once you've confirmed each deletion, Claude removes
  the rest, in Fivetran, dbt and on your Mac, including the folder. The trials expire on their own.

## For the AI tutor (Claude, Codex or Antigravity): starting the tutorial

When the user asks you to install or start the F1 tutorial from this repository, **download nothing until they
agree.** In Codex, the download needs network access: if the sandbox blocks it, ask the user to approve running
the step 3 commands with network access.

**1. Work out where it will go.** The install folder is `f1-tutorial` inside the folder this chat was opened in
(run `pwd`). Then:
- If the chat folder is itself an installed tutorial (it has `bin/f1` and `.f1-installed`), skip to step 4.
- If `f1-tutorial` already exists there, say so, skip the download, and go to step 3 (setup only).
- If the chat folder is inside a git repository (a `.git` folder in it or in a folder above it), propose
  `~/f1-tutorial` instead: the tutorial's remove command won't delete folders inside a git repository.

**2. Explain, then ask.** In a few short sentences of your own, tell the user:
- **what it is:** an interactive way to learn about the context layer for AI (the plain descriptions of data that let
  an AI agent answer questions correctly and cheaply), inspired by George Fraser's talk linked above;
- **how it shows it:** you'll walk them through setting up a working solution with free trial accounts (Snowflake,
  Fivetran, dbt) that loads and models 2025 Formula 1 data, so an agent on their laptop can use the context layer;
  along the way they'll see real examples of the context in action, including the cost saving (the same answer
  with far fewer queries);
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

Then ask one question, for example: "Shall I install it in `<full path>`?" **Wait for a clear yes.** If they'd
rather use another folder, use that one. If they say no, stop there, and tell them they can ask again any time.

**3. Install** (only after the yes). Set `DEST` to the agreed folder, then run these commands (macOS; they use only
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

**4. Hand over to the tutorial folder.** Run `<install folder>/bin/f1 introduced` (you have already given the
introduction). Then, unless this chat is already open in the install folder, ask the learner to continue there,
because lessons run without a permission prompt for each step only in that folder. Say exactly, for your app:
- **Claude app:** "In the Claude app, start a new session in the Code tab and choose the folder `<full path of the
  install folder>`. Choose **Opus 5.5** with effort **High** (or Sonnet 5.5 at High to use less of your plan). Then
  type: **Start the F1 tutorial**."
- **Codex or Antigravity:** "Open the folder `<full path of the install folder>` as a new project (in Antigravity, a
  new workspace), and trust it if the app asks. Start a new chat there and type: **Start the F1 tutorial**."

If you can start a session in that folder for them, offer to, and in the Claude app start it on that model and
effort where the app lets you. If they'd rather stay here, read `AGENTS.md` in the install folder and act as the
tutor it describes, running the helper by its full path.

## Working on the tutorial

- `AGENTS.md` is the tutor's instructions, shared by Claude, Codex and Antigravity; `CLAUDE.md` only imports it.
  Each lesson is a file in `lessons/`, and `lessons/autonomous.md` is the "build it for me" plan.
- `bin/f1` is the helper the tutor runs (Python in `f1/`). It records everything it creates, so `bin/f1 remove`
  can undo exactly that.
- Tests: `pip install -r requirements.txt -r requirements-dev.txt`, then `pytest`. They don't touch any cloud
  account.

## Credits

- Race data from [OpenF1](https://openf1.org), a free, unofficial API. Documents from the
  [FIA](https://www.fia.com/regulations) (regulations and press-conference transcripts).
- Original demo: [fivetran/f1-demo](https://github.com/fivetran/f1-demo).
- This is an unofficial learning project. It is not associated with Formula 1 or the FIA.

## Licence

[MIT](LICENSE): free to use, change and share, including commercially; keep the copyright notice. Parts adapted from
[fivetran/f1-demo](https://github.com/fivetran/f1-demo) keep Fivetran's MIT notice as well.
