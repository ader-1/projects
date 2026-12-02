# NBA Fantasy Picker
# README file for instructions on running it
# To stop the app, press Control + C in the terminal.

import plotly.express as px
import dash
from dash import dcc, html, dash_table
from dash.dependencies import Input, Output

import config
import data
import fantasy

# Colors for the positions in our charts
POS_COLORS = {'G': '#1d428a', 'F': '#c8102e', 'C': '#fdb927'}
METRIC_OPTIONS = [{'label': 'Projected FPPG', 'value': 'Proj FPPG'},
                  {'label': 'Season FPPG', 'value': 'FPPG'},
                  {'label': 'Last 5 games', 'value': 'Last 5'},
                  {'label': 'Projected next 7 days', 'value': 'Proj Week'}]
TABLE_COLUMNS = ['Player', 'Team', 'Pos', 'Status', 'GP', 'MIN', 'FPPG', 'Proj FPPG', 'Last 5',
                 'Trend', 'Games Next 7D', 'Proj Week', 'PTS', 'REB', 'AST', 'STL', 'BLK', 'TO', '3PM']
# The stats you can give points to: PTS, REB, AST, ...
SCORING_STATS = list(config.SCORING_PRESETS[config.DEFAULT_PRESET])


# Data. reload_data() runs at the start and again after every update.
def reload_data():
    global LOGS, INJURIES, GAMES_AHEAD
    LOGS = data.load_csv(data.LOG_FILE)
    INJURIES = data.load_csv(data.INJURY_FILE, columns=['player', 'injury_status', 'injury_note'])
    GAMES_AHEAD = data.games_next_days()


def get_summary(scoring, last_n_days=None):
    """The rankings table for every player, using the points per stat in scoring."""
    return fantasy.player_summary(LOGS, scoring, INJURIES, GAMES_AHEAD, last_n_days)


def status_text():
    return (f"{LOGS['game_id'].nunique()} games / {LOGS['player_id'].nunique()} players loaded. "
            f"Data through {LOGS['date'].max()}.")


def player_options():
    """Dropdown options for every player, like 'LeBron James (LAL)'."""
    players = LOGS.sort_values('date').groupby('player_id')[['player', 'team']].last()
    return [{'label': f"{p['player']} ({p['team']})", 'value': player_id}
            for player_id, p in players.sort_values('player').iterrows()]



# Small helpers so the layout code stays short
def label(text):
    return html.B(text, style={'margin': '0 8px 0 20px'})


def dropdown(id, options, width, **kwargs):
    return dcc.Dropdown(id=id, options=options, style={'width': width, 'display': 'inline-block',
                                                       'vertical-align': 'middle'}, **kwargs)


def side_by_side(left, right):
    return html.Div([html.Div(left, style={'width': '49%', 'display': 'inline-block', 'vertical-align': 'top'}),
                     html.Div(right, style={'width': '49%', 'display': 'inline-block', 'margin-left': '2%'})])


def stat_card(title, value):
    return html.Div([html.Div(title, style={'font-size': 13, 'color': '#555'}),
                     html.B(value, style={'font-size': 22})],
                    style={'display': 'inline-block', 'border': '1px solid #ccc', 'border-radius': '6px',
                           'padding': '8px 16px', 'margin': '5px', 'text-align': 'center',
                           'background-color': 'white'})


def make_table(df, page_size=10, filters=False):
    """Turns a DataFrame into a table you can sort (click a header).
    filters=True adds a row under the headers where you can type to filter."""
    return dash_table.DataTable(
        data=df.to_dict('records'),
        columns=[{'name': c, 'id': c} for c in df.columns],
        sort_action='native', filter_action='native' if filters else 'none', page_size=page_size,
        style_table={'overflowX': 'auto'},
        style_cell={'font-family': 'Arial', 'font-size': 14, 'text-align': 'center'},
        style_header={'background-color': '#1d428a', 'color': 'white', 'font-weight': 'bold'},
        # Injured players in red
        style_data_conditional=[{'if': {'filter_query': '{Status} = "Out"'}, 'color': '#c8102e'}])



# Layout
# Get any new games from ESPN before building the dashboard
print('Checking ESPN for new games...')
try:
    data.update_data()
except Exception as error:
    print(f'Update failed, using saved data instead: {error}')
reload_data()

app = dash.Dash(__name__, title='NBA Fantasy Picker')

