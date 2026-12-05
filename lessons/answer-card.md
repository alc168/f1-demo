# Answer card: the check questions for a second agent

Paste these into a new Codex chat (or any agent that has the `f1t-analyst` tools). Ask them one at a time.

    Use only the f1t-analyst tools. Call get_context first. Show the SQL you ran.

    1. Which drivers gained the most places from qualifying to the race over the 2025 season?
       Give the top three with their net places gained.

    2. How many overtakes did Lewis Hamilton make in the first half of the 2025 season versus the second half?
       Say how you split the season and what counts as an overtake in this data.

    3. What do the FIA regulations say about how many sets of dry-weather tyres a driver may use over a race
       weekend? Quote the rule and give its source_url.

## Expected (full 2025 season loaded, dbt run after it)

| # | Expected | Notes |
|---|---|---|
| 1 | Hülkenberg +75, Bearman +73, Albon +66 | Then Ocon +61, Hamilton and Stroll +53. Needs the `qualifying_to_race` join. |
| 2 | 133 in the first half, 151 in the second | Depends on where the season is split; the agent should say. Position changes from pit stops and penalties count too. |
| 3 | A quote from the Sporting Regulations' tyre article, with a `source_url` on fia.com | Wording may differ; the citation is what matters. |

Numbers that differ usually mean a different join or filter: compare the SQL. Differences in wording or format
don't matter.
