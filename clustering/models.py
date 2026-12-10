"""Build the configured single-feature model: python3 -m clustering.models."""

import argparse
import hashlib
import json
from pathlib import Path
import tempfile

from clustering.kmeans_model import KMeansAnalysis


ROOT = Path(__file__).resolve().parents[1]
FEATURE = "spectral_flux_mean"
SETTINGS = dict(k_values=range(2, 11), seed=42, n_init=25, max_iter=300, tol=1e-8)

def build_clustering_data(input_path=ROOT / "docs/data/essentia_and_rankings.json",
                          output_dir=ROOT / "docs/data/clustering", progress=False):
    input_path, output_dir = Path(input_path), Path(output_dir)
    source_bytes = input_path.read_bytes()
    source = json.loads(source_bytes)
    required = {FEATURE, "song", "artist", "album"}
    missing = required - set(source["columns"])
    if missing:
        raise ValueError("Missing clustering columns: " + ", ".join(sorted(missing)))
    rows = [dict(zip(source["columns"], row)) for row in source["rows"]]
    name = FEATURE.replace("_", " ").title()
    manifest = dict(source="gold.essentia_and_rankings", source_sha256=hashlib.sha256(source_bytes).hexdigest(),
                    models=[dict(name=name, file="model_1.json", features=[FEATURE])])
    output_dir.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="clustering-", dir=output_dir.parent) as temporary:
        staging = Path(temporary)
        analysis = KMeansAnalysis([FEATURE], **SETTINGS)
        report = analysis.run(rows, name)
        # Popularity describes the fitted clusters; it is not a clustering feature.
        for result in report["runs"].values():
            result["points"]["mean_popularity"] = [
                rows[song["song_id"] - 1].get("mean_popularity")
                for song in result["points"]["songs"]
            ]
        analysis.save(report, staging / "model_1.json")
        if progress:
            for dataset, result in report["runs"].items():
                print(f"{name} / {dataset}: {result['songs']} songs; K={result['k_used']}; "
                      f"silhouette={result['final_metrics']['silhouette']:.4f}", flush=True)
        KMeansAnalysis.save(manifest, staging / "manifest.json")
        output_dir.mkdir(parents=True, exist_ok=True)
        for path in staging.iterdir():
            path.replace(output_dir / path.name)
        for filename in ("model_2.json", "model_3.json"):
            (output_dir / filename).unlink(missing_ok=True)
    return manifest


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=ROOT / "docs/data/essentia_and_rankings.json")
    parser.add_argument("--output", type=Path, default=ROOT / "docs/data/clustering")
    args = parser.parse_args(argv)
    build_clustering_data(args.input, args.output, progress=True)


if __name__ == "__main__":
    main()
