#    NBA Fantasy Picker
#    fantasy.py - Fantasy point math, player rankings, and lineup building.

import pandas as pd

import config

AVERAGE_STATS = ['MIN', 'PTS', 'REB', 'AST', 'STL', 'BLK', 'TO', '3PM']


def add_fantasy_points(logs, scoring):
    """
    Adds double-double (DD), triple-double (TD) and fantasy point (FPTS)
    columns to the game logs, using the points per stat in scoring.
    """
    logs = logs.copy()
    # Count how many of the five main stats reached 10 or more in each game
    tens = (logs[['PTS', 'REB', 'AST', 'STL', 'BLK']] >= 10).sum(axis=1)
    logs['DD'] = (tens >= 2).astype(int)
    logs['TD'] = (tens >= 3).astype(int)

    logs['FPTS'] = 0.0
    for stat, points in scoring.items():
        logs['FPTS'] = logs['FPTS'] + logs[stat] * points
    logs['FPTS'] = logs['FPTS'].round(1)
    return logs


def player_summary(logs, scoring, injuries, games_ahead, last_n_days=None):
    """
    Builds the rankings table: one row per player with their averages,
    fantasy points per game (FPPG), recent form, and projections.

    Args:
        logs (DataFrame): One row per player per game.
        scoring (dict): Points per stat.
        injuries (DataFrame): Injury report (player, injury_status, injury_note).
        games_ahead (dict): Games each team plays in the next week.
        last_n_days (int): Only use games from the last N days (None = season).
    """
    logs = add_fantasy_points(logs, scoring).sort_values('date')
    if last_n_days:
        cutoff = pd.to_datetime(logs['date'].max()) - pd.Timedelta(days=last_n_days)
        logs = logs[pd.to_datetime(logs['date']) > cutoff]

    players = logs.groupby('player_id')
    # The most recent game gives each player's current team
    summary = players[['player', 'team', 'position']].last()
    summary = summary.join(players[AVERAGE_STATS].mean().round(1))
    summary['GP'] = players.size()
    summary['FPPG'] = players['FPTS'].mean().round(1)
    summary['Last 5'] = players['FPTS'].apply(lambda x: x.tail(5).mean()).round(1)
    summary['Trend'] = (summary['Last 5'] - summary['FPPG']).round(1)

    # Projection = mix of season average and last 5 games
    w = config.RECENT_FORM_WEIGHT
    summary['Proj FPPG'] = ((1 - w) * summary['FPPG'] + w * summary['Last 5']).round(1)
    summary['Games Next 7D'] = summary['team'].map(games_ahead).fillna(0).astype(int)
    summary['Proj Week'] = (summary['Proj FPPG'] * summary['Games Next 7D']).round(1)

    # Attach each player's injury status (players not on the report are healthy)
    summary = summary.reset_index().merge(injuries.drop_duplicates('player'), on='player', how='left')
    summary['injury_status'] = summary['injury_status'].fillna('Healthy')
    summary['injury_note'] = summary['injury_note'].fillna('')
    summary = summary.rename(columns={'player': 'Player', 'team': 'Team',
                                      'position': 'Pos', 'injury_status': 'Status'})
    return summary.sort_values('Proj FPPG', ascending=False).reset_index(drop=True)


def best_lineup(summary, metric):
    """
    Builds the best lineup from the players in summary, ranked by metric.
    Fills the G, F and C slots first with the best player at that position,
    then fills the UTIL slots with the best players left. Injured (Out)
    players are skipped.

    Return:
        (lineup, bench) as two DataFrames.
    """
    pool = summary[summary['Status'] != 'Out'].sort_values(metric, ascending=False)
    slots = sorted(config.ROSTER_SLOTS, key=lambda slot: slot == 'UTIL')   # UTIL slots last

    lineup, used = [], []
    for slot in slots:
        for i, player in pool.iterrows():
            if player['player_id'] not in used and slot in ['UTIL', player['Pos']]:
                used.append(player['player_id'])
                lineup.append([slot, player['Player'], player['Team'], player['Pos'],
                               player['Status'], player[metric]])
                break

    lineup = pd.DataFrame(lineup, columns=['Slot', 'Player', 'Team', 'Pos', 'Status', metric])
    bench = summary[~summary['player_id'].isin(used)].sort_values(metric, ascending=False)
    return lineup, bench


def upgrade_targets(summary, my_ids, metric):
    """
    Finds players not on your team who would score more than someone on it.
    Each one is matched with the player you should drop: your worst player
    at the same position (or your worst player overall).
    """
    mine = summary[summary['player_id'].isin(my_ids)].sort_values(metric)
    available = summary[~summary['player_id'].isin(my_ids) &
                        (summary['Status'] != 'Out') & (summary['GP'] >= 3)]

    rows = []
    for i, player in available.iterrows():
        same_pos = mine[mine['Pos'] == player['Pos']]
        drop = same_pos.iloc[0] if not same_pos.empty else mine.iloc[0]
        if player[metric] > drop[metric]:
            rows.append([player['Player'], player['Team'], player['Pos'], player[metric],
                         drop['Player'], round(player[metric] - drop[metric], 1)])

    upgrades = pd.DataFrame(rows, columns=['Pick Up', 'Team', 'Pos', metric, 'Drop', 'Gain'])
    return upgrades.sort_values('Gain', ascending=False).head(10)
