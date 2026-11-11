"""Fetch completed NBA box scores and save portable, dated API snapshots.

ESPN's public website JSON endpoints are undocumented. Keep network access
separate from analysis so a saved snapshot can support a reliable class demo.
"""

from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date, datetime, timedelta, timezone
import json
import math
from pathlib import Path
import time

import pandas as pd
import requests

API_BASE = "https://site.api.espn.com/apis/site/v2/sports/basketball/nba"
COLUMNS = [
    "game_id", "date", "player_id", "player_name", "team", "position",
    "minutes", "pts", "reb", "ast", "stl", "blk", "tov", "fg3m",
]
NUMERIC_COLUMNS = COLUMNS[6:]
STAT_KEYS = {
    "pts": "points", "reb": "rebounds", "ast": "assists",
    "stl": "steals", "blk": "blocks", "tov": "turnovers",
}


class DataSourceError(RuntimeError):
    """A readable error that can be shown in the dashboard or command line."""


def _get_json(endpoint, params):
    """Retry a transient HTTP failure once; never wait indefinitely."""
    for attempt in range(2):
        try:
            response = requests.get(
                f"{API_BASE}/{endpoint}", params=params, timeout=(5, 15),
                headers={"User-Agent": "MGS627-FantasyDashboard/1.0"},
            )
            response.raise_for_status()
            payload = response.json()
            if not isinstance(payload, dict):
                raise ValueError("Expected a JSON object")
            return payload
        except (requests.RequestException, ValueError) as exc:
            if attempt == 1:
                raise DataSourceError(f"Could not read ESPN {endpoint}: {exc}") from exc
            time.sleep(0.5)


def _minutes(value):
    """Accept both ESPN's whole minutes and minutes:seconds formats."""
    text = str(value)
    if ":" in text:
        minutes, seconds = text.split(":", 1)
        return float(minutes) + float(seconds) / 60
    return float(text)


def parse_boxscore(payload, game_id, game_date):
    """Turn a final game's nested JSON into one row per player appearance.

    Match keys by name rather than assuming ESPN keeps a fixed column order.
    DNPs and incomplete stat lines are excluded instead of inventing zeroes.
    Return the exclusion count so missing data remains visible.
    """
    teams = payload.get("boxscore", {}).get("players")
    if not isinstance(teams, list) or not teams:
        raise DataSourceError(f"Game {game_id} has no player box score")
    rows, excluded = [], 0
    for team in teams:
        abbreviation = team.get("team", {}).get("abbreviation", "Unknown")
        for group in team.get("statistics", []):
            keys = group.get("keys", [])
            required = {"minutes", *STAT_KEYS.values()}
            if not required.issubset(keys):
                raise DataSourceError(f"Game {game_id}: ESPN stat columns changed")
            for entry in group.get("athletes", []):
                if entry.get("didNotPlay"):
                    continue
                stats = dict(zip(keys, entry.get("stats", [])))
                athlete = entry.get("athlete", {})
                try:
                    minutes = _minutes(stats["minutes"])
                    if minutes <= 0:
                        continue
                    record = {
                        "game_id": str(game_id), "date": game_date,
                        "player_id": str(athlete["id"]),
                        "player_name": athlete["displayName"],
                        "team": abbreviation,
                        "position": athlete.get("position", {}).get("abbreviation", "Unknown"),
                        "minutes": minutes,
                        **{short: float(stats[key]) for short, key in STAT_KEYS.items()},
                        "fg3m": float(str(stats.get(
                            "threePointFieldGoalsMade-threePointFieldGoalsAttempted", "0-0"
                        )).split("-")[0]),
                    }
                    if not all(math.isfinite(record[key]) and record[key] >= 0
                               for key in NUMERIC_COLUMNS):
                        raise ValueError("Invalid stat value")
                    rows.append(record)
                except (KeyError, TypeError, ValueError):
                    excluded += 1
    if not rows:
        raise DataSourceError(f"Game {game_id} has no usable player appearances")
    return rows, excluded


