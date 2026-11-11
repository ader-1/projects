# CourtVision: Fantasy Basketball Dashboard

A Python dashboard that helps fantasy basketball managers compare NBA players using observed game performance. It connects to ESPN's public NBA JSON endpoints, cleans completed-game box scores, calculates fantasy points, and presents rankings, KPIs, comparisons, and trends in Streamlit.

This is a descriptive decision-support project. It does not connect to a private fantasy league or predict future performance.

## Run the dashboard

Use Python 3.11 or newer. From this project folder in PowerShell:

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Streamlit prints the local address to open in your browser. If PowerShell blocks activation, use the environment's executable directly:

```powershell
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m streamlit run app.py
```

On macOS/Linux, create the environment with `python3 -m venv .venv`, activate it with `source .venv/bin/activate`, then run the same `python` commands.

The dashboard starts with the included API snapshot for **November 4–10, 2026**, containing **53 completed games and 1,205 player appearances**. This saved dataset allows a presentation without an internet connection. Its dates and source are displayed; a snapshot does not automatically update as new games are played. Use the dashboard's API refresh controls to analyze another date range. Fresh API requests require internet access; no API key is required.

## What to show stakeholders

The intended stakeholder is a fantasy basketball manager deciding which players deserve closer attention for lineup, trade, or scouting decisions.

1. In the sidebar, select an **API date range** and press **Fetch NBA data**, or press **Use saved API sample**. You can also upload a JSON file under **Upload a saved snapshot**.
2. Expand **Analysis dates** to examine a smaller period within the loaded dataset. Use **NBA teams**, **Positions**, **Min. games**, **Min. min/game**, and **Find a player** to define the comparison.
3. Review **Players in view**, **Pool average / game**, **Leading average / game**, and **Best single game**. The caption names the leader and states how many distinct games contain eligible players.
4. In **Player rankings**, inspect the production ranking and minutes-versus-production figure. In **Player comparison**, select up to four players to compare their timelines and averages.
5. In **Recent form**, review the trend between the earlier and later halves of the selected window. **How it works** explains the source, formulas, and limitations.
6. Download filtered rankings or game logs as CSV. **Save full API snapshot JSON** preserves the entire loaded dataset and its provenance for later upload; it does not save the active scoring or filters.

Changing filters changes the population being compared. A high average from one game is weaker evidence than a similar average sustained over several games, so always report the minimum-games setting with a finding.

## Data and calculations

ESPN provides the game dates, player identifiers, names, teams, listed positions, minutes, and box-score statistics. The project uses these public endpoints:

- [NBA scoreboard](https://site.api.espn.com/apis/site/v2/sports/basketball/nba/scoreboard?dates=20250315): discover games for a date.
- [NBA game summary example](https://site.api.espn.com/apis/site/v2/sports/basketball/nba/summary?event=401705534): retrieve player box scores for a completed game.

These endpoints are publicly accessible but are not a documented, supported API contract. Availability and field names can change. The code uses timeouts and reports incomplete downloads rather than treating missing games as zero performance. Limit requests to the dates needed for your analysis. The dashboard limits one fetch to 31 days.

Only completed games and actual playing appearances belong in the analysis. Players are grouped by their stable API player identifier so a name change or trade does not create a new player. The box-score date range is shown alongside the results.

The default scoring follows the NBA's published fantasy scoring weights:

```text
Fantasy points = PTS + 1.2 × REB + 1.5 × AST + 3 × STL + 3 × BLK − TOV
```

The scoring weights can be changed in the dashboard to match a points league. These are project defaults, not a claim about every platform's current league settings. See the [NBA scoring announcement](https://www.nba.com/news/nba-unveils-new-official-fantasy-scoring).

| Measure | Definition | Why it helps |
| --- | --- | --- |
| Player FPPG | Total fantasy points divided by appearances in the selected window | Compare production per game |
| Mean player FPPG | Arithmetic mean of the eligible players' individual FPPG values | Describe the filtered player pool; each player has equal weight |
| Leading player | Eligible player with the highest FPPG | Identify the strongest observed average |
| Best single game | Maximum fantasy points from one eligible player's appearance | Identify the highest observed single-game production |
| Completed games | Number of distinct NBA game IDs in the displayed data | State the scope of the evidence |
| Total fantasy points | Sum across a player's appearances | Show production accumulated during the window |
| Fantasy points per minute | Fantasy points divided by playing minutes | Compare production relative to playing time |
| Standard deviation | Sample standard deviation of per-game fantasy points | Describe observed variation; one appearance has no sample estimate |
| Trend | Later-half FPPG minus earlier-half FPPG | Describe a change in the selected period; requires at least two appearances in each half |

The trend uses the midpoint of the selected date range for every player, rather than choosing a different split for each player's appearances. It is a change in fantasy points per game, not a percentage or a forecast. A missing trend means there is insufficient evidence, not that a player's performance stayed flat.

The source does not supply fantasy ownership, roster availability, fantasy salaries, or a complete injury assessment. Do not call a player a waiver-wire bargain or recommend a future outcome solely from these charts. Different opponents, changing roles, small samples, and missing API games can affect the comparison.

## Repeat the automated process

The custom data-fetch function discovers completed games, downloads their box scores, and normalizes appearances into a repeatable table. The analytics functions then score and summarize that table. You can run the data refresh independently of the dashboard:

```powershell
python refresh_data.py --start 2026-11-04 --end 2026-11-10 --output data/my_snapshot.json
```

Upload the resulting JSON in the dashboard using **Upload a saved snapshot**. Keep the supplied demo snapshot intact for a known presentation fallback. Record the date range, scoring settings, and any missing-game warnings when discussing refreshed results.

## Project files

```text
app.py                  Streamlit dashboard and interactive figures
data_source.py          API connection, cleaning, and snapshot handling
analytics.py            Fantasy scoring and player summary functions
refresh_data.py         Command-line API refresh
requirements.txt        Python dependencies
.streamlit/config.toml  Dashboard theme
data/demo_snapshot.json Saved real API data for the offline demonstration
tests/                  Automated checks for meaningful data/analysis cases
docs/PRESENTATION.md     Six-to-eight-minute presentation plan
docs/TEAMWORK.md         Three-person GitHub workflow and contribution log
.github/                Pull request template for the shared repository
```

The existing repository's `.github/workflows/tests.yml` runs the Python checks on pushes and pull requests.

Run the checks from this folder:

```powershell
python -m unittest discover -s tests -v
```

The test workflow is provided in the existing repository's root `.github/workflows/tests.yml`, because GitHub discovers workflows only there. It supports this project's current `fantasy_basketball` subfolder layout and also supports the application at the repository root. If you copy only this application folder into a different repository, copy the workflow into that repository's root `.github/workflows` folder too. The pull request template in this folder's `.github` directory can also be copied to the shared repository's root `.github` directory.

## Rubric evidence

| Requirement | Points | Evidence to show |
| --- | ---: | --- |
| Source and manipulate data through an API | 5 | API request code, normalized appearances, and source/date labels |
| Automate a repeatable process with a custom function | 10 | Run a date-range refresh and explain the fetch and scoring functions |
| Collaborative GitHub shared with instructors | 10 | Team repository, collaborator access, and instructor invitation |
| Version control with at least one commit | 10 | Actual commit history; each member should contribute meaningful work |
| At least one business-relevant figure | 10 | Player ranking, comparison, and trend charts tied to a manager's decision |
| At least one KPI using summary statistics | 10 | FPPG, mean player FPPG, leading average, and completed-game count |
| Presentation explaining use and insights | 25 | Demonstrate the dashboard and explain findings from the displayed data |
| Understandable, commented code | 10 | Function docstrings, targeted comments, and readable modules |
| Concise, elegant solution | 10 | Shared calculation functions, focused modules, and reproducible commands |
| **Total** | **100** | |

The code and documents prepare the project for these requirements. Your team still needs to make its own contributions, push to its shared repository, grant instructor access, and deliver the presentation. Replace the team placeholders in [TEAMWORK.md](docs/TEAMWORK.md) with real names and actual work. The assignment mentions pairs while your plan has three members; confirm that team size with your instructor.
