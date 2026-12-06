# Lesson 6: Prove it, and present it

A second agent (Codex from OpenAI, or a fresh Claude chat on a different model) gets the same tools and must give
the same answers. Then the
learner explains the whole pipeline back, and leaves with a 5-minute demo they can run for anyone.

Support fades here: the learner drives, the tutor checks.

## Concept card

Picture: a second analyst, trained somewhere else, sits down at the same pit wall with the same briefing notes. If
both come back with the same numbers, the notes are doing their job.

- The context layer belongs to **the data team, not to one AI vendor**. Any agent that speaks MCP can use it.
- Shared tools, data and context give different agents a common starting point; they can still write different SQL
  or make mistakes, so compare their queries and results.
- If two agents disagree, the shown SQL tells you why (usually a missed join rule), and the fix goes into the
  context, once, for every agent.
- Being able to explain each stage in one sentence is the real test of understanding.

## Steps

| Who | What |
|---|---|
| Tutor | Asks: "Do you have Codex (from OpenAI) on this Mac and signed in? If not, we'll use a fresh chat in your AI app (Claude or Antigravity) on a different model as the second agent: same point, nothing to install." |
| Tutor | **With Codex:** `bin/f1 mcp add codex` (adds the analyst's tools to Codex's settings in one marked block, removed later). Say: "Quit and reopen Codex, then start a new chat." |
| Tutor | **Without Codex:** `bin/f1 mcp add analysts` (or `claude`) if the `analyst` folder isn't there yet. Say: "In Claude Code, start a new session in the Code tab and choose `<full path>/analyst` (or in Antigravity, open `<full path>/analyst` as a new workspace), and pick a **different model** from the model menu (for example a smaller, faster one)." |
| Tutor | Shows the questions from `lessons/answer-card.md` one at a time, each as one line the learner can copy — and offers a one-click option ("Say the word and I'll run these in the second agent for you" using `agy`, `claude`, or `codex` CLI in `analyst/`). |
| Learner | Asks them in the second agent (or asks the tutor to run them), allows the tools if asked, and comes back with what it said (a summary in their words is enough). |
| Tutor | Compares with the card's expected numbers, line by line. If one differs, ask the learner to ask the second agent to show its SQL, and look for the reason together. |
| Tutor | Saves the result: `bin/f1 answer 6 second "<agent>: <what matched, what didn't>"`. |
| Learner | **Teach-back:** explains the six stages in their own words, one or two sentences each, using the F1 team picture if it helps: Snowflake, Fivetran, dbt, the agent and MCP, embeddings, and why a second agent matters. Run `bin/f1 map 6` first as a prompt. The tutor points out gaps kindly, one at a time. |
| Tutor | Saves it: `bin/f1 answer 6 teachback "<their summary>"`. |
| Tutor | Once `bin/f1 check 6` is green, follows `lessons/finish.md`: says the lessons are finished, summarises what was learned, gives the hypothesis and a conclusion from the learner's own results, suggests what to explore next, and offers stop, continue later, or delete the tutorial and its files. |
| Tutor | Mentions `lessons/explore.md` as one of those next steps: "Say **explore** for a look around what was built in your Snowflake, Fivetran and dbt accounts." |
| Tutor | Does **not** push the demo script below. It is an optional extra: mention it only if the learner says they need to present this to someone, and never make the learner rehearse it. |
| Tutor | `bin/f1 check 6` |

## Predict

Before the second agent answers: "It's a different model. Will it get the same top three drivers?"

(They may agree, but that is an observation to test. Compare both queries, filters, sources and answers.)

## Win

Two agents use the same context layer; the learner compares their answers and explains any differences.

**Show it:** the two answers side by side, then the AI user's query history in the **Snowflake** tab (as in Lesson
4): both agents' SQL ran on the same tables in the same warehouse, under the same read-only user.

## Talking to the team principal

"The context is yours and can be shared across models; validate the answers each model produces."

If they ask: "So which AI should we standardise on?"
Answer: That matters less than you'd think. Put the effort into the context layer (the definitions, joins and tests
your data team already owns) and expose it through a standard like MCP; then you can use whichever model is best or
cheapest this year, while validating its answers.

## Check yourself

1. "Codex and Claude gave the same numbers. What made that happen?"
   Good answers mention: same tools, same data, same context; the numbers come from SQL, not from the model.
2. "If they had disagreed, how would you find out which one was right?"
   Good answers mention: compare the SQL each showed; check which join rule or filter differs; fix the context once.

## The 5-minute demo script (optional: only if the learner asks to present this)

1. **(30 s) The question.** "Every team wants to ask its data questions in plain English. The hard part isn't the
   AI, it's the context." Show one raw table (Lesson 2's raw winner: a car number, not a driver or a team).
2. **(1 min) The pipeline.** Fivetran loads it into Snowflake, untouched and fresh. dbt makes it trustworthy and writes
   the context. Show `bin/f1 dbt context`: one join rule in plain words.
3. **(1.5 min) The agent.** In a chat opened in the `f1-tutorial` folder, ask the gainers question. Point at the SQL it shows and the
   numbers.
4. **(1 min) The proof.** Show the recorded comparison and discuss the actual calls and answers; do not infer cost from tool calls.
5. **(30 s) Documents.** Ask one question that needs a rule or a quote; point at the citation.
6. **(30 s) Any model.** "Different agents can use the same context. Compare their SQL and results."

## Expected output

`bin/f1 mcp add codex` prints `Codex: added f1t-analyst to ~/.codex/config.toml`.

`bin/f1 check 6` shows the second agent's tools (Codex or a new Claude chat), the comparison and the teach-back,
then "Lesson 6 is complete."

## Common errors

- **Codex doesn't list the tools**. It wasn't restarted, or it reads settings from a different place. Restart it; if
  still missing, skip Codex rather than editing its settings by hand.
- **The second agent's numbers differ**. Ask it to show the SQL. Most often it skipped `get_context`; ask it to call
  `get_context` first, then ask again.
- **"already has an mcp_servers.f1t-analyst entry"**. Something else added that name; the tutorial leaves it alone.

## Tell me more (Deep track)

- Codex starts the same `bin/f1-mcp` program as Claude Code. Both talk MCP over a local pipe (stdio): nothing is
  exposed to the internet.
- The same server could sit behind a web address for agents in the cloud (ChatGPT, Gemini, a company assistant). That
  is an outward-facing step with its own security choices, so it is not part of this tutorial.
- Removing the tutorial takes the Codex block out again and leaves the rest of Codex's settings untouched.


## Guided product tour

Use `lessons/ui-learning.md` for this stage: show the learner an observed example in the product UI, offer
concept choices or **next**, and recap what was learned, built and verified before continuing.
