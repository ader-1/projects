#    NBA Fantasy Picker
#    data.py - Gets NBA data from ESPN's API and saves it to CSV files.
#
#    ESPN's API is free and needs no API key. To update the data without
#    opening the dashboard, run:  python data.py

# ======================================================================
# ANNOTATED VERSION
# This file is the "Web Scraping and Data Manipulation" part of the project.
# It talks to ESPN's API with the requests package (Class 6), turns the
# JSON it gets back into Python dictionaries and pandas DataFrames
# (Classes 3-5), and saves the results as CSV files (Class 4).
#
# The flow of the file:
#   1. get_json()         - sends one request to ESPN and returns the JSON
#   2. get_games()        - which games were played on a given day
#   3. get_box_score()    - every player's stats from one game
#   4. get_injuries()     - the league injury report
#   5. load_csv()         - reads our saved CSV files back in
#   6. update_data()      - THE CUSTOM FUNCTION that automates all of the above
#   7. games_next_days()  - counts upcoming games per team
# ======================================================================

# ----- Imports -----
# os: work with folders and file paths (check if a file exists, make the data folder)
import os
# date / timedelta: today's date, and stepping forward one day at a time
from datetime import date, timedelta

# requests: sends GET requests to a web API (Class 6)
import requests
# pandas: DataFrames for our tables of stats (Class 5)
import pandas as pd

# Our own settings file
import config

# ----- Constants -----
# The start of every ESPN NBA web address. Each function adds the end
# (like '/scoreboard') to this to build the full URL.
BASE_URL = 'https://site.api.espn.com/apis/site/v2/sports/basketball/nba'
# os.path.join builds a file path like 'data/game_logs.csv' that works on
# both Windows and Mac.
LOG_FILE = os.path.join(config.DATA_FOLDER, 'game_logs.csv')       # one row per player per game
SCHEDULE_FILE = os.path.join(config.DATA_FOLDER, 'schedule.csv')   # games coming up this week
INJURY_FILE = os.path.join(config.DATA_FOLDER, 'injuries.csv')     # current injury report

# These two dictionaries translate ESPN's long stat names into the short
# column names we use everywhere else (for example 'points' -> 'PTS').
# ESPN's box score gives each stat a long name. These map them to short column names.
STAT_KEYS = {'minutes': 'MIN', 'points': 'PTS', 'rebounds': 'REB', 'assists': 'AST',
             'steals': 'STL', 'blocks': 'BLK', 'turnovers': 'TO'}
# For shooting stats the value is a tuple of two column names, because
# ESPN sends something like '10-19' that we split into made (10) and attempted (19).
# Shooting stats come as one string like '10-19' (made-attempted)
SHOT_KEYS = {'fieldGoalsMade-fieldGoalsAttempted': ('FGM', 'FGA'),
             'threePointFieldGoalsMade-threePointFieldGoalsAttempted': ('3PM', '3PA'),
             'freeThrowsMade-freeThrowsAttempted': ('FTM', 'FTA')}


# ----------------------------------------------------------------------
# 1. get_json(): the one place where we actually call the API
# ----------------------------------------------------------------------
def get_json(endpoint, params=None):
    """Sends a GET request to ESPN and returns the JSON as a dictionary."""
    # requests.get() sends the request. params becomes the query string
    # after the "?" in the URL, e.g. ?dates=20261128. timeout=20 means
    # give up after 20 seconds instead of waiting forever.
    r = requests.get(BASE_URL + endpoint, params=params, timeout=20)
    r.raise_for_status()   # turns a bad response (404, 500) into an error
    # .json() turns the JSON text into a Python dictionary (like json.load in Class 6)
    return r.json()


# ----------------------------------------------------------------------
# Helper: safely turn text into a whole number
# ----------------------------------------------------------------------
def to_int(value):
    """Turns a stat like '12' into 12. Blank values like '--' become 0."""
    # try/except (Class 4): if int() fails because the value is '--' or
    # missing, we return 0 instead of crashing the program.
    try:
        return int(value)
    except (ValueError, TypeError):
        return 0


