# Lesson 1: Snowflake, your warehouse

The learner chooses a Snowflake trial (a new one, or one of their own they already have) and runs one setup script.
The tutor makes the keys, writes the script, puts it in a worksheet and tests the logins.

## Concept card

Picture: Snowflake is mission control at the factory. We build it with locked doors and three kinds of pass: one for
the data link (Fivetran), one for the race engineers (dbt), and a read-only pass for the AI analyst.

- **Snowflake** is a cloud data warehouse: one place where all the data lives, so everyone (and every AI tool) asks
  the same copy.
- A **warehouse** in Snowflake is the compute that runs queries; the **database** is where the data is stored. They
  are separate, so compute only costs money while it runs. Ours is the smallest size and switches itself off after
  60 seconds.
- **Roles** hold permissions and users get roles. Each job gets only what it needs (*least privilege*): a **loader**
  role for Fivetran, a **transformer** role for dbt, and a read-only **analyst** role for the AI agent.
- Programs sign in with a **key pair**, not a password: the private half stays on this Mac, and only the public half
  goes to Snowflake.
- The agent's read-only access is enforced **by the database**, not by asking the AI nicely.

## Steps

First ask: "Would you like to start a **new Snowflake trial**, or use a **trial you already have**? A new trial
keeps everything separate. An existing trial works too: the tutorial only adds its own objects, all named
`F1T_...`, and removes only those."

Use an existing account only if it's a **trial the learner signed up for themselves**. Not an employer's, a
customer's or a shared team account: if in doubt, start a new trial. A trial shows its days and credits left in
Snowsight.

**New trial**