app.layout = html.Div([
    # Header: title, update button, and scoring preset
    html.Div([
        html.H1('NBA Fantasy Picker', style={'display': 'inline-block', 'margin': '0 30px 0 0'}),
        html.Button('Update Data', id='update-btn', style={'font-size': 16, 'padding': '6px 14px'}),
        html.Span(status_text(), id='status-text', style={'margin-left': '15px', 'color': '#555'}),
        html.Br(),
        label('Scoring:'),
        dropdown('preset-dd', list(config.SCORING_PRESETS), '200px', value=config.DEFAULT_PRESET,
                 clearable=False),
        html.Span(" or type your league's points per stat:", style={'margin': '0 10px', 'color': '#555'}),
        # One number box per stat. Picking a preset fills them in; you can then change any of them.
        html.Div([html.Div([html.B(stat), html.Br(),
                            dcc.Input(id=f'score-{stat}', type='number', debounce=True, style={'width': '55px'})],
                           style={'display': 'inline-block', 'margin': '5px', 'text-align': 'center'})
                  for stat in SCORING_STATS]),
    ], style={'padding': '15px', 'background-color': '#e8eef8'}),

    # Holds the current points per stat so every tab can use them
    dcc.Store(id='scoring', data=config.SCORING_PRESETS[config.DEFAULT_PRESET]),

    # Checks ESPN for new games every few minutes while the app is open
    dcc.Interval(id='auto-update', interval=config.AUTO_UPDATE_MINUTES * 60 * 1000),

    dcc.Tabs([
        dcc.Tab(label='Rankings', children=[
            html.Div([
                label('Time frame:'),
                dropdown('rank-window', [{'label': 'Whole season', 'value': 0},
                                         {'label': 'Last 7 days', 'value': 7},
                                         {'label': 'Last 14 days', 'value': 14},
                                         {'label': 'Last 30 days', 'value': 30}], '160px',
                         value=0, clearable=False),
                label('Position:'),
                dropdown('rank-pos', ['All', 'G', 'F', 'C'], '90px', value='All', clearable=False),
                label('Team:'),
                dropdown('rank-team', sorted(LOGS['team'].unique()), '120px', placeholder='All teams'),
                label('Min games:'),
                dcc.Input(id='rank-min-gp', type='number', value=3, min=0, style={'width': '60px'}),
                dcc.Checklist(id='rank-hide-out', options=[{'label': ' Hide injured (Out)', 'value': 'hide'}],
                              value=[], style={'display': 'inline-block', 'margin-left': '20px'}),
            ], style={'margin': '10px 0'}),
            html.H3('Key Performance Indicators'),
            html.Div(id='kpi-cards'),
            dcc.Graph(id='rank-graph'),
            html.P('Click a column name to sort. Type in the row under the headers to filter, e.g. ">25" '
                   'under FPPG. Trend = last 5 games minus season average.', style={'color': '#555'}),
            html.Div(id='rank-table'),
        ]),

        dcc.Tab(label='Players', children=[
            html.Div([label('Players:'),
                      dropdown('players-dd', player_options(), '700px', multi=True,
                               placeholder='Pick 1 player to look them up, or up to 5 to compare...')],
                     style={'margin': '10px 0'}),
            html.Div(id='players-output'),
        ]),

        dcc.Tab(label='Best Lineup', children=[
            html.Div([label('Rank players by:'),
                      dcc.RadioItems(id='lineup-metric', options=METRIC_OPTIONS, value='Proj FPPG',
                                     inline=True, style={'display': 'inline-block'})],
                     style={'margin': '10px 0'}),
            html.Div(id='lineup-output'),
        ]),

        dcc.Tab(label='My Team', children=[
            html.Div([label('My team:'),
                      # persistence saves your picks in the browser for next time
                      dropdown('my-team-dd', player_options(), '800px', multi=True,
                               placeholder='Add your players...', persistence=True,
                               persistence_type='local')],
                     style={'margin': '10px 0'}),
            html.Div([label('Rank players by:'),
                      dcc.RadioItems(id='my-team-metric', options=METRIC_OPTIONS, value='Proj FPPG',
                                     inline=True, style={'display': 'inline-block'})]),
            html.Div(id='my-team-output'),
        ]),
    ]),
], style={'font-family': 'Arial', 'background-color': '#fafafa', 'min-height': '100vh'})