# ----------------------------------------------------------------------
# 2. get_games(): which games happened (or will happen) on one day
# ----------------------------------------------------------------------
def get_games(day):
    """Returns a list of the regular season / playoff games on one day."""
    # The scoreboard endpoint wants the date as YYYYMMDD, so strftime formats it that way
    data = get_json('/scoreboard', {'dates': day.strftime('%Y%m%d')})
    games = []
    # data['events'] is a list where each item is one game
    for event in data['events']:
        # Season type 2 = regular season, 3 = playoffs. Skip the All-Star game.
        if event['season']['type'] not in [2, 3] or 'All-Star' in event['name']:
            continue   # 'continue' skips to the next game in the loop
        teams = event['competitions'][0]['competitors']
        # Keep only the few pieces of the JSON we actually need, in a simple dictionary
        games.append({'game_id': event['id'],
                      'date': day.strftime('%Y-%m-%d'),
                      'completed': event['status']['type']['completed'],   # True once the game is final
                      'home_team': teams[0]['team']['abbreviation'],
                      'away_team': teams[1]['team']['abbreviation']})
    return games


# ----------------------------------------------------------------------
# 3. get_box_score(): every player's stat line from one game
# ----------------------------------------------------------------------
def get_box_score(game_id, game_date):
    """Returns a list with one dictionary per player who played in the game."""
    data = get_json('/summary', {'event': game_id})
    # A list comprehension that builds a list of the two team abbreviations, e.g. ['WSH', 'ORL']
    teams = [t['team']['abbreviation'] for t in data['header']['competitions'][0]['competitors']]
    rows = []
    # Outer loop: once for each team in the game
    for team_block in data['boxscore']['players']:
        team = team_block['team']['abbreviation']
        stat_block = team_block['statistics'][0]
        # Inner loop: once for each player on that team
        for player in stat_block['athletes']:
            # zip() pairs the list of stat names with the list of values.
            # dict() turns those pairs into a dictionary.
            # Pair each stat name with its value, e.g. {'points': '23', ...}
            stats = dict(zip(stat_block['keys'], player['stats']))
            if to_int(stats.get('minutes')) == 0:
                continue   # player did not get in the game
            # Start this player's row with who they are and which game it was
            row = {'game_id': game_id, 'date': game_date,
                   'player_id': player['athlete']['id'],
                   'player': player['athlete']['displayName'],
                   'position': player['athlete']['position']['abbreviation'],
                   'team': team,
                   # The opponent is whichever team in the game is not this player's team
                   'opponent': [t for t in teams if t != team][0]}
            # Add the simple stats using the STAT_KEYS translation dictionary
            for key, column in STAT_KEYS.items():
                row[column] = to_int(stats.get(key))
            # Split shooting stats like '10-19' into made and attempted columns
            for key, (made, attempted) in SHOT_KEYS.items():
                shots = stats.get(key, '0-0').split('-')
                row[made], row[attempted] = to_int(shots[0]), to_int(shots[1])
            rows.append(row)
    # A list of dictionaries is easy to turn into a DataFrame later with pd.DataFrame(rows)
    return rows


# ----------------------------------------------------------------------
# 4. get_injuries(): the current league injury report
# ----------------------------------------------------------------------
def get_injuries():
    """Returns ESPN's current injury report as a DataFrame."""
    rows = []
    # The JSON is grouped by team, and each team has a list of injured players
    for team in get_json('/injuries')['injuries']:
        for injury in team['injuries']:
            rows.append({'player': injury['athlete']['displayName'],
                         'injury_status': injury['status'],                  # e.g. 'Out' or 'Day-To-Day'
                         # .get() returns '' instead of an error if there is no comment
                         'injury_note': injury.get('shortComment', '')})
    return pd.DataFrame(rows)


# ----------------------------------------------------------------------
# 5. load_csv(): read a saved CSV file back into a DataFrame
# ----------------------------------------------------------------------
def load_csv(path, columns=None):
    """Loads a saved CSV file, or returns an empty DataFrame if it doesn't exist yet."""
    # On the very first run nothing has been downloaded yet, so we return an
    # empty table instead of crashing.
    if not os.path.exists(path):
        return pd.DataFrame(columns=columns)
    # Read ids as text so they match the ids that come from ESPN
    # .fillna('') replaces missing values with blank text
    return pd.read_csv(path, dtype={'game_id': str, 'player_id': str}).fillna('')


