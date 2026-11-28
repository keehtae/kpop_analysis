"""Print the top 20 Gold feature subsets for two deterministic K-means searches.

Test all 63 spectral subsets and 100,000 broad subsets: 80,000 balanced across
subset sizes, then 20,000 guided. Guided search toggles one/two features
(add/remove/swap) in the top 1,000 retained balanced subsets, then samples
20,000 untested neighbors with at least three features (seed=43).
Standardize once; test K=2–10 for spectral subsets and K=3–8 for broad subsets.
Choose K by silhouette/DB rank sum, retain the broad search's upper silhouette
half, then rank subsets the same way. Rank 1 is best; ties share a rank.
Checkpoints resume locally; --save writes the two website ranking snapshots.
"""

import argparse
import hashlib
from itertools import combinations
import json
from math import comb
import os
from pathlib import Path
import sys

from importlib.metadata import version
from joblib import Parallel, delayed, parallel_config
import numpy as np
import polars as pl
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits

from clustering.kmeans_model import KMeansAnalysis
from clustering.models import ROOT, SETTINGS


FEATURES = (
    "duration_sec", "beats_count", "tempo_bpm", "onset_rate", "danceability",
    "loudness_ebu128_integrated", "loudness_ebu128_loudness_range",
    "spectral_centroid_mean", "spectral_centroid_stdev", "spectral_flux_mean",
    "spectral_flux_stdev", "spectral_rolloff_mean", "spectral_rolloff_stdev",
    "dissonance_mean", *(f"mfcc_mean_{i}" for i in range(1, 14)),
)
SPECTRAL = tuple(feature for feature in FEATURES if feature.startswith("spectral_"))
SEARCH_SETTINGS = {**SETTINGS, "k_values": list(range(3, 9))}
SPECTRAL_SETTINGS = {**SETTINGS, "k_values": list(SETTINGS["k_values"])}
SEED_MASKS = (328, 800, 2180, 2184, 2192, 2240, 2432, 3200, 4168, 4356,
              4416, 4480, 5376, 6272, 6400, 6528, 8576, 8960, 10368, 12416)


def load_data(input_path, database=None):
    """Read public Gold JSON or live Gold, without changing or deduplicating rows."""
    if database is None:
        source = json.loads(Path(input_path).read_text(encoding="utf-8"))
        if source.get("table") != "gold.essentia_and_rankings":
            raise ValueError("Input must be the public gold.essentia_and_rankings export.")
        indexes = [source["columns"].index(feature) for feature in FEATURES]
        values = [[row[index] for index in indexes] for row in source["rows"]]
    else:
        import duckdb

        with duckdb.connect(str(database), read_only=True) as connection:
            projection = ", ".join(f'"{feature}"' for feature in FEATURES)
            values = connection.execute(
                f"SELECT {projection} FROM gold.essentia_and_rankings ORDER BY artist, album, song"
            ).fetchall()
    data = np.asarray(values, dtype=float)
    print(f"Gold: {len(data):,} songs loaded.", file=sys.stderr, flush=True)
    return data


def prepare_data(data, features, settings):
    values = data[:, [FEATURES.index(feature) for feature in features]]
    keep = np.isfinite(values).all(axis=1)
    if keep.sum() <= max(settings["k_values"]) or np.any(values[keep].std(axis=0) == 0):
        raise ValueError(f"Need more than {max(settings['k_values'])} complete songs and nonconstant features.")
    print(f"{len(features)} features: {keep.sum():,} songs used; {(~keep).sum()} incomplete rows excluded.",
          file=sys.stderr, flush=True)
    return StandardScaler().fit_transform(values[keep])


def feature_indexes(mask, size):
    return tuple(index for index in range(size) if mask & (1 << index))


def evaluate_subset(mask, features, scaled, settings):
    indexes = feature_indexes(mask, len(features))
    analysis = KMeansAnalysis([features[index] for index in indexes], **settings)
    models, scores, _ = analysis.evaluate_k(
        np.ascontiguousarray(scaled[:, indexes]), baseline=False, precomputed=True)
    scores.sort(key=lambda row: (row["rank_sum"], row["k"]))
    best = [{key: row[key] for key in ("k", "silhouette", "davies_bouldin")} | {
        "counts": np.bincount(models[row["k"]].labels_, minlength=row["k"]).tolist()
    } for row in scores[:3]]
    return dict(model_id=mask, **best[0], next_best_ks=best[1:])