# Callbacks
# Every tab also listens to 'status-text', which changes after each data
# update, so the whole dashboard redraws with the new games.
@app.callback(
    Output('status-text', 'children'),
    Input('update-btn', 'n_clicks'),
    Input('auto-update', 'n_intervals'),
    prevent_initial_call=True)
def run_update(n_clicks, n_intervals):
    try:
        result = data.update_data()
    except Exception as error:
        return f'Update failed: {error}'
    reload_data()
    return f'{status_text()} {result}.'


# Picking a preset fills every number box with that preset's points
@app.callback(
    [Output(f'score-{stat}', 'value') for stat in SCORING_STATS],
    Input('preset-dd', 'value'))
def fill_scoring_boxes(preset):
    return [config.SCORING_PRESETS[preset][stat] for stat in SCORING_STATS]


# Whenever a number box changes, save all the points in one dictionary.
# The tabs listen to this, so they recalculate with your league's scoring.
@app.callback(
    Output('scoring', 'data'),
    [Input(f'score-{stat}', 'value') for stat in SCORING_STATS])
def save_scoring(*points):
    # *points collects all 13 box values into one tuple. A blank box counts as 0.
    return {stat: (value or 0) for stat, value in zip(SCORING_STATS, points)}


@app.callback(
    Output('kpi-cards', 'children'),
    Output('rank-graph', 'figure'),
    Output('rank-table', 'children'),
    Input('scoring', 'data'),
    Input('status-text', 'children'),
    Input('rank-window', 'value'),
    Input('rank-pos', 'value'),
    Input('rank-team', 'value'),
    Input('rank-min-gp', 'value'),
    Input('rank-hide-out', 'value'))
def update_rankings(scoring, status, window, position, team, min_gp, hide_out):
    summary = get_summary(scoring, window)
    if position != 'All':
        summary = summary[summary['Pos'] == position]
    if team:
        summary = summary[summary['Team'] == team]
    if hide_out:
        summary = summary[summary['Status'] != 'Out']
    summary = summary[summary['GP'] >= (min_gp or 0)]
    if summary.empty:
        return html.H3('No players match these filters.'), px.bar(), None

    # KPIs: summary statistics (mean, median, max) for the players shown
    top = summary.loc[summary['FPPG'].idxmax()]
    hottest = summary.loc[summary['Trend'].idxmax()]
    kpis = [stat_card('Players', len(summary)),
            stat_card('Average FPPG', round(summary['FPPG'].mean(), 1)),
            stat_card('Median FPPG', round(summary['FPPG'].median(), 1)),
            stat_card('Highest FPPG', f"{top['FPPG']} - {top['Player']}"),
            stat_card('Hottest (last 5 vs avg)', f"{hottest['Trend']:+} - {hottest['Player']}"),
            stat_card('Average minutes', round(summary['MIN'].mean(), 1))]

    graph = px.bar(summary.head(20), x='Proj FPPG', y='Player', orientation='h', color='Pos',
                   hover_data=['Team', 'FPPG', 'Last 5', 'GP', 'Status'],
                   title='Top 20 by Projected Fantasy Points per Game', color_discrete_map=POS_COLORS)
    graph.update_layout({'yaxis': {'categoryorder': 'total ascending', 'dtick': 1}, 'height': 550})

    return kpis, graph, make_table(summary[TABLE_COLUMNS], page_size=25, filters=True)


@app.callback(
    Output('players-output', 'children'),
    Input('players-dd', 'value'),
    Input('scoring', 'data'),
    Input('status-text', 'children'))
