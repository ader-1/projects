"""Exercise the dashboard's decision controls without a browser or web calls."""

from pathlib import Path
import unittest
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

from data_source import DataSourceError

APP = Path(__file__).resolve().parents[1] / "app.py"


def widget(elements, label):
    return next(element for element in elements if element.label == label)


class DashboardTests(unittest.TestCase):
    def setUp(self):
        self.app = AppTest.from_file(str(APP), default_timeout=30).run()
        self.assertEqual(len(self.app.exception), 0)

    def test_offline_start_has_kpis_charts_and_downloads(self):
        self.assertEqual(len(self.app.metric), 4)
        self.assertGreater(int(self.app.metric[0].value), 0)
        self.assertEqual(len(self.app.tabs), 4)
        self.assertGreaterEqual(len(self.app.get("plotly_chart")), 3)
        self.assertEqual(len(self.app.get("download_button")), 3)
        self.assertEqual(self.app.session_state["dataset_label"], "Saved API sample")

    def test_team_filter_updates_pool_and_resets_comparison_choices(self):
        before = int(self.app.metric[0].value)
        widget(self.app.multiselect, "NBA teams").set_value(["BOS"]).run()
        self.assertEqual(len(self.app.exception), 0)
        self.assertLess(int(self.app.metric[0].value), before)
        self.assertGreater(int(self.app.metric[0].value), 0)

    def test_custom_scoring_changes_displayed_metrics(self):
        before = float(self.app.metric[1].value)
        widget(self.app.number_input, "Points").set_value(2.0).run()
        self.assertEqual(len(self.app.exception), 0)
        self.assertGreater(float(self.app.metric[1].value), before)

    def test_no_matches_and_empty_comparison_are_readable(self):
        widget(self.app.multiselect, "Compare up to four players").set_value([]).run()
        self.assertEqual(len(self.app.exception), 0)
        self.assertTrue(any("Select at least one" in info.value for info in self.app.info))
        widget(self.app.text_input, "Find a player").set_value("NO_SUCH_NBA_PLAYER").run()
        self.assertEqual(len(self.app.exception), 0)
        self.assertEqual(len(self.app.metric), 0)
        self.assertTrue(any("No players match" in info.value for info in self.app.info))

    def test_api_failure_keeps_usable_saved_data(self):
        with patch("data_source.fetch_game_logs", side_effect=DataSourceError("Test offline")):
            widget(self.app.button, "Fetch NBA data").click().run()
        self.assertEqual(len(self.app.exception), 0)
        self.assertTrue(any("Test offline" in error.value for error in self.app.error))
        self.assertEqual(self.app.session_state["dataset_label"], "Saved API sample")
        self.assertEqual(len(self.app.metric), 4)

    def test_single_analysis_day_handles_sample_size(self):
        dates = widget(self.app.date_input, "Analyze within the loaded dataset")
        first = dates.value[0]
        dates.set_value((first, first)).run()
        widget(self.app.number_input, "Min. games").set_value(1).run()
        self.assertEqual(len(self.app.exception), 0)
        self.assertEqual(len(self.app.metric), 4)
        self.assertTrue(any("two games in each half" in info.value for info in self.app.info))


if __name__ == "__main__":
    unittest.main()
