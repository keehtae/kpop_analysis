import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
import polars as pl
from threadpoolctl import threadpool_limits

from clustering.combinations import (
    FEATURES, SEED_MASKS, balanced_plan, guided_plan, ranked_table, run_search,
)
from clustering.kmeans_model import KMeansAnalysis


def score(mask, silhouette, db):
    return dict(model_id=mask, k=3, silhouette=silhouette,
                davies_bouldin=db, counts=[10, 10, 10], next_best_ks=[])


class CombinationTests(unittest.TestCase):
    def test_ranking_uses_both_metrics_and_ranks_before_limiting(self):
        records = pl.DataFrame([
            score(7, .8, .9), score(11, .7, .5), score(13, .6, .6), score(14, .5, .7),
        ])
        table = ranked_table(records, FEATURES, 30, limit=2)
        self.assertEqual(table["model_id"].to_list(), [11, 7])
        self.assertEqual(table["combined_rank"].to_list(), [1, 2])
        self.assertEqual(table["rank_sum"].to_list(), [3., 5.])
        self.assertEqual(table["davies_bouldin_rank"].to_list(), [1., 4.])

    def test_equal_rank_sums_share_first_place(self):
        table = ranked_table(pl.DataFrame([score(7, .8, .9), score(11, .7, .5)]), FEATURES, 30)
        self.assertEqual(table["combined_rank"].to_list(), [1, 1])
        self.assertEqual(table["model_id"].to_list(), [7, 11])

    def test_balanced_and_guided_plans_have_exact_unique_budgets(self):
        plan = balanced_plan()
        self.assertEqual(len(plan), 80_000)
        self.assertEqual(len(set(plan)), 80_000)
        self.assertTrue(set(SEED_MASKS).issubset(plan))
        self.assertTrue(all(3 <= mask.bit_count() <= 27 for mask in plan))
        records = pl.DataFrame([score(mask, i / 1000, 2 - i / 1000)
                                for i, mask in enumerate(plan[:1000])])
        guided = guided_plan(plan, records)
        self.assertEqual(len(guided), 20_000)
        self.assertEqual(len(set(plan + guided)), 100_000)
        retained = records.filter(pl.col("silhouette") >= records["silhouette"].median())["model_id"]
        self.assertTrue(all(mask.bit_count() >= 3 for mask in guided))
        self.assertTrue(all(any((mask ^ parent).bit_count() in (1, 2) for parent in retained)
                            for mask in guided))

    def test_precomputed_scores_preserve_shared_k_selection(self):
        values = np.random.default_rng(42).normal(size=(50, 3))
        analysis = KMeansAnalysis(["a", "b", "c"], k_values=range(3, 6), n_init=2)
        with threadpool_limits(limits=1):
            baseline, expected, k = analysis.evaluate_k(values)
            models, actual, chosen = analysis.evaluate_k(values, baseline=False, precomputed=True)
        self.assertIn(1, baseline)
        self.assertNotIn(1, models)
        self.assertEqual(k, chosen)
        for left, right in zip(expected, actual):
            self.assertAlmostEqual(left["silhouette"], right["silhouette"], places=12)
            self.assertEqual(left["rank_sum"], right["rank_sum"])

    def test_small_broad_search_resumes_and_invalidates_changed_data(self):
        values = np.random.default_rng(42).normal(size=(30, len(FEATURES)))
        with tempfile.TemporaryDirectory() as cache, contextlib.redirect_stderr(io.StringIO()):
            options = dict(broad=True, balanced_count=25, guided_count=8, seed_masks=())
            first = run_search(values, FEATURES, cache, 1, **options)
            checkpoint = next(Path(cache).glob("100k_*/scores.parquet"))
            self.assertEqual(pl.read_parquet(checkpoint).height, 33)
            self.assertTrue(all(sum(row) == 30 for row in first["counts"]))
            # A completed checkpoint must need no fits, even after interruption/restart.
            with patch("clustering.combinations.evaluate_subset", side_effect=AssertionError("unexpected fit")):
                resumed = run_search(values, FEATURES, cache, 1, **options)
            self.assertEqual(first.to_dicts(), resumed.to_dicts())
            # Recover a partially saved guided phase without changing its saved plan.
            pl.read_parquet(checkpoint).head(27).write_parquet(checkpoint)
            recovered = run_search(values, FEATURES, cache, 1, **options)
            self.assertEqual(first.to_dicts(), recovered.to_dicts())
            values[0, 0] += 1
            run_search(values, FEATURES, cache, 1, **options)
            self.assertEqual(len(list(Path(cache).glob("100k_*"))), 2)


if __name__ == "__main__":
    unittest.main()