| Who | What |
|---|---|
| Tutor | Opens https://signup.snowflake.com in the built-in browser. |
| Learner | Fills in the form and starts the trial: any edition (the default is fine), **AWS**, the region nearest to them. Then confirms the email and chooses a username and password. The tutor points at each button and never types personal details or passwords. |
| Learner | Signs in to Snowflake in the built-in browser (Snowsight is Snowflake's web app). |

**Existing trial**

| Who | What |
|---|---|
| Tutor | Opens https://app.snowflake.com in the built-in browser. |
| Learner | Signs in to their trial. The tutor checks the page shows a trial (days or credits left) and that the learner can use the ACCOUNTADMIN role. |
| Tutor | Looks at the database list in Snowsight (Data, or Catalog → Database Explorer) for `F1T_DEMO`. If it's there from an earlier run, ask: **continue with it** (the setup script is safe to run again) or **set up a second, separate copy** next to it with `bin/f1 prefix F1T2` (any unused name of 2 to 10 capital letters and digits). Then use that name instead of `F1T` everywhere below. |

**Then, either way**

| Who | What |
|---|---|
| Tutor | `bin/f1 keys`: makes two key pairs, one for the service user (Fivetran and dbt) and one for the agent. Say: "Local copies of both private keys stay in a folder only you can read; Snowflake receives the public halves. The separate service private key must also be sent to Fivetran and dbt to connect them; I will ask before sending it to each. The analyst private key stays local." |
| Tutor | `bin/f1 snowflake setup-sql --copy`: writes the setup script and copies it to the clipboard. |
| Tutor | In Snowsight, opens a new SQL file (**Create → SQL file** in the left menu; older Snowsight: **+ Create → SQL Worksheet**), clicks into the editor and pastes with Cmd+V. If pasting doesn't work, ask the learner to click in the editor and press Cmd+V. *(Deep)* Walk through the five numbered sections in one line each. |
| Learner | Runs the whole script. Say: "Top right of the editor, click the small **▾** arrow next to the blue **Run** button, then click **Run All**." Point at the arrow. (Cmd+Shift+Return does the same. The blue button on its own runs only one line.) Wait for "done": the results area shows a table with `ACCOUNT_IDENTIFIER` and `setup done`. |
| Tutor | Reads `ACCOUNT_IDENTIFIER` from the result and runs `bin/f1 snowflake account <identifier>` (it isn't secret). |
| Learner | Answers the predict question. |
| Tutor | `bin/f1 snowflake try-write`: the agent's user reads, then tries to create a table. Show the refusal line. |
| Tutor | `bin/f1 check 1` |

## Predict

Before `bin/f1 snowflake try-write`: "The AI agent will sign in with its own user. If it tries to create a table in
your database, what do you think happens?"

(Snowflake refuses: the analyst role can read but has no right to create anything. No prompt can change that.)

Alternatively, use a concrete security example: "Imagine someone puts a message in data the AI reads, telling it
to run code that changes the F1 tables. If the AI tries, what do you think Snowflake will do?" After the learner
answers, show the actual `try-write` refusal and explain that Snowflake checks the analyst user's permissions. The
test demonstrates a denied table creation; it does not prove every possible prompt-injection or security risk is
prevented.

## Win

Snowflake itself refused the agent's write: *Insufficient privileges*. That's governance you can see. And the
learner now has their own warehouse, ready for data.

**Show it:** in the **Snowflake** tab, a new SQL file (see `AGENTS.md`, "Showing something in Snowflake"):

    show grants to role F1T_ANALYST;

Point at the `privilege` column: only `USAGE` (and, from Lesson 3, `SELECT`). No `CREATE`, `INSERT` or `DELETE`
anywhere: that list is the AI's read-only pass, kept by the database.

## Talking to the team principal

"The AI only ever gets read-only access, and the database enforces it, not a prompt."

If they ask: "What if someone tricks the AI into deleting our data?"
Answer: It can't. The AI signs in as a user whose role can only read. Even if it were talked into writing a
`DROP TABLE`, the database refuses it, as you saw. A prompt can be argued with; a permission can't.

## Check yourself

1. "The team principal asks whether a clever prompt could make the AI change or delete the team's data. What would you
   tell them, and what did you see today?"
   Good answers mention: the permission lives in the database, the agent's role is read-only, its create table was
   refused.
2. "Why does the tutorial use three roles instead of one admin login for everything?"
   Good answers mention: each tool gets only what it needs, less damage if something goes wrong, easy to see and
   remove access.

## Expected output

`bin/f1 snowflake try-write` ends with:

    ✔ write: create table F1T_DEMO.PUBLIC.F1_TUTORIAL_WRITE_TEST  →  refused by Snowflake:
      "... Insufficient privileges to operate on schema 'PUBLIC'"

`bin/f1 check 1` shows seven green lines (keys, account, three logins, the X-Small warehouse, the refusal) and
"Lesson 1 is complete."

## Common errors

- **"Snowflake didn't accept the key for F1T_SVC".** The setup script hasn't run completely: usually **Run** was
  clicked instead of **Run All**. Click Run All; it's safe to run again.
- **The script stops at `use role accountadmin`.** The worksheet's user isn't the account's admin. On a trial the
  person who signed up is; make sure they're signed in to their own trial, not another account.
- **"the tutorial has already created F1T_ objects" from `bin/f1 prefix`.** The prefix can only change before the
  setup script is written. Remove what was made first (`bin/f1 remove --cloud`), or keep the current name.
- **"Snowflake couldn't find that account".** The identifier was read wrongly. Run the last statement again and save
  the identifier it shows.
- **The key folder `~/.f1-tutorial` disappears later** (`bin/f1 status` shows a red line; Lesson 1's check says the keys are
  missing). The private keys can't be recovered. Run `bin/f1 snowflake rotate-keys`, have the learner run the new setup
  SQL (Run All), then ask permission to send the new service key on and run `bin/f1 snowflake push-keys
  --share-service-key`. Don't run `bin/f1 keys` alone: it would leave Snowflake with the old public keys.
- **Pasting into the worksheet does nothing.** Click inside the editor first. If it still doesn't work, the learner
  presses Cmd+V there.
- **The sign-up page asks to verify the email, or shows a CAPTCHA.** That's the learner's step; wait for "done".

## Tell me more (Deep track)

- A credit is Snowflake's unit of compute. An X-Small warehouse uses 1 credit an hour, billed by the second while it
  runs (at least 60 seconds each time it starts). The trial comes with free credits.
- `type = service` users can't sign in with a password at all, only with their key. That's how Snowflake wants
  programs to sign in.
- The same private key is saved twice: PKCS8 for Fivetran and Python, PKCS1 for dbt. Same key, two file formats.
- "Future grants" give the transformer role read access to tables Fivetran hasn't created yet.
- On an existing trial, the prefix keeps the tutorial's objects apart from everything else, and lets two copies
  sit side by side (`F1T_DEMO` and `F1T2_DEMO`). Removal only ever drops names with this copy's prefix.
- The setup script also shows the account identifier (organisation-account). Fivetran and dbt use it in Lessons 2
  and 3 to find this account.


## Guided product tour

Use `lessons/ui-learning.md` for this stage: show the learner an observed example in the product UI, offer
concept choices or **next**, and recap what was learned, built and verified before continuing.
