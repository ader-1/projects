"""CourtVision: a fantasy basketball decision dashboard for MGS 627.

Run from this directory: python -m streamlit run app.py
The first view uses a real saved API snapshot. Network access only happens
when the user explicitly presses Fetch NBA data.
"""

from datetime import date, timedelta
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

from analytics import DEFAULT_WEIGHTS, calculate_fantasy_points, summarize_kpis, summarize_players
from data_source import DataSourceError, fetch_game_logs, load_snapshot, snapshot_json

ROOT = Path(__file__).resolve().parent
COLORS = ["#54DEC0", "#FFB86B", "#A99CFF", "#6CB6FF", "#F78FB3"]
LABELS = {
    "player_name": "Player", "team": "Team", "position": "Position",
    "games": "Games", "avg_fpts": "Fantasy pts / game", "total_fpts": "Total fantasy pts",
    "avg_minutes": "Minutes / game", "fpts_per_min": "Fantasy pts / minute",
    "std_fpts": "Game variability (SD)", "trend": "Change in pts / game",
    "avg_pts": "PTS / game", "avg_reb": "REB / game", "avg_ast": "AST / game",
    "avg_stl": "STL / game", "avg_blk": "BLK / game", "avg_tov": "TOV / game",
    "recent_fpts": "Recent pts / game", "prior_fpts": "Earlier pts / game",
    "recent_games": "Recent games", "prior_games": "Earlier games",
    "date": "Game date", "fantasy_points": "Fantasy points",
}

st.set_page_config(page_title="CourtVision | Fantasy Basketball", page_icon="🏀", layout="wide")
st.markdown("""
<style>
    .block-container {max-width: 1480px; padding-top: 2rem; padding-bottom: 3rem;}
    h1 {letter-spacing: -0.055em; font-weight: 800 !important;}
    h2, h3 {letter-spacing: -0.025em;}
    [data-testid="stMetric"] {background: #152238; border: 1px solid #293B53;
        border-radius: 12px; padding: 18px; min-height: 140px;}
    [data-testid="stMetricValue"] {color: #54DEC0;}
    [data-testid="stSidebar"] {border-right: 1px solid #293B53;}
    .eyebrow {font-size: .8rem; font-weight: 700; letter-spacing: .17em; color: #54DEC0;}
</style>
""", unsafe_allow_html=True)


@st.cache_data(show_spinner=False)
def saved_sample():
    """The committed snapshot loads once; no web request is made here."""
    return load_snapshot(ROOT / "data/demo_snapshot.json")


@st.cache_data(ttl=900, show_spinner=False)
def cached_api_data(start, end):
    """Avoid downloading the same selected window on every interaction."""
    return fetch_game_logs(start, end)


def chart(figure):
    """Give every interactive figure the same readable visual style."""
    figure.update_layout(
        template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)", font={"color": "#ECF2FA"},
        margin={"l": 10, "r": 15, "t": 25, "b": 15},
        legend_title_text="", colorway=COLORS,
    )
    st.plotly_chart(figure, width="stretch")


def player_table(frame, columns):
    display = frame[columns].rename(columns=LABELS)
    numeric = display.select_dtypes(include="number").columns
    st.dataframe(display.style.format({key: "{:.2f}" for key in numeric if key != "Games"},
                                      na_rep="—"), hide_index=True, width="stretch")


try:
    if "dataset" not in st.session_state:
        st.session_state.dataset = saved_sample()
        st.session_state.dataset_label = "Saved API sample"
except DataSourceError as exc:
    st.error(str(exc))
    st.info("Restore data/demo_snapshot.json or use refresh_data.py to generate it.")
    st.stop()

