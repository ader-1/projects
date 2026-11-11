"""Verify API parsing and portable snapshots using fixtures, never real requests."""

from copy import deepcopy
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import pandas as pd

from data_source import (
    COLUMNS,
    DataSourceError,
    fetch_game_logs,
    load_snapshot,
    parse_boxscore,
    save_snapshot,
    snapshot_json,
)


def boxscore():
    """ESPN-style keys deliberately differ from the normal display order."""
    keys = [
        "points", "minutes", "turnovers", "assists", "blocks", "rebounds",
        "steals", "threePointFieldGoalsMade-threePointFieldGoalsAttempted",
    ]
    return {
        "boxscore": {
            "players": [{
                "team": {"abbreviation": "BOS"},
                "statistics": [{
                    "keys": keys,
                    "athletes": [{
                        "athlete": {
                            "id": "42", "displayName": "Example Player",
                            "position": {"abbreviation": "PG"},
                        },
                        "didNotPlay": False,
                        "stats": ["20", "30:30", "3", "5", "1", "10", "2", "2-6"],
                    }],
                }],
            }],
        },
    }


def valid_snapshot():
    rows, _ = parse_boxscore(boxscore(), "100", "2025-03-10")
    metadata = {
        "schema_version": 1, "start_date": "2025-03-10", "end_date": "2025-03-16",
        "source": "ESPN fixture", "games_loaded": 1,
        "failed_dates": [], "failed_games": [], "excluded_stat_lines": 0,
    }
    return {"metadata": metadata, "records": rows}


class BoxscoreParsingTests(unittest.TestCase):
    def test_named_keys_allow_reordered_stats_and_seconds(self):
        rows, excluded = parse_boxscore(boxscore(), "100", "2025-03-10")
        self.assertEqual(excluded, 0)
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row["game_id"], "100")
        self.assertEqual(row["player_id"], "42")
        self.assertEqual(row["date"], "2025-03-10")
        self.assertEqual(row["team"], "BOS")
        self.assertEqual(row["position"], "PG")
        self.assertEqual(row["minutes"], 30.5)
        self.assertEqual(
            [row[key] for key in ["pts", "reb", "ast", "stl", "blk", "tov", "fg3m"]],
            [20, 10, 5, 2, 1, 3, 2],
        )

    def test_dnp_and_zero_minutes_are_not_appearances(self):
        payload = boxscore()
        entries = payload["boxscore"]["players"][0]["statistics"][0]["athletes"]
        dnp = deepcopy(entries[0])
        dnp.update(didNotPlay=True, stats=[])
        zero_minutes = deepcopy(entries[0])
        zero_minutes["stats"][1] = "0"
        entries.extend([dnp, zero_minutes])
        rows, excluded = parse_boxscore(payload, "100", "2025-03-10")
        self.assertEqual(len(rows), 1)
        self.assertEqual(excluded, 0)

    def test_malformed_and_nonfinite_stat_lines_are_counted(self):
        payload = boxscore()
        entries = payload["boxscore"]["players"][0]["statistics"][0]["athletes"]
        for value in ["--", "NaN", "Infinity", "-2"]:
            invalid = deepcopy(entries[0])
            invalid["stats"][0] = value
            entries.append(invalid)
        truncated = deepcopy(entries[0])
        truncated["stats"] = ["20"]
        entries.append(truncated)
        rows, excluded = parse_boxscore(payload, "100", "2025-03-10")
        self.assertEqual(len(rows), 1)
        self.assertEqual(excluded, 5)

    def test_missing_boxscore_or_changed_stat_schema_raises(self):
        with self.assertRaisesRegex(DataSourceError, "no player box score"):
            parse_boxscore({}, "100", "2025-03-10")
        payload = boxscore()
        payload["boxscore"]["players"][0]["statistics"][0]["keys"].remove("points")
        with self.assertRaisesRegex(DataSourceError, "stat columns changed"):
            parse_boxscore(payload, "100", "2025-03-10")

    def test_all_unusable_appearances_raise_instead_of_empty_success(self):
        payload = boxscore()
        payload["boxscore"]["players"][0]["statistics"][0]["athletes"][0]["didNotPlay"] = True
        with self.assertRaisesRegex(DataSourceError, "no usable player appearances"):
            parse_boxscore(payload, "100", "2025-03-10")


