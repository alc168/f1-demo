# F1 analyst: build an AI data analyst, guided by Claude

A hands-on tutorial. You end up with an AI analyst that answers questions about the 2025 Formula 1 season with
numbers you can check. Claude is your tutor and does the technical work; you learn what each piece does and why.

Everything runs on **free trial accounts** and **public F1 data**. You don't need to code or use a command line.

> **Status: work in progress.** Lesson 0 is ready. Lessons 1 to 6 are being built and tested.

## The idea

This tutorial is a hands-on version of George Fraser's talk
**[The New Job of the Data Team Is Providing Context to AI](https://www.youtube.com/watch?v=jluFLznjXSo)**
(YouTube, 27 minutes).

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

| Lesson | What you do | Time |
|---|---|---|
| 0 See where we're going | Ask a live F1 data service a question and see how raw the answer is | 10 min |
| 1 Snowflake | Start a free trial; set up a warehouse with a read-only user for the AI | 20 min |
| 2 Fivetran | Start a free trial; load four races, then the whole season in the background | 25 min |
| 3 dbt | Start a free trial; turn raw data into trusted tables and the AI's context | 30 min |
| 4 The agent | Connect Claude Code; ask your own questions; see what context changes | 20 min |
| 5 Embeddings | Search rules and interviews by meaning, on your own Mac | 25 min |
| 6 Prove it | Get the same answers from Codex; explain the whole thing back | 25 min |

About 3 hours in total, in one or two sittings.

## Get started

You need:
- a Mac
- the [Claude desktop app](https://claude.ai/download) with a plan that includes Claude Code
- an email address for the free trials (Snowflake, Fivetran and dbt), and about 3 hours

Then:
1. Open the Claude desktop app, go to the **Code** tab, and start a session in any folder.
2. Paste this and press Enter:

   ```
   Install and start the F1 tutorial from https://github.com/alc168/f1-demo
   ```

Claude installs the tutorial into a folder called `f1-tutorial` in your home folder, then starts Lesson 0. To carry on
another day, open that folder in the Code tab and say **Start the F1 tutorial**. It remembers where you stopped.

## What it does on your Mac and in your accounts

- **On your Mac:** everything goes in `~/f1-tutorial`, including its own copy of Python. No admin password,
  no Homebrew, no developer tools. Lesson 5 asks before installing Ollama (to make embeddings locally).
- **Secrets:** API keys go into a Mac dialog and are stored in your Keychain. They never appear in the chat.
- **In the cloud:** only in the new trial accounts you create. Everything it creates there is named `F1T_...`.
  You make every sign-up, every "start" click and every deletion yourself; Claude points at the button.
- **Cost:** the trials are free. Snowflake uses its smallest warehouse, which switches itself off after a minute.
- **Removing it:** say **remove the F1 tutorial**. Claude shows what will be deleted, asks you, and then removes the
  `F1T_` objects and the folder. The trials expire on their own.

## For Claude: installing the tutorial

When the user asks you to install or start the F1 tutorial from this repository, run these commands (macOS; they use
only built-in tools):

```sh
DEST="$HOME/f1-tutorial"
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

Then read `~/f1-tutorial/CLAUDE.md` and act as the tutor it describes, starting with `~/f1-tutorial/bin/f1 status`.

## Credits

- Race data from [OpenF1](https://openf1.org), a free, unofficial API. Documents from the
  [FIA](https://www.fia.com/regulations) (regulations and press-conference transcripts).
- Original demo: [fivetran/f1-demo](https://github.com/fivetran/f1-demo).
- This is an unofficial learning project. It is not associated with Formula 1 or the FIA.

## Licence

[MIT](LICENSE): free to use, change and share, including commercially; keep the copyright notice. Parts adapted from
[fivetran/f1-demo](https://github.com/fivetran/f1-demo) keep Fivetran's MIT notice as well.
