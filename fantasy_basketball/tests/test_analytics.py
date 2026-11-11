"""Small hand-calculated examples verify the business metrics, without API calls."""

import math
import unittest

import pandas as pd

from analytics import calculate_fantasy_points, summarize_kpis, summarize_players


def appearance(game_id="1", day="2025-03-10", player_id="a", **changes):
    row = {
        "game_id": game_id, "date": day, "player_id": player_id,
        "player_name": "Example Player", "team": "BOS", "position": "PG",
        "minutes": 30.0, "pts": 20.0, "reb": 10.0, "ast": 5.0,
        "stl": 2.0, "blk": 1.0, "tov": 3.0, "fg3m": 2.0,
    }
    row.update(changes)
    return row


class FantasyAnalyticsTests(unittest.TestCase):
    def test_hand_calculated_scoring_and_custom_weights(self):
        logs = pd.DataFrame([appearance()])
        self.assertAlmostEqual(calculate_fantasy_points(logs).iloc[0]["fantasy_points"], 45.5)
        custom = calculate_fantasy_points(logs, {"reb": 2.0})
        self.assertAlmostEqual(custom.iloc[0]["fantasy_points"], 53.5)
        self.assertNotIn("fantasy_points", logs.columns)

    def test_unknown_scoring_stat_is_rejected(self):
        with self.assertRaises(ValueError):
            calculate_fantasy_points(pd.DataFrame([appearance()]), {"pointz": 2})

    def test_trade_combines_player_and_uses_latest_team(self):
        logs = calculate_fantasy_points(pd.DataFrame([
            appearance(game_id="2", day="2025-03-12", team="LAL", pts=30),
            appearance(game_id="1", day="2025-03-10", team="BOS", pts=20),
        ]))
        player = summarize_players(logs).iloc[0]
        self.assertEqual(player["team"], "LAL")
        self.assertEqual(player["games"], 2)
        self.assertAlmostEqual(player["avg_fpts"], 50.5)
        self.assertAlmostEqual(player["total_fpts"], 101.0)
        self.assertAlmostEqual(player["fpts_per_min"], 101.0 / 60)

    def test_trend_compares_means_across_fixed_date_halves(self):
        # Three earlier games and two recent games with equal per-game output
        # must show zero change, although their total points are different.
        days = ["2025-03-10", "2025-03-11", "2025-03-12", "2025-03-14", "2025-03-16"]
        logs = calculate_fantasy_points(pd.DataFrame([
            appearance(game_id=str(index), day=day)
            for index, day in enumerate(days)
        ]))
        player = summarize_players(logs, "2025-03-10", "2025-03-16").iloc[0]
        self.assertEqual(player["prior_games"], 3)
        self.assertEqual(player["recent_games"], 2)
        self.assertAlmostEqual(player["trend"], 0)

    def test_sparse_trend_and_single_game_variability_are_unknown(self):
        logs = calculate_fantasy_points(pd.DataFrame([appearance()]))
        player = summarize_players(logs, "2025-03-10", "2025-03-16").iloc[0]
        self.assertTrue(math.isnan(player["trend"]))
        self.assertTrue(math.isnan(player["std_fpts"]))
        self.assertEqual(player["recent_games"], 0)

    def test_date_filter_and_duplicate_game_do_not_inflate_games(self):
        logs = calculate_fantasy_points(pd.DataFrame([
            appearance(), appearance(),
            appearance(game_id="2", day="2025-03-09", pts=100),
        ]))
        summary = summarize_players(logs, "2025-03-10", "2025-03-16")
        self.assertEqual(summary.iloc[0]["games"], 1)
        self.assertAlmostEqual(summary.iloc[0]["avg_fpts"], 45.5)

    def test_zero_minutes_does_not_create_infinite_efficiency(self):
        logs = calculate_fantasy_points(pd.DataFrame([appearance(minutes=0)]))
        self.assertTrue(math.isnan(summarize_players(logs).iloc[0]["fpts_per_min"]))

    def test_kpi_mean_weights_players_equally(self):
        logs = calculate_fantasy_points(pd.DataFrame([
            appearance(game_id="1", player_id="a", pts=10),
            appearance(game_id="2", player_id="a", pts=10),
            appearance(game_id="3", player_id="b", player_name="Second Player", pts=30),
        ]))
        summary = summarize_players(logs)
        kpis = summarize_kpis(summary, logs)
        self.assertEqual(kpis["player_count"], 2)
        self.assertEqual(kpis["game_count"], 3)
        self.assertAlmostEqual(kpis["avg_fpts"], (35.5 + 55.5) / 2)
        self.assertEqual(kpis["top_player"], "Second Player")
        filtered = summarize_kpis(summary.loc[summary["player_id"] == "a"], logs)
        self.assertEqual(filtered["game_count"], 2)

    def test_empty_inputs_return_usable_schemas(self):
        logs = calculate_fantasy_points(pd.DataFrame())
        summary = summarize_players(logs)
        self.assertIn("fantasy_points", logs.columns)
        self.assertIn("avg_fpts", summary.columns)
        self.assertEqual(summarize_kpis(summary, logs)["player_count"], 0)

    def test_inverted_date_range_is_rejected(self):
        logs = calculate_fantasy_points(pd.DataFrame([appearance()]))
        with self.assertRaises(ValueError):
            summarize_players(logs, "2025-03-16", "2025-03-10")


if __name__ == "__main__":
    unittest.main()