with st.sidebar:
    st.markdown("### 🏀 CourtVision")
    st.caption("FANTASY BASKETBALL INTELLIGENCE")
    st.divider()
    st.subheader("Data source")
    st.caption("Start with the saved API sample, or download a completed game window.")
    yesterday = date.today() - timedelta(days=1)
    fetch_dates = st.date_input(
        "API date range", value=(yesterday - timedelta(days=6), yesterday),
        max_value=date.today(), help="Inclusive range; maximum 31 days. Only final games are included.",
    )
    if st.button("Fetch NBA data", type="primary", width="stretch"):
        if len(fetch_dates) != 2:
            st.error("Select both a start date and an end date.")
        elif not 0 <= (fetch_dates[1] - fetch_dates[0]).days <= 30:
            st.error("Select 1 to 31 days.")
        else:
            try:
                with st.spinner("Downloading completed games and calculating player logs…"):
                    new_dataset = cached_api_data(*fetch_dates)
                st.session_state.dataset = new_dataset
                st.session_state.dataset_label = "API download"
                st.success("API data loaded.")
            except (DataSourceError, ValueError) as exc:
                st.error(str(exc))
    if st.button("Use saved API sample", width="stretch"):
        st.session_state.dataset = saved_sample()
        st.session_state.dataset_label = "Saved API sample"

    with st.expander("Upload a saved snapshot"):
        upload = st.file_uploader("Snapshot JSON", type=["json"])
        if st.button("Load uploaded snapshot", disabled=upload is None):
            try:
                upload.seek(0)
                st.session_state.dataset = load_snapshot(upload)
                st.session_state.dataset_label = "Uploaded snapshot"
                st.success("Snapshot loaded.")
            except DataSourceError as exc:
                st.error(str(exc))
    with st.expander("Fantasy scoring", expanded=False):
        st.caption("Default NBA points model. Adjust these to match your league.")
        weight_labels = {"pts": "Points", "reb": "Rebounds", "ast": "Assists",
                         "stl": "Steals", "blk": "Blocks", "tov": "Turnovers"}
        weights = {
            stat: st.number_input(weight_labels[stat], min_value=-10.0, max_value=10.0,
                                  value=weight, step=0.1, key=f"weight_{stat}")
            for stat, weight in DEFAULT_WEIGHTS.items()
        }
    st.caption("MGS 627 · Python Business Process Automation")

logs, metadata = st.session_state.dataset
start = date.fromisoformat(metadata["start_date"])
end = date.fromisoformat(metadata["end_date"])
st.markdown('<div class="eyebrow">MGS 627 / FANTASY ANALYTICS</div>', unsafe_allow_html=True)
st.title("See the game. Find your edge.")
st.write("Compare player production, efficiency, and recent form to support fantasy roster decisions.")
st.caption(
    f"{st.session_state.dataset_label}  ·  {start:%b %d, %Y} – {end:%b %d, %Y}  ·  "
    f"{metadata['games_loaded']} completed games  ·  {len(logs):,} player appearances"
)
st.caption(f"Source: {metadata.get('source', 'Saved snapshot')} · Retrieved (UTC): {metadata.get('fetched_at', 'Unknown')}")

fail_dates = metadata.get("failed_dates", [])
fail_games = metadata.get("failed_games", [])
excluded = metadata.get("excluded_stat_lines", 0)
if fail_dates or fail_games or excluded:
    st.warning(f"Partial coverage: {len(fail_dates)} dates failed, {len(fail_games)} games failed, "
               f"{excluded} incomplete player lines excluded. Rankings describe the loaded records only.")
    with st.expander("Coverage details"):
        st.json({"failed_dates": fail_dates, "failed_games": fail_games,
                 "excluded_stat_lines": excluded})

with st.expander("Analysis dates", expanded=False):
    selected_dates = st.date_input("Analyze within the loaded dataset", value=(start, end),
                                   min_value=start, max_value=end, key="analysis_dates_" + start.isoformat() + end.isoformat())
if len(selected_dates) != 2:
    st.info("Select both analysis dates to continue.")
    st.stop()
analysis_start, analysis_end = selected_dates
selected_logs = logs.loc[logs["date"].between(analysis_start.isoformat(), analysis_end.isoformat())]
scored = calculate_fantasy_points(selected_logs, weights)
summary = summarize_players(scored, analysis_start, analysis_end)
if summary.empty:
    st.info("No completed player appearances in these dates. Widen the analysis window.")
    st.stop()

filter_columns = st.columns([2, 2, 1, 1, 2])
with filter_columns[0]:
    teams = st.multiselect("NBA teams", sorted(summary["team"].unique()), placeholder="All teams")
with filter_columns[1]:
    positions = st.multiselect("Positions", sorted(summary["position"].unique()), placeholder="All positions")
with filter_columns[2]:
    minimum_games = st.number_input("Min. games", 1, 31, 2, 1)
with filter_columns[3]:
    minimum_minutes = st.number_input("Min. min/game", 0, 48, 0, 1)
with filter_columns[4]:
    search = st.text_input("Find a player", placeholder="Search by name")

eligible = summary.loc[(summary["games"] >= minimum_games) & (summary["avg_minutes"] >= minimum_minutes)]
if teams:
    eligible = eligible.loc[eligible["team"].isin(teams)]
if positions:
    eligible = eligible.loc[eligible["position"].isin(positions)]
