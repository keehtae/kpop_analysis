import tempfile
import unittest
from pathlib import Path

import yaml

from pipeline.joined import apply_recording_mappings, build_tables, chart_key, deduplicate_joined


class RecordingMappingTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.path = Path(self.directory.name) / "rules.yml"
        self.mapping = {
            "chart": {"song": "Butter", "artist": "방탄소년단",
                      "albums": ["Butter", "Butter / Permission to Dance"]},
            "preferred_chart_album": "Butter",
            "recording": {"path": "Compilations/Proof/1-18 Butter.m4a", "song": "Butter",
                          "artist": "BTS", "album": "Proof"},
        }
        self.chart = [{"song": "Butter", "artist": "방탄소년단", "album": album,
                       "scores": scores, "conflicts": {}}
                      for album, scores in [("Butter", {"21_29": 25, "21_28": 30}),
                                            ("Butter / Permission to Dance", {"21_29": 2, "21_30": 3})]]
        self.summary = [{"song": "Butter", "artist": "Compilations", "album": "Proof",
                         "file_path": "/music/Compilations/Proof/1-18 Butter.m4a",
                         "status": "success", "danceability": 1.23}]

    def write(self, mappings):
        self.path.write_text(yaml.safe_dump({"recording_mappings": mappings}, allow_unicode=True))

    def test_shared_recording_merges_weeks_and_uses_preferred_album_scores(self):
        self.write([self.mapping])
        accepted, review, unavailable = {}, {}, [0, 1]
        count, decisions = apply_recording_mappings(
            self.chart, self.summary, accepted, review, unavailable, self.path)
        self.assertEqual(count, 2)
        self.assertEqual(unavailable, [])
        self.assertEqual(self.summary[0]["artist"], "BTS")
        self.assertEqual(self.summary[0]["danceability"], 1.23)
        headers = list(self.summary[0])
        tables = build_tables(self.chart, ["21_28", "21_29", "21_30"], headers,
                              self.summary, accepted, review, unavailable)
        tables, removed = deduplicate_joined(
            tables, {chart_key(r, "chart_") for r in decisions if r["preferred_chart_identity"]})
        self.assertEqual(removed, 1)
        self.assertEqual(tables[0][2][0][-3:], [30, 25, 3])
        self.assertTrue(any("2 -> 25" in str(r[-1]) for r in tables[-1][2]))

    def test_mapping_cannot_reintroduce_a_song_filtered_out_of_silver(self):
        self.write([self.mapping])
        accepted, review, unavailable = {}, {}, []
        self.assertEqual(apply_recording_mappings(
            [], self.summary, accepted, review, unavailable, self.path), (0, []))
        self.assertEqual(accepted, {})
        self.assertEqual(self.summary[0]["artist"], "Compilations")

    def test_missing_or_ambiguous_recording_is_an_error(self):
        self.write([self.mapping])
        for rows in [[], self.summary * 2]:
            with self.subTest(rows=len(rows)), self.assertRaisesRegex(ValueError, "exactly one"):
                apply_recording_mappings(self.chart, rows, {}, {}, [0, 1], self.path)

    def test_different_songs_cannot_share_a_recording(self):
        other = {"chart": {"song": "Another Song", "artist": "방탄소년단", "albums": ["Other"]},
                 "recording": dict(self.mapping["recording"])}
        self.write([self.mapping, other])
        self.chart.append({"song": "Another Song", "artist": "방탄소년단", "album": "Other",
                           "scores": {}, "conflicts": {}})
        with self.assertRaisesRegex(ValueError, "different songs/artists"):
            apply_recording_mappings(self.chart, self.summary, {}, {}, [0, 1, 2], self.path)


if __name__ == "__main__":
    unittest.main()