# ----------------------------------------------------------------------
# 6. update_data(): THE CUSTOM FUNCTION THAT AUTOMATES THE PROCESS
#    (Rubric: "Automated a process by creating and using one custom
#    function so the process is repeatable.")
#    It is called in three places:
#      - app.py, when the dashboard starts
#      - app.py run_update(), when you click "Update Data"
#      - app.py run_update(), every 15 minutes from the dcc.Interval timer
# ----------------------------------------------------------------------
def update_data():
    """
    Our custom function that automates the data process. It downloads every box
    score we don't have yet, the upcoming schedule, and the injury report.

    The first run downloads the whole season (a few minutes). After that it
    only downloads new games, so it can be run over and over (the dashboard
    runs it every few minutes).

    Return:
        A message saying how many new games were added.
    """
    # Make the data folder if it isn't there yet (exist_ok=True means no error if it is)
    os.makedirs(config.DATA_FOLDER, exist_ok=True)
    # Load the games we already have, and make a set of their ids.
    # A set is like a list but checking "is this id in it?" is very fast.
    logs = load_csv(LOG_FILE)
    have_ids = set(logs['game_id']) if not logs.empty else set()

    # Step 1: decide which days to check.
    # First run: start at the beginning of the season.
    # Later runs: start 3 days before our newest game, so it only checks a few days.
    # Start a few days before our latest game in case a game was missed
    if logs.empty:
        day = date.fromisoformat(config.SEASON_START)
    else:
        day = date.fromisoformat(logs['date'].max()) - timedelta(days=3)
    # Look ahead a week too, so we know each team's upcoming games
    last_day = date.today() + timedelta(days=config.DAYS_AHEAD - 1)

    # Step 2: loop over each day (a while loop, Class 2)
    new_rows, upcoming = [], []
    while day <= last_day:
        try:
            for game in get_games(day):
                # Finished game we don't have yet -> download its box score
                if game['completed'] and game['game_id'] not in have_ids:
                    new_rows += get_box_score(game['game_id'], game['date'])
                    have_ids.add(game['game_id'])
                # Game that hasn't been played yet -> save it as an upcoming game
                elif not game['completed'] and day >= date.today():
                    upcoming.append(game)
        # If ESPN fails for one day, print a message and keep going
        # instead of crashing (try/except from Class 4)
        except (requests.RequestException, KeyError) as error:
            print(f'Skipped {day}: {error}')   # it will be tried again next update
        day = day + timedelta(days=1)   # move on to the next day

    # Step 3: save everything to CSV files
    if new_rows:
        # pd.concat stacks the old table and the new rows into one table
        logs = pd.concat([logs, pd.DataFrame(new_rows)], ignore_index=True)
        logs.to_csv(LOG_FILE, index=False)
    pd.DataFrame(upcoming, columns=['game_id', 'date', 'completed', 'home_team', 'away_team']
                 ).to_csv(SCHEDULE_FILE, index=False)
    # Step 4: refresh the injury report (in its own try so a failure here
    # doesn't undo the games we just saved)
    try:
        get_injuries().to_csv(INJURY_FILE, index=False)
    except (requests.RequestException, KeyError) as error:
        print(f'Could not update injuries: {error}')

    # Step 5: report how many new games were added
    new_games = len(set(row['game_id'] for row in new_rows))
    print(f'Added {new_games} new game(s).')
    return f'Added {new_games} new game(s)'


# ----------------------------------------------------------------------
# 7. games_next_days(): how many games each team has coming up
# ----------------------------------------------------------------------
def games_next_days():
    """Counts upcoming games for each team, e.g. {'BOS': 4, 'LAL': 3, ...}"""
    schedule = load_csv(SCHEDULE_FILE, columns=['home_team', 'away_team'])
    # Stack the home and away columns into one long column, then
    # value_counts() counts how many times each team appears.
    # .to_dict() turns the result into a dictionary.
    return pd.concat([schedule['home_team'], schedule['away_team']]).value_counts().to_dict()


# This block only runs when you type "python data.py" in the terminal,
# not when another file imports data.py.
if __name__ == '__main__':
    update_data()