if search:
    eligible = eligible.loc[eligible["player_name"].str.contains(search, case=False, regex=False)]
if eligible.empty:
    st.info("No players match these filters. Lower the minimum games or clear your selections.")
    st.stop()

eligible_logs = scored.loc[scored["player_id"].isin(eligible["player_id"])]
kpis = summarize_kpis(eligible, eligible_logs)
metrics = st.columns(4)
metrics[0].metric("Players in view", f"{kpis['player_count']:,}", help="Players meeting the active filters.")
metrics[1].metric("Pool average / game", f"{kpis['avg_fpts']:.1f}", help="Mean of the eligible players' per-game fantasy averages. Every player has equal weight.")
metrics[2].metric("Leading average / game", f"{kpis['top_fpts']:.1f}", help=kpis["top_player"])
metrics[3].metric("Best single game", f"{kpis['max_game_fpts']:.1f}", help="Maximum fantasy score in one appearance by an eligible player.")
st.caption(f"Leader: {kpis['top_player']} · Metrics cover {kpis['game_count']} distinct games with eligible players "
           f"from {analysis_start:%b %d} to {analysis_end:%b %d, %Y}. FPTS = fantasy points.")

overview, form, comparison, methodology = st.tabs(["Player rankings", "Recent form", "Player comparison", "How it works"])

with overview:
    left, right = st.columns([1.15, 1])
    with left:
        st.subheader("The production leaders")
        st.caption("Top 12 eligible players by average fantasy points per appearance.")
        leaders = eligible.head(12).sort_values("avg_fpts")
        figure = px.bar(leaders, x="avg_fpts", y="player_name", orientation="h",
                        color_discrete_sequence=[COLORS[0]], labels=LABELS,
                        hover_data=["team", "games", "avg_minutes"], text_auto=".1f")
        figure.update_layout(height=440, yaxis_title=None)
        chart(figure)
    with right:
        st.subheader("Minutes into production")
        st.caption("Each point is a player. Larger bubbles mean more observed games.")
        figure = px.scatter(eligible, x="avg_minutes", y="avg_fpts", size="games",
                            color="position", hover_name="player_name", labels=LABELS,
                            hover_data=["team", "games", "fpts_per_min"],
                            color_discrete_sequence=COLORS)
        figure.update_layout(height=440)
        chart(figure)
    st.subheader("Explore the player pool")
    st.caption("Click a column heading to sort. Per-minute output describes the observed role; more minutes are not guaranteed.")
    player_table(eligible, ["player_name", "team", "position", "games", "avg_fpts", "total_fpts",
                            "avg_minutes", "fpts_per_min", "std_fpts", "avg_pts", "avg_reb", "avg_ast"])
    efficient = eligible.sort_values("fpts_per_min", ascending=False).iloc[0]
    st.info(f"Efficiency watch: {efficient['player_name']} produced {efficient['fpts_per_min']:.2f} fantasy "
            f"points per minute across {int(efficient['games'])} games at {efficient['avg_minutes']:.1f} "
            "minutes per game. Review role and sample size before making a roster decision.")

with form:
    midpoint = analysis_start + (analysis_end - analysis_start) // 2
    st.subheader("Who changed pace?")
    if midpoint < analysis_end:
        st.write(f"Earlier: {analysis_start:%b %d}–{midpoint:%b %d}. "
                 f"Recent: {(midpoint + timedelta(days=1)):%b %d}–{analysis_end:%b %d}.")
    else:
        st.write("This one-day window has no later date half to compare.")
    st.caption("Change = recent average minus earlier average. At least two appearances in each half are required. This is descriptive, not a forecast.")
    trends = eligible.dropna(subset=["trend"])
    if trends.empty:
        st.info("No eligible player has two games in each half. Load a longer window or broaden the filters.")
    else:
        largest_changes = trends.loc[trends["trend"].abs().nlargest(12).index].sort_values("trend")
        figure = px.bar(largest_changes, x="trend", y="player_name", orientation="h", color="trend",
                        color_continuous_scale=["#FFB86B", "#293B53", "#54DEC0"],
                        color_continuous_midpoint=0, labels=LABELS,
                        hover_data=["prior_fpts", "recent_fpts", "prior_games", "recent_games"])
        figure.update_layout(height=440, coloraxis_showscale=False, yaxis_title=None)
        chart(figure)
        player_table(trends.sort_values("trend", ascending=False),
                     ["player_name", "team", "prior_games", "recent_games", "prior_fpts", "recent_fpts", "trend"])
    st.caption(f"{len(eligible) - len(trends)} eligible players have insufficient games for a trend. "
               "Blank values are unavailable, not zero change.")

