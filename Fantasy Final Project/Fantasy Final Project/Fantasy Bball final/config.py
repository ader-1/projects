#    NBA Fantasy Picker
#    config.py - Settings for the project. Change these to match your league.

SEASON_START = '2026-10-20'    # first day of the regular season
DATA_FOLDER = 'data'           # where downloaded data is saved
DAYS_AHEAD = 7                 # how many days ahead to count upcoming games
AUTO_UPDATE_MINUTES = 15       # how often the app checks ESPN for new games
RECENT_FORM_WEIGHT = 0.4       # projection = 60% season average + 40% last 5 games

# Lineup slots. ESPN only lists players as G, F or C. UTIL can be anyone.
ROSTER_SLOTS = ['G', 'G', 'F', 'F', 'C', 'UTIL', 'UTIL', 'UTIL']

# Fantasy points per stat. DD = double-double bonus, TD = triple-double bonus.
# Add your own league's scoring here and it will show up in the Scoring dropdown.
SCORING_PRESETS = {
    'ESPN Points': {'PTS': 1, 'REB': 1, 'AST': 2, 'STL': 4, 'BLK': 4, 'TO': -2, 'FGM': 2,
                    'FGA': -1, 'FTM': 1, 'FTA': -1, '3PM': 1, 'DD': 0, 'TD': 0},
    'Yahoo': {'PTS': 1, 'REB': 1.2, 'AST': 1.5, 'STL': 3, 'BLK': 3, 'TO': -1, 'FGM': 0,
              'FGA': 0, 'FTM': 0, 'FTA': 0, '3PM': 0, 'DD': 0, 'TD': 0},
    'DraftKings': {'PTS': 1, 'REB': 1.25, 'AST': 1.5, 'STL': 2, 'BLK': 2, 'TO': -0.5, 'FGM': 0,
                   'FGA': 0, 'FTM': 0, 'FTA': 0, '3PM': 0.5, 'DD': 1.5, 'TD': 3},
}
DEFAULT_PRESET = 'ESPN Points'
