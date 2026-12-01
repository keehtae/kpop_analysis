import json
from pathlib import Path
import statistics
import unittest

from essentia_exploratory import five_number_summary_table, make_boxplot, make_histogram


class ExploratoryStatisticsTests(unittest.TestCase):
    def test_small_rates_keep_their_exact_mode_and_report_ties(self):
        rows = [{"rate": value} for value in [0.0021, 0.0021, 0.0032, 0.0032, 0.004]]
        summary = five_number_summary_table(rows, ["rate"])["rate"]
        self.assertEqual(summary["mode"], 0.0021)
        self.assertEqual(summary["mode_count"], 2)
        self.assertEqual(summary["mode_tie_count"], 2)

    def test_unique_values_have_no_mode(self):
        summary = five_number_summary_table([{"rate": 0.0021}, {"rate": 0.0022}], ["rate"])["rate"]
        self.assertIsNone(summary["mode"])
        self.assertEqual(summary["mode_tie_count"], 0)

    def test_distributions_include_outliers_in_mean_and_sample_deviation(self):
        values = [1, 2, 3, 4, 100]
        rows = [{"value": value} for value in values] + [{"value": None}, {"value": float("nan")}]
        for distribution in (make_boxplot(rows, "value"), make_histogram(rows, "value")):
            self.assertEqual(distribution["count"], len(values))
            self.assertAlmostEqual(distribution["mean"], statistics.mean(values))
            self.assertAlmostEqual(distribution["stdev"], statistics.stdev(values))
        self.assertEqual(make_boxplot(rows, "value")["outliers"][0]["value"], 100)

    def test_empty_and_single_observation_deviations_are_undefined(self):
        for builder in (make_boxplot, make_histogram):
            self.assertIsNone(builder([], "value")["mean"])
            self.assertIsNone(builder([], "value")["stdev"])
            self.assertIsNone(builder([{"value": 3}], "value")["stdev"])

    def test_exported_chord_mode_is_an_observed_positive_value(self):
        directory = Path(__file__).resolve().parents[1] / "docs/data"
        source = json.loads((directory / "essentia_and_rankings.json").read_text())
        exported = json.loads((directory / "essentia_exploratory.json").read_text())
        index = source["columns"].index("chords_number_rate")
        values = [row[index] for row in source["rows"] if row[index] is not None]
        summary = exported["summaries"]["chords"]["chords_number_rate"]
        self.assertIn(summary["mode"], values)
        self.assertGreater(summary["mode"], 0)
        self.assertEqual(summary["mode_count"], values.count(summary["mode"]))


if __name__ == "__main__":
    unittest.main()
