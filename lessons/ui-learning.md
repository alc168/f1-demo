# Product tour: show the data as it is built

Use this with every lesson, on both paths. Start teaching immediately, then return to the live result when its
prerequisite finishes. Open the learner's own signed-in product tab where available, orient them to the page, point at
one observed value, explain what it means, and ask one prediction or interpretation question. Offer **explore**
(with examples of relevant concepts) or **next**. Let the learner choose to click or watch. At lesson end recap what
was learned and what was actually built or verified, and connect it to the aim: why context matters for AI agents.
Keep teaching while background work runs; distinguish last successful work from current syncs and failures.

| Stage | Where to show it | Real example and question |
| --- | --- | --- |
| OpenF1 | Open the live result endpoint linked in Lesson 0. | Point to `driver_number` and `position` in a returned row. “What else would we need to name this driver?” Explain API as one program requesting data from another; show session and driver endpoints when asked. |
| Snowflake | In Snowsight, open a new worksheet using the tutorial warehouse; run the read-only identity/privilege examples from Lesson 1. | Point to the actual user and role and, if available, the raw result row. “Which part stores the data, and what stops this user writing?” A database stores tables; a role controls permissions. |
| Fivetran | Open each tutorial connection's status and history. | Point to observed sync state and last successful time, then to the matching raw table in Snowflake. “Does loading a car number tell us who drove it?” Explain source, destination, sync and freshness. Do not call an in-progress sync finished. |
| dbt | Open the tutorial job run and its model/test results, then Studio or the documented model in the UI if available. In Snowflake show the `AGENTS` join rule and named winner. | Compare the actual raw car number to the modelled driver for the same race and session. Point to the actual join rule. “Why is the race/session needed as well as the number?” Explain modelling, tests and context. |
| Analyst / Codex or Claude | In the current chat, verify the server identity, show the answer and SQL; open Snowflake Query History filtered to the actual agent user. | Compare the same question and SQL in both context modes. Point to actual observed calls and failures. “What information helped select the join?” Do not equate tool calls with all database queries or cost. |
| Documents / embeddings | Show an actual sourced passage in the chat and its linked FIA document in the browser, and the embedding update or coverage check. | “Why might a meaning-based search find this passage without the same words?” Explain embedding, passage and citation; verify coverage after refresh and label partial or unknown coverage. |
| Second agent | Show the second agent’s actual response beside the first, and the SQL in Query History if available. | “Do the filters and results agree? If not, what differs?” Shared context helps but does not guarantee the same answer. |

Use only values observed in the learner's account or live source; never present an example from a previous run as
current. Use the configured prefix rather than assuming `F1T`. If a product UI is inaccessible, say so, give the
learner a link and clear directions, and show a verified tool result as a fallback. Do not capture screens containing
passwords, API keys, tokens or private keys; let the learner handle those screens privately.
