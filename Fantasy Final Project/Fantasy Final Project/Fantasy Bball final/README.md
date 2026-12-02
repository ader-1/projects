# NBA Fantasy Picker

A Python dashboard that pulls NBA stats from ESPN's API and helps fantasy basketball managers
decide who to draft, start, pick up and drop.

Built with **requests**, **pandas**, **plotly** and **Dash**.

## How to run it

```
pip install -r requirements.txt
python app.py
```

Then open <http://127.0.0.1:8050> in your browser. Press **Control + C** in the terminal to stop.

The first run downloads every current score of the season. After that only new
games are downloaded. While the app is open it checks for new games every 15 minutes, or you can
click **Update Data**. To update without opening the dashboard, run `python data.py`.

## Using the dashboard

| Tab | What it shows |
|---|---|
| **Rankings** | KPI cards (average, median and highest fantasy points per game, hottest player) and every player ranked by projected fantasy points. Filter by time frame, position, team, games played and injury status. Click a column to sort; type in the filter row to search (e.g. `>40` under FPPG). |
| **Players** | Pick one player to look them up, or up to 5 to compare them side by side (for trades and start/sit decisions). Shows their stats, injury status, charts and game log. |
| **Best Lineup** | The best possible lineup in the league, plus the hottest and coldest players (last 5 games vs season average). |
| **My Team** | Enter your roster (saved in your browser) to see your best lineup, bench, injury alerts and pickup ideas (who to add and who to drop). |

## Project files

| File | Purpose |
|---|---|
| `app.py` | The Dash dashboard (layout and callbacks) |
| `data.py` | Gets data from ESPN's API and saves it to `data/` as CSV files |
| `fantasy.py` | Fantasy point math, rankings, lineup builder and pickup suggestions |
| `config.py` | Settings: season start, scoring presets, lineup slots |

