# Lesson 0: See where we're going

No accounts needed. The learner only answers questions.

## Concept card

Picture: today we look at the timing feed as it leaves the track (raw data). Over the next lessons we build the team
around it: the data link, mission control, the race engineers and an analyst on the pit wall.

- Data about almost anything is already out there, behind an API (a web address that answers with data).
- Raw API data is exact but not ready: it says "car 4", not a driver and a team, and 155 weather readings, not
  "it rained".
- To answer questions reliably, you **load** the data, **store** it in one place, **model** it so its meaning is
  written down, and give an AI **read-only access plus that meaning** (the *context*).
- Over six lessons the learner builds each stage with their own trial accounts, using public F1 data.
- Different agents can read the shared context from the warehouse; compare their answers and SQL to see whether
  they agree.

## Steps

| Who | What |
|---|---|
| Tutor | `bin/f1 doctor`: checks the Mac is ready. Always report free disk space and the 2 GB requirement, including whether there is enough; explain any failed check. |
| Tutor | `bin/f1 setup` if `bin/f1 status` said "not set up yet". Say: "I'm installing Python into this folder only; no admin rights needed." |
| Tutor | `bin/f1 preflight openf1` and `bin/f1 preflight chat --dir <the folder this chat was opened in>`: is OpenF1's free API open (it locks during live F1 sessions), and was this chat opened in the tutorial folder (Lesson 4's analyst tools load only there)? Say what each prints. If OpenF1 is locked, tell them Lesson 2 will offer four sample races from a saved copy. If the chat is elsewhere, offer to open the tutorial folder in a new chat now (**Start the F1 tutorial** resumes). |
| Learner | Answers the predict question. |
| Tutor | `bin/f1 peek`: asks the public OpenF1 API who won the 2025 British Grand Prix and what the weather was. Show the raw result row first, then the plain-words line. |
| Tutor | Points out `"driver_number": 4`: the API knows who won, but only as a number. Then runs `bin/f1 map 0` to show the six stages, and the finished answer (below). |
| Tutor | `bin/f1 check 0` |

## Predict

Before `bin/f1 peek`: "We'll ask a public F1 data service who won the 2025 British Grand Prix. Do you think its
answer will include the winner's name?"

(It won't: the result row says `driver_number: 4`. A second call turns 4 into Lando Norris for that race. Car numbers
can belong to different drivers in different years, which is a problem we solve properly in Lesson 3.)

## Win

A real answer about a real race, straight away: Lando Norris (McLaren) won at Silverstone on 6 July 2025,
in a race with some rain (28 of 155 weather readings). And the learner has seen how raw the data really is.

**Show it:** open `https://api.openf1.org/v1/session_result?session_key=9947&position=1` in a new browser tab. It
is the raw answer, as the API sends it: point at `"driver_number":4`, with no name anywhere. If OpenF1 is locked
(HTTP 401), say why and show the raw row from `bin/f1 peek` instead.

## The six stages

`bin/f1 map 0` shows them in the order the data flows, each with its part of the F1 team: source, load (Fivetran),
store (Snowflake), model (dbt), search (embeddings), answer (the agent). The same map opens every lesson with
"you are here".

The lessons don't run in stage order. Snowflake (Lesson 1) comes before Fivetran because Fivetran needs somewhere to
put the data. The agent (Lesson 4) comes before search (Lesson 5) because numbers are the quicker win.

## Where we're going (show this finished answer)

Question: "Which drivers gained the most places from qualifying to the race in 2025?"

In one earlier full-season run, the agent returned **Hulkenberg +75, Bearman +73, Albon +66**. This is an example,
not a result verified in the learner's account. Later, run the question against their data and inspect the SQL.

Context can help an agent find the right tables and joins. In Lesson 4, compare the same question with and without
context and inspect what actually happened. Results vary, and tool-call counts alone do not establish cost or total
warehouse queries.

Say: "Today the API told us car 4 won. By Lesson 4 you'll ask questions like this one in plain English and get
answers you can check."

## Talking to the team principal

"The data is already out there; the hard part is making it reliable and understandable to AI."

If they ask: "Can't the AI just call the APIs directly?"
Answer: For one question, maybe. But APIs return raw codes, limit how fast you can ask (OpenF1 allows one call every
2 seconds and refuses during live races), and keep no history the way a warehouse does. Every question repeats the
work. A pipeline plus context makes answers consistent, fast and governed.

## Check yourself

1. "The team principal says the AI could just read the OpenF1 API directly. What did you see today that makes
   that harder than it sounds?"
   Good answers mention: raw codes (car 4, not a name), lots of rows to make sense of, rate limits or refusals,
   several calls for one answer.
2. "Name the stages of the pipeline in order, one word each."
   Expected: source, load, store, model, search, answer (any clear wording is fine).

## Expected output

`bin/f1 peek` ends with:

    In plain words (live): Lando Norris (McLaren, car 4) won the British Grand Prix 2025 at Silverstone on
    2025-07-06. Air 16.0-19.6 °C, track 20.0-29.6 °C; rain in 28 of 155 weather readings.

`bin/f1 check 0` shows five green lines and "Lesson 0 is complete."

## Common errors

- **"OpenF1 is refusing requests: a live F1 session is on (HTTP 401)".** OpenF1 locks its free API while a race
  weekend session is running. `bin/f1 peek` then uses a saved copy and says so; the lesson still counts. Explain
  that this is a real-world limit, and the reason Lesson 2 loads data on a schedule instead of on demand.
- **"f1: not set up yet".** Run `bin/f1 setup`.
- **Setup download fails.** Usually the network or a VPN. Run `bin/f1 setup` again; it continues where it stopped.
- **A window asks to install "command line developer tools".** Something called the Mac's built-in `python3` or
  `git`. Ask the learner to click **Not Now**; the tutorial doesn't need them.

## Explore the API (optional, all tracks)

After Lesson 0 passes its checks, offer a choice: **what is an API?**, **explore this API** to see how the result
becomes a name, or **next** to continue to Snowflake. Explain an API in plain language as a way for programs to
request information or actions from another service, and use this race result as the concrete example. If the
learner chooses to explore the API, show one example at a time in the browser:

1. Return to the race result at `https://api.openf1.org/v1/session_result?session_key=9947&position=1` and point
   out `driver_number` and `session_key`. The address asks for first place in one session.
2. Open `https://api.openf1.org/v1/drivers?session_key=9947&driver_number=4` and show how the same session and
   car number return a driver's name and team. Explain that the parameters after `?` narrow the request.
3. Ask whether they want another API example, an explanation of the addresses, or **next**. Use live results or
   clearly label the saved fallback if the API is unavailable; do not promise an exhaustive result from one call.

## Tell me more (Deep track)

- An API answers one question at a time. A warehouse holds the whole history, so you can ask questions nobody
  planned for.
- *(Deep)* `bin/f1 peek` made five calls, 2.1 seconds apart, to answer one question. Lesson 2 loads every race once.
- The "context" in Lesson 3 is just tables: what each table means, its grain (what one row is) and how tables join.
  The agent reads them before writing SQL.


## Guided product tour

Use `lessons/ui-learning.md` for this stage: show the learner an observed example in the product UI, offer
concept choices or **next**, and recap what was learned, built and verified before continuing.
