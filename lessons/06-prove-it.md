# Lesson 6: Prove it, and present it

A second agent from another company (Codex, from OpenAI) gets the same tools and must give the same answers. Then the
learner explains the whole pipeline back, and leaves with a 5-minute demo they can run for anyone.

Support fades here: the learner drives, Claude checks.

## Concept card

- The context layer belongs to **the data team, not to one AI vendor**. Any agent that speaks MCP can use it.
- Same tools + same context = **the same numbers**, whichever model asks. That is what makes answers trustworthy
  enough to repeat in a meeting.
- If two agents disagree, the shown SQL tells you why (usually a missed join rule), and the fix goes into the
  context, once, for every agent.
- Being able to explain each stage in one sentence is the real test of understanding.

## Steps

| Who | What |
|---|---|
| Claude | Asks whether the learner has Codex (the Codex app, or Codex in ChatGPT's desktop app) signed in. If not, skip to the teach-back: run `bin/f1 answer 6 codex "skipped: no Codex"` and say the point in one line instead. |
| Claude | `bin/f1 mcp add codex`: adds the analyst's tools to Codex's settings file (one marked block, removed later). |
| Learner | Restarts Codex, opens a new chat, and pastes the questions from `lessons/answer-card.md` (Claude shows them, or copies them with the clipboard helper if pasting is easier). |
| Learner | Reads Codex's answers against the card's expected numbers, aloud or in the chat. Claude helps compare. If a number differs, look at the SQL Codex showed for the reason. |
| Claude | Saves the result: `bin/f1 answer 6 codex "<what matched, what didn't>"`. |
| Learner | **Teach-back:** explains the six stages in their own words, one or two sentences each: Snowflake, Fivetran, dbt, the agent and MCP, embeddings, and why a second agent matters. Claude points out gaps kindly, one at a time. |
| Claude | Saves it: `bin/f1 answer 6 teachback "<their summary>"`. |
| Claude | Shows the demo script below and offers to rehearse it once with the learner. |
| Claude | `bin/f1 check 6` |

## Predict

Before Codex answers: "Codex is a different model from a different company. Will it get the same top three
drivers?"

(Yes, when it uses the tools and the context: the numbers come from the same SQL over the same data. Wording and
format differ; the numbers shouldn't.)

## Win

Two vendors' agents, one context layer, the same numbers. And the learner can explain how.

## Talking to a business leader

"Swap the AI model any time: the context is yours, so the answers stay consistent."

If they ask: "So which AI should we standardise on?"
Answer: That matters less than you'd think. Put the effort into the context layer (the definitions, joins and tests
your data team already owns) and expose it through a standard like MCP; then you can use whichever model is best or
cheapest this year without changing your answers.

## Check yourself

1. "Codex and Claude gave the same numbers. What made that happen?"
   Good answers mention: same tools, same data, same context; the numbers come from SQL, not from the model.
2. "If they had disagreed, how would you find out which one was right?"
   Good answers mention: compare the SQL each showed; check which join rule or filter differs; fix the context once.

## The 5-minute demo script

1. **(30 s) The question.** "Every business wants to ask its data questions in plain English. The hard part isn't the
   AI, it's the context." Show one raw table (Lesson 2's raw winner: a car number, not a name).
2. **(1 min) The pipeline.** Fivetran loads it into Snowflake, untouched and fresh. dbt makes it trustworthy and writes
   the context. Show `bin/f1 dbt context`: one join rule in plain words.
3. **(1.5 min) The agent.** In the `analyst` session, ask the gainers question. Point at the SQL it shows and the
   numbers.
4. **(1 min) The proof.** Show `bin/f1 experiment`: the same question without context took several times the queries.
5. **(30 s) Documents.** Ask one question that needs a rule or a quote; point at the citation.
6. **(30 s) Any model.** "Codex gets the same numbers from the same context. The context is yours."

## Expected output

`bin/f1 mcp add codex` prints `Codex: added f1t-analyst to ~/.codex/config.toml`.

`bin/f1 check 6` shows Codex's tools (or skipped), the comparison and the teach-back, then "Lesson 6 is complete."

## Common errors

- **Codex doesn't list the tools**. It wasn't restarted, or it reads settings from a different place. Restart it; if
  still missing, skip Codex rather than editing its settings by hand.
- **Codex's numbers differ**. Ask it to show the SQL. Most often it skipped `get_context`; ask it to call
  `get_context` first, then ask again.
- **"already has an mcp_servers.f1t-analyst entry"**. Something else added that name; the tutorial leaves it alone.

## Tell me more (Deep track)

- Codex starts the same `bin/f1-mcp` program as Claude Code. Both talk MCP over a local pipe (stdio): nothing is
  exposed to the internet.
- The same server could sit behind a web address for agents in the cloud (ChatGPT, Gemini, a company assistant). That
  is an outward-facing step with its own security choices, so it is not part of this tutorial.
- Removing the tutorial takes the Codex block out again and leaves the rest of Codex's settings untouched.