def update_players(player_ids, scoring, status):
    if not player_ids:
        return html.H3('Pick a player above to see their stats, or pick several to compare them.')

    player_ids = player_ids[:5]
    summary = get_summary(scoring)
    chosen = summary[summary['player_id'].isin(player_ids)]
    games = fantasy.add_fantasy_points(LOGS[LOGS['player_id'].isin(player_ids)], scoring)
    best = chosen.iloc[0]   # summary is already sorted by Proj FPPG

    # melt() turns the table "long" so plotly can make a grouped bar chart
    stats = ['FPPG', 'Proj FPPG', 'Last 5', 'PTS', 'REB', 'AST', 'STL', 'BLK', '3PM', 'TO']
    long = chosen.melt(id_vars='Player', value_vars=stats, var_name='Stat', value_name='Per game')
    bar = px.bar(long, x='Stat', y='Per game', color='Player', barmode='group', title='Per game averages')
    line = px.line(games.sort_values('date'), x='date', y='FPTS', color='player', markers=True,
                   title='Fantasy points game by game', labels={'date': 'Game date', 'player': 'Player'})

    game_log = games.sort_values('date', ascending=False)[
        ['date', 'player', 'opponent', 'MIN', 'FPTS', 'PTS', 'REB', 'AST', 'STL', 'BLK', 'TO', '3PM']]
    hurt = chosen[chosen['Status'] != 'Healthy']

    return html.Div([
        html.H3(f"Best pick by projection: {best['Player']} ({best['Proj FPPG']} projected FPPG)",
                style={'color': 'green'}) if len(chosen) > 1 else None,
        html.Ul([html.Li(f"{p['Player']}: {p['Status']} - {p['injury_note']}", style={'color': '#c8102e'})
                 for i, p in hurt.iterrows()]),
        make_table(chosen[TABLE_COLUMNS]),
        side_by_side(dcc.Graph(figure=bar), dcc.Graph(figure=line)),
        html.H3('Game log'),
        make_table(game_log, page_size=15),
    ])


@app.callback(
    Output('lineup-output', 'children'),
    Input('lineup-metric', 'value'),
    Input('scoring', 'data'),
    Input('status-text', 'children'))
def update_lineup(metric, scoring, status):
    summary = get_summary(scoring)
    # Ignore players with only one or two games so one lucky night doesn't count
    lineup, bench = fantasy.best_lineup(summary[summary['GP'] >= 3], metric)
    total = round(lineup[metric].sum(), 1)
    graph = px.bar(lineup, x=metric, y='Player', color='Slot', orientation='h',
                   title=f'Best possible lineup - total {metric}: {total}')
    graph.update_layout({'yaxis': {'categoryorder': 'total ascending'}})

    # Hot and cold: biggest gap between the last 5 games and the season average
    regulars = summary[summary['GP'] >= 5]
    columns = ['Player', 'Team', 'Pos', 'Status', 'FPPG', 'Last 5', 'Trend']
    hot = regulars.sort_values('Trend', ascending=False).head(10)[columns]
    cold = regulars.sort_values('Trend').head(10)[columns]

    return html.Div([
        html.H2(f'Total: {total} {metric}'),
        side_by_side(make_table(lineup), dcc.Graph(figure=graph)),
        side_by_side([html.H3('Hot - trending up (last 5 vs season)'), make_table(hot)],
                     [html.H3('Cold - trending down'), make_table(cold)]),
    ])


@app.callback(
    Output('my-team-output', 'children'),
    Input('my-team-dd', 'value'),
    Input('my-team-metric', 'value'),
    Input('scoring', 'data'),
    Input('status-text', 'children'))
def update_my_team(my_ids, metric, scoring, status):
    if not my_ids:
        return html.H3('Add your players above to see your best lineup and pickup ideas.')

    summary = get_summary(scoring)
    mine = summary[summary['player_id'].isin(my_ids)]
    lineup, bench = fantasy.best_lineup(mine, metric)
    total = round(lineup[metric].sum(), 1)
    upgrades = fantasy.upgrade_targets(summary, my_ids, metric)
    hurt = mine[mine['Status'] != 'Healthy']

    graph = px.bar(mine, x=metric, y='Player', color='Pos', orientation='h',
                   title=f'My players by {metric}', color_discrete_map=POS_COLORS)
    graph.update_layout({'yaxis': {'categoryorder': 'total ascending'}})

    return html.Div([
        html.H2(f'Best starting lineup: {total} {metric}'),
        html.Ul([html.Li(f"{p['Player']}: {p['Status']} - {p['injury_note']}", style={'color': '#c8102e'})
                 for i, p in hurt.iterrows()]),
        side_by_side([make_table(lineup), html.H3('Bench'),
                      make_table(bench[['Player', 'Team', 'Pos', 'Status', metric]])],
                     dcc.Graph(figure=graph)),
        html.H3('Pickup ideas (players who would beat someone on your roster)'),
        make_table(upgrades),
    ])

if __name__ == '__main__':
    print('Open http://127.0.0.1:8050 in your browser. Press Control + C to stop.')
    app.run(debug=False)