class FetchAutomationTests(unittest.TestCase):
    @patch("data_source._get_json")
    def test_partial_failures_and_duplicate_records_remain_visible(self, get_json):
        payload = boxscore()
        entries = payload["boxscore"]["players"][0]["statistics"][0]["athletes"]
        entries.append(deepcopy(entries[0]))
        invalid = deepcopy(entries[0])
        invalid["stats"][0] = "--"
        entries.append(invalid)

        def respond(endpoint, params):
            if endpoint == "scoreboard":
                if params["dates"] == "20250311":
                    raise DataSourceError("Temporary scoreboard outage")
                game = "100" if params["dates"] == "20250310" else "200"
                completed = {"id": game, "status": {"type": {"completed": True}}}
                scheduled = {"id": "300", "status": {"type": {"completed": False}}}
                return {"events": [completed, deepcopy(completed), scheduled]}
            if params["event"] == "200":
                raise DataSourceError("Temporary summary outage")
            return deepcopy(payload)

        get_json.side_effect = respond
        logs, metadata = fetch_game_logs("2025-03-10", "2025-03-12")
        self.assertEqual(list(logs.columns), COLUMNS)
        self.assertEqual(len(logs), 1)
        self.assertEqual(logs.iloc[0]["game_id"], "100")
        self.assertEqual(metadata["games_found"], 2)
        self.assertEqual(metadata["games_loaded"], 1)
        self.assertEqual(metadata["failed_dates"], ["2025-03-11"])
        self.assertEqual(metadata["failed_games"], ["200"])
        self.assertEqual(metadata["excluded_stat_lines"], 1)
        summaries = [call for call in get_json.call_args_list if call.args[0] == "summary"]
        self.assertEqual(len(summaries), 2)

    @patch("data_source._get_json", return_value={"unexpected": []})
    def test_changed_scoreboard_schema_is_reported_as_failure(self, get_json):
        with self.assertRaisesRegex(DataSourceError, "API requests failed"):
            fetch_game_logs("2025-03-10", "2025-03-10")

    @patch("data_source._get_json", return_value={"events": []})
    def test_inclusive_31_day_window_is_allowed(self, get_json):
        with self.assertRaisesRegex(DataSourceError, "No completed games found"):
            fetch_game_logs("2025-03-01", "2025-03-31")
        self.assertEqual(get_json.call_count, 31)

    @patch("data_source._get_json")
    def test_overlong_and_reversed_ranges_are_rejected_before_network(self, get_json):
        for start, end in [("2025-03-01", "2025-04-01"), ("2025-03-11", "2025-03-10")]:
            with self.subTest(start=start, end=end), self.assertRaises(ValueError):
                fetch_game_logs(start, end)
        get_json.assert_not_called()


class SnapshotValidationTests(unittest.TestCase):
    def test_save_and_load_round_trip_and_recalculate_claimed_count(self):
        payload = valid_snapshot()
        logs = pd.DataFrame(payload["records"])
        payload["metadata"]["games_loaded"] = 999
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "nested" / "snapshot.json"
            save_snapshot(logs, payload["metadata"], path)
            loaded, metadata = load_snapshot(path)
        pd.testing.assert_frame_equal(loaded.reset_index(drop=True), logs[COLUMNS], check_dtype=False)
        self.assertEqual(metadata["games_loaded"], 1)

    def test_uploaded_file_uses_the_same_snapshot_format(self):
        payload = valid_snapshot()
        content = snapshot_json(pd.DataFrame(payload["records"]), payload["metadata"])
        loaded, metadata = load_snapshot(io.StringIO(content))
        self.assertEqual(len(loaded), 1)
        self.assertEqual(metadata["start_date"], "2025-03-10")

    def test_invalid_uploads_are_rejected(self):
        invalid_cases = {}
        for label, column, value in [
            ("NaN", "pts", float("nan")),
            ("infinity", "reb", float("inf")),
            ("negative stat", "ast", -1),
            ("zero minutes", "minutes", 0),
            ("out of range", "date", "2025-03-09"),
            ("invalid date", "date", "not-a-date"),
            ("blank identity", "player_id", "  "),
        ]:
            payload = valid_snapshot()
            payload["records"][0][column] = value
            invalid_cases[label] = payload
        duplicate = valid_snapshot()
        duplicate["records"].append(deepcopy(duplicate["records"][0]))
        invalid_cases["duplicate player/game"] = duplicate
        missing_column = valid_snapshot()
        del missing_column["records"][0]["pts"]
        invalid_cases["missing required column"] = missing_column
        unknown_schema = valid_snapshot()
        unknown_schema["metadata"]["schema_version"] = 99
        invalid_cases["unsupported schema"] = unknown_schema
        reversed_dates = valid_snapshot()
        reversed_dates["metadata"]["end_date"] = "2025-03-01"
        invalid_cases["reversed range"] = reversed_dates
        for label, payload in invalid_cases.items():
            with self.subTest(label=label), self.assertRaises(DataSourceError):
                load_snapshot(io.StringIO(json.dumps(payload)))

    def test_bad_json_and_empty_records_have_readable_errors(self):
        with self.assertRaisesRegex(DataSourceError, "Cannot load snapshot"):
            load_snapshot(io.StringIO("{broken JSON"))
        payload = valid_snapshot()
        payload["records"] = []
        with self.assertRaisesRegex(DataSourceError, "nonempty player game records"):
            load_snapshot(io.StringIO(json.dumps(payload)))

    def test_nonfinite_save_does_not_replace_existing_snapshot(self):
        payload = valid_snapshot()
        logs = pd.DataFrame(payload["records"])
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "snapshot.json"
            save_snapshot(logs, payload["metadata"], path)
            original = path.read_text(encoding="utf-8")
            logs.loc[0, "pts"] = float("nan")
            with self.assertRaises(ValueError):
                save_snapshot(logs, payload["metadata"], path)
            self.assertEqual(path.read_text(encoding="utf-8"), original)


if __name__ == "__main__":
    unittest.main()
