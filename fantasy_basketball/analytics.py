"""Repeatable fantasy scoring and player summaries, independent of the dashboard."""

from __future__ import annotations

from collections.abc import Mapping

import pandas as pd


# These are the NBA's published fantasy scoring weights. A league can customize
# them in the dashboard; changing a weight recalculates every player equally.
DEFAULT_WEIGHTS = {
    "pts": 1.0,
    "reb": 1.2,
    "ast": 1.5,
    "stl": 3.0,
    "blk": 3.0,
    "tov": -1.0,
}

SUMMARY_COLUMNS = [
    "player_id", "player_name", "team", "position", "games", "avg_fpts",
    "total_fpts", "avg_minutes", "fpts_per_min", "std_fpts", "avg_pts",
    "avg_reb", "avg_ast", "avg_stl", "avg_blk", "avg_tov", "recent_fpts",
    "prior_fpts", "trend", "recent_games", "prior_games",
]


def calculate_fantasy_points(
    logs: pd.DataFrame, weights: Mapping[str, float] | None = None
) -> pd.DataFrame:
    """Return a copy of the game logs with a weighted fantasy_points column.

    For example, 20 PTS + 10 REB + 5 AST + 2 STL + 1 BLK - 3 TOV
    produces 45.5 fantasy points with the default weights. Partial custom
    weight dictionaries override the defaults; unknown statistics are rejected.
    """
    scoring = DEFAULT_WEIGHTS.copy()
    if weights is not None:
        unknown = set(weights) - set(scoring)
        if unknown:
            raise ValueError(f"Unknown scoring statistics: {', '.join(sorted(unknown))}")
        scoring.update(weights)

    result = logs.copy()
    if result.empty:
        result["fantasy_points"] = pd.Series(dtype=float)
        return result

    missing = set(scoring) - set(result.columns)
    if missing:
        raise ValueError(f"Game logs are missing statistics: {', '.join(sorted(missing))}")
    result["fantasy_points"] = sum(
        pd.to_numeric(result[stat], errors="raise") * float(weight)
        for stat, weight in scoring.items()
    )
    return result


def summarize_players(
    scored_logs: pd.DataFrame, start_date=None, end_date=None
) -> pd.DataFrame:
    """Aggregate appearances into player KPIs and a date-based performance trend.

    Games outside the inclusive selected dates are excluded. Each player/game
    appears once, even if an API response was repeated. Players are joined by
    player_id so a trade does not split their statistics. Team, position, and
    display name reflect the player's latest appearance in this window.

    The earlier half includes the midpoint date; the recent half starts on the
    following day. Trend is recent mean minus earlier mean, and is available
    only with at least two appearances in EACH half. std_fpts is the sample
    standard deviation (ddof=1), so one appearance has no measured variability.
    """
    if scored_logs.empty:
        return pd.DataFrame(columns=SUMMARY_COLUMNS)

    logs = scored_logs.copy()
    logs["date"] = pd.to_datetime(logs["date"]).dt.normalize()
    start = pd.Timestamp(start_date).normalize() if start_date is not None else logs["date"].min()
    end = pd.Timestamp(end_date).normalize() if end_date is not None else logs["date"].max()
    if start > end:
        raise ValueError("The start date must be on or before the end date.")
    logs = logs.loc[logs["date"].between(start, end)]
    logs = logs.drop_duplicates(["player_id", "game_id"], keep="last")
    if logs.empty:
        return pd.DataFrame(columns=SUMMARY_COLUMNS)

    logs = logs.sort_values(["date", "game_id"])
    grouped = logs.groupby("player_id", sort=False)
    summary = grouped.agg(
        player_name=("player_name", "last"),
        team=("team", "last"),
        position=("position", "last"),
        games=("game_id", "nunique"),
        avg_fpts=("fantasy_points", "mean"),
        total_fpts=("fantasy_points", "sum"),
        avg_minutes=("minutes", "mean"),
        total_minutes=("minutes", "sum"),
        std_fpts=("fantasy_points", "std"),
        avg_pts=("pts", "mean"),
        avg_reb=("reb", "mean"),
        avg_ast=("ast", "mean"),
        avg_stl=("stl", "mean"),
        avg_blk=("blk", "mean"),
        avg_tov=("tov", "mean"),
    )
    # A zero-minute row cannot provide a meaningful points-per-minute ratio.
    summary["fpts_per_min"] = summary["total_fpts"] / summary["total_minutes"].where(
        summary["total_minutes"] > 0
    )

    midpoint = start + (end - start) // 2
    for prefix, mask in (
        ("prior", logs["date"] <= midpoint),
        ("recent", logs["date"] > midpoint),
    ):
        period = logs.loc[mask].groupby("player_id")["fantasy_points"]
        summary[f"{prefix}_fpts"] = period.mean()
        summary[f"{prefix}_games"] = period.count().reindex(summary.index, fill_value=0).astype(int)

    enough_games = (summary["recent_games"] >= 2) & (summary["prior_games"] >= 2)
    summary["trend"] = (summary["recent_fpts"] - summary["prior_fpts"]).where(enough_games)
    summary = summary.reset_index()
    return summary[SUMMARY_COLUMNS].sort_values(
        ["avg_fpts", "games", "player_name"], ascending=[False, False, True]
    ).reset_index(drop=True)


def summarize_kpis(summary: pd.DataFrame, scored_logs: pd.DataFrame) -> dict:
    """Summarize the eligible player pool; avg_fpts gives each player equal weight.

    Only appearances belonging to players present in summary contribute to
    game_count and max_game_fpts. Pass the same date-filtered logs used to
    produce the player summary.
    """
    if summary.empty:
        return {
            "player_count": 0, "game_count": 0, "avg_fpts": 0.0,
            "top_player": "—", "top_fpts": 0.0, "max_game_fpts": 0.0,
        }

    eligible_logs = scored_logs.loc[scored_logs["player_id"].isin(summary["player_id"])]
    leader = summary.loc[summary["avg_fpts"].idxmax()]
    return {
        "player_count": int(len(summary)),
        "game_count": int(eligible_logs["game_id"].nunique()),
        "avg_fpts": float(summary["avg_fpts"].mean()),
        "top_player": str(leader["player_name"]),
        "top_fpts": float(leader["avg_fpts"]),
        "max_game_fpts": float(eligible_logs["fantasy_points"].max()) if not eligible_logs.empty else 0.0,
    }
