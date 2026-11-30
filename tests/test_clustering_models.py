import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from clustering.models import FEATURE, build_clustering_data


class SingleModelTests(unittest.TestCase):
    def test_single_feature_build_preserves_rankings_and_removes_old_models(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            source, output = directory / "gold.json", directory / "clustering"
            output.mkdir()
            rows = [[f"Song {i}", "Artist", "Album", float(i)] for i in range(30)]
            rows.append(["Outlier", "Artist", "Album", 1000.])
            source.write_text(json.dumps(dict(table="gold.essentia_and_rankings",
                                             columns=["song", "artist", "album", FEATURE], rows=rows)))
            for name in ("model_2.json", "model_3.json"):
                (output / name).write_text("old")
            ranking = output / "combinations_100k.json"
            ranking.write_text("saved ranking")
            with patch("clustering.models.SETTINGS", dict(k_values=range(2, 5), n_init=2)), \
                    patch("clustering.combinations.run_search", side_effect=AssertionError("Search reran")):
                manifest = build_clustering_data(source, output)
            self.assertEqual(len(manifest["models"]), 1)
            report = json.loads((output / "model_1.json").read_text())
            self.assertEqual(report["features"], [FEATURE])
            self.assertEqual(report["name"], FEATURE.replace("_", " ").title())
            self.assertEqual(manifest["models"][0]["name"], report["name"])
            self.assertEqual(manifest["models"][0]["features"], report["features"])
            self.assertEqual(report["runs"]["all"]["songs"], 31)
            self.assertEqual(report["runs"]["without_outliers"]["songs"], 30)
            self.assertEqual(ranking.read_text(), "saved ranking")
            self.assertFalse((output / "model_2.json").exists())
            self.assertFalse((output / "model_3.json").exists())
            for result in report["runs"].values():
                self.assertEqual(sum(row["size"] for row in result["cluster_summary"]), result["songs"])
                self.assertTrue(all(len(row) == 1 for row in result["points"]["original"]))


if __name__ == "__main__":
    unittest.main()
