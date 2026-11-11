"""Automate a dated API export: py refresh_data.py --start ... --end ..."""

import argparse
from datetime import date, timedelta
from pathlib import Path

from data_source import DataSourceError, fetch_game_logs, save_snapshot


def main():
    yesterday = date.today() - timedelta(days=1)
    parser = argparse.ArgumentParser(description="Download completed NBA player box scores.")
    parser.add_argument("--start", default=(yesterday - timedelta(days=6)).isoformat())
    parser.add_argument("--end", default=yesterday.isoformat())
    parser.add_argument("--output", type=Path, default=Path(__file__).parent / "data/local_snapshot.json")
    args = parser.parse_args()
    try:
        logs, metadata = fetch_game_logs(args.start, args.end)
        save_snapshot(logs, metadata, args.output)
    except (DataSourceError, ValueError, OSError) as exc:
        parser.exit(1, f"Refresh failed: {exc}\n")
    print(f"Saved {len(logs):,} appearances from {metadata['games_loaded']} games to {args.output}")
    print(f"Window: {metadata['start_date']} through {metadata['end_date']}; fetched {metadata['fetched_at']}")
    if metadata["failed_dates"] or metadata["failed_games"] or metadata["excluded_stat_lines"]:
        print("WARNING: Partial coverage. Review failed_dates, failed_games and excluded_stat_lines in metadata.")


if __name__ == "__main__":
    main()