with comparison:
    st.subheader("Make the next roster conversation concrete")
    names = {row.player_id: f"{row.player_name} · {row.team}" for row in eligible.itertuples()}
    chosen = st.multiselect("Compare up to four players", options=list(names), default=list(names)[:2],
                            format_func=names.get, max_selections=4)
    if not chosen:
        st.info("Select at least one player to compare their game logs and averages.")
    else:
        compared = eligible.loc[eligible["player_id"].isin(chosen)]
        compared_logs = eligible_logs.loc[eligible_logs["player_id"].isin(chosen)].sort_values("date")
        figure = px.line(compared_logs, x="date", y="fantasy_points", color="player_name",
                         markers=True, labels=LABELS, color_discrete_sequence=COLORS,
                         hover_data=["team", "minutes", "pts", "reb", "ast"])
        figure.update_layout(height=380)
        chart(figure)
        st.caption("Each marker is a played game. Connecting lines help follow the series; they do not imply output on off days.")
        player_table(compared, ["player_name", "games", "avg_fpts", "std_fpts", "avg_minutes",
                                "avg_pts", "avg_reb", "avg_ast", "avg_stl", "avg_blk", "avg_tov"])
        st.caption("Variability is the sample standard deviation of game fantasy scores. "
                   "Lower values indicate steadier observed scores; one game has no measured variability.")

with methodology:
    st.subheader("From box scores to a repeatable decision")
    st.write("The data function downloads each day's scoreboard, selects completed games, fetches their "
             "player box scores, and creates one clean row per player per game. DNPs and zero-minute "
             "lines are excluded. Players are grouped by their ESPN ID, so a trade does not split their totals.")
    st.code("FPTS = PTS × w_pts + REB × w_reb + AST × w_ast\n"
            "      + STL × w_stl + BLK × w_blk + TOV × w_tov")
    st.write("Active weights: " + " · ".join(f"{key.upper()} {value:g}" for key, value in weights.items()))
    st.write("Per-game KPIs are calculated from actual played appearances. Team and position filters use "
             "the player's latest appearance in the selected window; a traded player's earlier games "
             "remain in that player's average. ESPN positions may be broad G/F/C labels rather than your "
             "fantasy platform's eligibility. Total production also depends on how many games were played.")
    st.write("The pool average is the unweighted mean of player per-game averages. Efficiency is total "
             "fantasy points divided by total minutes. Recent form uses fixed date halves and requires "
             "two games in each. No missing appearance is treated as a zero-point game.")
    st.warning("This public ESPN JSON feed is undocumented and can change. It does not provide your "
               "private fantasy roster, league ownership, salaries, or a complete injury forecast. "
               "These rankings describe the selected games and scoring settings.")
    st.markdown("[ESPN scoreboard API](https://site.api.espn.com/apis/site/v2/sports/basketball/nba/scoreboard) · "
                "[NBA scoring reference](https://www.nba.com/news/nba-unveils-new-official-fantasy-scoring)")
    with st.expander("Snapshot provenance"):
        st.json(metadata)
    st.caption("Project files: data_source.py automates collection; analytics.py calculates KPIs; "
               "refresh_data.py supports repeatable command-line exports. The README maps these to the rubric.")

st.divider()
st.subheader("Take the analysis with you")
download_columns = st.columns(3)
scoring_note = "_".join(f"{stat}{value:g}" for stat, value in weights.items())
file_stem = f"{analysis_start}_{analysis_end}_{scoring_note}"
download_columns[0].download_button(
    "Download filtered rankings CSV", eligible.rename(columns=LABELS).to_csv(index=False).encode("utf-8-sig"),
    file_name=f"rankings_{file_stem}.csv", mime="text/csv", width="stretch",
)
download_columns[1].download_button(
    "Download filtered game logs CSV", eligible_logs.to_csv(index=False).encode("utf-8-sig"),
    file_name=f"game_logs_{file_stem}.csv", mime="text/csv", width="stretch",
)
download_columns[2].download_button(
    "Save full API snapshot JSON", snapshot_json(logs, metadata),
    file_name=f"nba_snapshot_{start}_{end}.json", mime="application/json", width="stretch",
)
st.caption("CSV downloads follow your analysis dates, filters, and scoring. The snapshot preserves the full "
           "loaded dataset and provenance for another session.")
