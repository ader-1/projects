# Presentation plan: 6–8 minutes

Use the dashboard as the main visual. Prepare one screenshot of the figures and keep the included snapshot available in case classroom internet access fails. Record observations from the dataset you will actually present; do not reuse an old conclusion after changing dates or scoring.

## Before presenting

- All three members can explain the scoring formula and the API-to-dashboard process.
- The project runs from a clean environment using the README instructions.
- Your repository is accessible to the instructors, and the commit history shows actual contributions.
- Agree on the dataset, date range, minimum-games filter, and scoring settings.
- Rehearse one meaningful comparison and one caveat using the displayed results.

## Member 1: problem and data, 0:00–2:00

Introduce the stakeholder: a fantasy manager comparing observed player production before making lineup, trade, or scouting decisions.

Explain the repeatable process: date selection → scoreboard API → completed-game summaries → cleaned player appearances → fantasy scoring → dashboard.

Show the source and date label. If using the included snapshot, say explicitly that it is data for November 4–10, 2026, saved from the API for an offline demonstration. Point to the custom data-fetch function and explain how changing its dates repeats the work.

Suggested transition: “We convert those box scores into a consistent fantasy scoring system so we can compare players.”

## Member 2: dashboard and findings, 2:00–4:30

Expand **Fantasy scoring** in the sidebar to show the default weights and explain that league scoring can differ. Demonstrate **NBA teams**, **Positions**, and **Min. games**. Explain what changed in the eligible player pool.

Read two KPIs and connect them to the **Player rankings** figure. **Pool average / game** weights each eligible player equally; it is not the average of every player-game row. **Leading average / game** identifies the highest player average, while **Best single game** identifies one appearance rather than an average.

Complete these statements from the live dashboard:

- “For **[dates]**, with **[filters]**, our eligible pool contains **[number]** players.”
- “**[player]** leads the pool at **[number]** fantasy points per game across **[number]** appearances.”
- “Compared with **[player]**, **[player]** has **[observed difference]**. That supports examining **[specific lineup/trade/scouting question]**.”

Do not equate high past production with guaranteed future performance.

## Member 3: trend, limitations, and collaboration, 4:30–7:00

Open **Player comparison** and select two players to show their performance timelines. Then open **Recent form** and explain the trend as later-half FPPG minus earlier-half FPPG. A player needs at least two appearances in each half; a missing value means insufficient sample size.

Complete one observation from the displayed results:

“**[player]** changed from **[earlier FPPG]** to **[later FPPG]**, a difference of **[number]**. We would investigate **[minutes/role/opponents]** before treating this as a lasting change.”

Show **Download filtered rankings CSV** so a stakeholder can review the evidence outside the dashboard. Explain that **Save full API snapshot JSON** preserves the complete loaded dataset for another session, while CSV downloads reflect the active analysis settings. Explain one concrete limitation: a short sample, incomplete API coverage, differing opponents, or the absence of injury and fantasy-ownership information.

Open the GitHub commit history or a merged pull request. Each member briefly names their actual contribution. Close with the decision the dashboard helps a manager investigate and the extra context needed before acting.

## Questions to rehearse

| Question | Answer to understand |
| --- | --- |
| Why use an API? | The same function can retrieve structured data for a new period without manually copying box scores. |
| What is automated? | Game discovery, box-score retrieval, cleaning, scoring, and summary calculations. |
| Why exclude unfinished games and DNPs? | A partial game or nonappearance would distort comparisons of completed appearances. |
| Why use minimum games? | It reduces the influence of a single unusually strong or weak appearance. |
| Is trend a prediction? | No. It describes two observed halves of a chosen date window. |
| Why might totals and averages rank players differently? | Totals reflect both production per appearance and how many appearances occurred. |
| What if the API fails? | The dashboard reports the issue, and the saved historical API snapshot supports an offline demonstration. |
| What would you add next? | A permitted injury/ownership source, longer historical evaluation, or a league-specific roster connection. |

## Final rehearsal record

Fill this in together after a complete practice run:

```text
Presentation dataset and dates:
Scoring settings:
Filters and minimum games:
Finding 1, with numbers:
Finding 2, with numbers:
One limitation:
Repository URL:
Instructor access verified by:
Practice duration:
```