def ranked_table(records, features, n_songs, limit=20):
    """Rank before taking the top 20; preserve metric ranks and their raw sum."""
    return (records.with_columns(
        pl.col("silhouette").rank(descending=True).alias("silhouette_rank"),
        pl.col("davies_bouldin").rank().alias("davies_bouldin_rank"))
        .with_columns((pl.col("silhouette_rank") + pl.col("davies_bouldin_rank")).alias("rank_sum"))
        .with_columns(pl.col("rank_sum").rank(method="min").alias("combined_rank"))
        .sort("rank_sum", "model_id").head(limit)
        .with_columns(
            pl.col("model_id").map_elements(
                lambda mask: [features[i] for i in feature_indexes(mask, len(features))],
                return_dtype=pl.List(pl.String)).alias("features"),
            pl.lit(n_songs).alias("n_songs"))
        .select("combined_rank", "model_id", "features", "n_songs", "k", "silhouette",
                "davies_bouldin", "silhouette_rank", "davies_bouldin_rank", "rank_sum",
                "counts", "next_best_ks"))


def upper_half(records):
    return records.filter(pl.col("silhouette") >= records["silhouette"].median())


def balanced_plan(count=80_000, seed_masks=SEED_MASKS):
    """Sample unique subsets evenly across sizes 3–27, including notebook seeds."""
    rng = np.random.default_rng(SETTINGS["seed"])
    quotas = {size: 0 for size in range(3, len(FEATURES) + 1)}
    for _ in range(count):
        size = min((size for size in quotas if quotas[size] < comb(len(FEATURES), size)),
                   key=lambda size: (quotas[size], size))
        quotas[size] += 1
    masks = []
    for size, quota in quotas.items():
        chosen = {mask for mask in seed_masks if mask.bit_count() == size}
        if len(chosen) > quota:
            raise ValueError("Balanced budget is too small for the seed subsets.")
        if quota == comb(len(FEATURES), size):
            chosen = {sum(1 << i for i in indexes) for indexes in combinations(range(len(FEATURES)), size)}
        while len(chosen) < quota:
            chosen.add(sum(1 << int(i) for i in rng.choice(len(FEATURES), size, replace=False)))
        masks.extend(sorted(chosen))
    rng.shuffle(masks)
    return masks


def guided_plan(plan, records, count=20_000):
    beam = ranked_table(upper_half(records), FEATURES, 0, limit=1000)["model_id"]
    seen = set(plan)
    moves = [1 << i for i in range(len(FEATURES))]
    moves += [(1 << i) | (1 << j) for i, j in combinations(range(len(FEATURES)), 2)]
    neighbors = {mask ^ move for mask in beam for move in moves
                 if (mask ^ move).bit_count() >= 3 and (mask ^ move) not in seen}
    if len(neighbors) < count:
        raise ValueError("Not enough new guided subsets for the requested budget.")
    return np.random.default_rng(SETTINGS["seed"] + 1).choice(
        sorted(neighbors), count, replace=False).tolist()


def save_checkpoint(frame, path):
    temporary = path.with_suffix(".tmp")
    frame.write_parquet(temporary)
    temporary.replace(path)