def fetch_game_logs(start_date, end_date):
    """Automate download -> normalize -> deduplicate for up to 31 days.

    This is the repeatable custom function called by both the refresh button
    and refresh_data.py. Four workers keep requests bounded. Partial failures
    are returned as metadata; callers must display those coverage warnings.
    """
    start = date.fromisoformat(str(start_date))
    end = date.fromisoformat(str(end_date))
    if not 0 <= (end - start).days <= 30:
        raise ValueError("Choose an inclusive date range of 1 to 31 days.")
    days = [start + timedelta(days=n) for n in range((end - start).days + 1)]
    games, failed_dates, failed_games, rows = {}, [], [], []
    excluded = 0
    with ThreadPoolExecutor(max_workers=4) as pool:
        futures = {
            pool.submit(_get_json, "scoreboard", {"dates": day.strftime("%Y%m%d")}): day
            for day in days
        }
        for future in as_completed(futures):
            day = futures[future]
            try:
                payload = future.result()
                if not isinstance(payload.get("events"), list):
                    raise DataSourceError("ESPN scoreboard structure changed")
                for event in payload["events"]:
                    if event.get("status", {}).get("type", {}).get("completed"):
                        games[str(event["id"])] = day.isoformat()
            except (DataSourceError, KeyError, TypeError):
                failed_dates.append(day.isoformat())

        futures = {pool.submit(_get_json, "summary", {"event": game}): game for game in games}
        for future in as_completed(futures):
            game = futures[future]
            try:
                records, count = parse_boxscore(future.result(), game, games[game])
                rows.extend(records)
                excluded += count
            except (DataSourceError, KeyError, TypeError, ValueError):
                failed_games.append(game)
    if not rows:
        detail = "API requests failed." if failed_dates or failed_games else "No completed games found."
        raise DataSourceError(f"{detail} Try an NBA game week or use the saved sample.")
    logs = pd.DataFrame(rows, columns=COLUMNS).drop_duplicates(["game_id", "player_id"])
    logs = logs.sort_values(["date", "game_id", "player_id"]).reset_index(drop=True)
    metadata = {
        "schema_version": 1,
        "source": "ESPN public NBA JSON API (unofficial)",
        "api_base": API_BASE,
        "start_date": start.isoformat(), "end_date": end.isoformat(),
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        "games_found": len(games), "games_loaded": int(logs["game_id"].nunique()),
        "failed_dates": sorted(failed_dates), "failed_games": sorted(failed_games),
        "excluded_stat_lines": excluded,
        "date_convention": "ESPN scoreboard day (US Eastern NBA schedule)",
    }
    return logs, metadata


def snapshot_json(logs, metadata):
    """One format for CLI files, dashboard downloads, and uploads."""
    return json.dumps({"metadata": metadata, "records": logs[COLUMNS].to_dict("records")},
                      indent=2, allow_nan=False)


def save_snapshot(logs, metadata, path):
    """Save only when the full JSON is serializable; keep paths portable."""
    content = snapshot_json(logs, metadata)
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def load_snapshot(source):
    """Validate a saved file or uploaded file before analysis."""
    try:
        if isinstance(source, (str, Path)):
            payload = json.loads(Path(source).read_text(encoding="utf-8"))
        else:
            payload = json.load(source)
        metadata = payload["metadata"]
        if metadata.get("schema_version") != 1:
            raise ValueError("Unsupported snapshot schema")
        start = date.fromisoformat(metadata["start_date"])
        end = date.fromisoformat(metadata["end_date"])
        if start > end:
            raise ValueError("Snapshot dates are reversed")
        logs = pd.DataFrame(payload["records"])
        if logs.empty or not set(COLUMNS).issubset(logs.columns):
            raise ValueError("Snapshot needs nonempty player game records")
        logs = logs[COLUMNS].copy()
        for column in NUMERIC_COLUMNS:
            logs[column] = pd.to_numeric(logs[column], errors="raise")
            if not logs[column].map(lambda value: pd.notna(value) and math.isfinite(value) and value >= 0).all():
                raise ValueError(f"Invalid values in {column}")
        for column in COLUMNS[:6]:
            if logs[column].isna().any() or logs[column].astype(str).str.strip().eq("").any():
                raise ValueError(f"Missing values in {column}")
            logs[column] = logs[column].astype(str)
        dates = pd.to_datetime(logs["date"], format="%Y-%m-%d", errors="raise").dt.date
        if ((dates < start) | (dates > end)).any():
            raise ValueError("Records fall outside the snapshot date range")
        if logs.duplicated(["game_id", "player_id"]).any():
            raise ValueError("Duplicate player/game records")
        if logs["minutes"].le(0).any():
            raise ValueError("Snapshot contains zero-minute appearances")
        # Recompute loaded count instead of trusting an uploaded claim.
        metadata["games_loaded"] = int(logs["game_id"].nunique())
        return logs.sort_values(["date", "game_id", "player_id"]), metadata
    except (OSError, KeyError, TypeError, ValueError, AttributeError) as exc:
        raise DataSourceError(f"Cannot load snapshot: {exc}") from exc