def run_search(data, features, cache_dir, jobs, broad=False, *, balanced_count=80_000,
               guided_count=20_000, seed_masks=SEED_MASKS):
    """Resume exact-data checkpoints; keep scores to avoid notebook recovery fits."""
    model_settings = SEARCH_SETTINGS if broad else SPECTRAL_SETTINGS
    scaled = prepare_data(data, features, model_settings)
    settings = dict(features=features, model=model_settings, broad=broad,
                    balanced_count=balanced_count, guided_count=guided_count, seeds=seed_masks,
                    versions={name: version(name) for name in ("numpy", "scipy", "scikit-learn")},
                    search_version=1)
    digest = hashlib.sha256(json.dumps(settings, sort_keys=True).encode() + scaled.tobytes()).hexdigest()[:20]
    directory = Path(cache_dir) / (("100k_" if broad else "spectral_") + digest)
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "settings.json").write_text(json.dumps(settings, indent=2) + "\n", encoding="utf-8")
    checkpoint = directory / "scores.parquet"
    records = pl.read_parquet(checkpoint) if checkpoint.exists() else None
    if broad:
        plan_path = directory / "plan.parquet"
        plan = (pl.read_parquet(plan_path)["model_id"].to_list() if plan_path.exists()
                else balanced_plan(balanced_count, seed_masks))
        save_checkpoint(pl.DataFrame({"model_id": plan}), plan_path)
    else:
        plan = list(range(1, 1 << len(features)))
    done = set(records["model_id"]) if records is not None else set()
    if (len(plan) != len(set(plan)) or not done.issubset(plan)
            or (records is not None and len(done) != records.height)):
        raise ValueError(f"Invalid checkpoint in {directory}")
    total = balanced_count + guided_count if broad else len(plan)
    print(f"{'100K' if broad else 'Spectral'}: {len(done):,}/{total:,} complete; cache {directory}",
          file=sys.stderr, flush=True)
    with threadpool_limits(limits=1), parallel_config(backend="loky", inner_max_num_threads=1), \
            Parallel(n_jobs=jobs, batch_size=8) as pool:
        while len(done) < total:
            pending = [mask for mask in plan if mask not in done][:1000]
            if not pending:
                plan.extend(guided_plan(plan, records, guided_count))
                save_checkpoint(pl.DataFrame({"model_id": plan}), plan_path)
                continue
            fresh = pl.DataFrame(pool(delayed(evaluate_subset)(mask, features, scaled, model_settings) for mask in pending))
            records = pl.concat([records, fresh]) if records is not None else fresh
            save_checkpoint(records, checkpoint)
            done.update(pending)
            print(f"{'100K' if broad else 'Spectral'}: {len(done):,}/{total:,}", file=sys.stderr, flush=True)
    retained = upper_half(records) if broad else records
    print(f"Ranked {retained.height:,} of {records.height:,} subsets; rank 1 is best.", file=sys.stderr)
    return ranked_table(retained, features, len(scaled))


def print_table(title, table):
    """Print untruncated TSV tables; returned DataFrames retain nested columns."""
    display = table.with_columns(
        pl.col("features").list.join(", "),
        pl.col("counts", "next_best_ks").map_elements(
            lambda rows: json.dumps(rows.to_list()), return_dtype=pl.String))
    print(f"\n{title} — top {table.height}\n{display.write_csv(separator=chr(9), float_precision=6)}", flush=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--input", type=Path, default=ROOT / "docs/data/essentia_and_rankings.json")
    source.add_argument("--database", type=Path, help="Read live gold.essentia_and_rankings instead of public JSON")
    parser.add_argument("--search", choices=("both", "spectral", "100k"), default="both")
    parser.add_argument("--jobs", type=int, default=min(8, os.cpu_count() or 1))
    parser.add_argument("--cache", type=Path, default=ROOT / "clustering/.combinations_cache")
    parser.add_argument("--save", action="store_true", help="Save completed top-20 tables for the Models page")
    args = parser.parse_args(argv)
    if args.jobs < 1:
        parser.error("--jobs must be positive.")
    try:
        source_sha256 = hashlib.sha256(args.input.read_bytes()).hexdigest() if args.database is None else None
        data = load_data(args.input, args.database)
        for name, features, broad in (("spectral", SPECTRAL, False), ("100k", FEATURES, True)):
            if args.search in ("both", name):
                table = run_search(data, features, args.cache, args.jobs, broad)
                if args.save:
                    KMeansAnalysis.save(dict(
                        source="gold.essentia_and_rankings",
                        source_sha256=source_sha256,
                        data_sha256=hashlib.sha256(data.tobytes()).hexdigest(),
                        search=name, evaluated=100_000 if broad else 63,
                        settings=SEARCH_SETTINGS if broad else SPECTRAL_SETTINGS, rows=table.to_dicts()),
                        ROOT / f"docs/data/clustering/combinations_{name}.json")
                print_table("Spectral only" if not broad else "100,000 combinations", table)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
