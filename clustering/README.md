# Clustering

One model uses `spectral_rolloff_mean`; change `FEATURE` in `models.py` to edit it.
The Models page switches between all songs and a one-pass 1.5-IQR outlier filter.
It uses a 1D cluster plot, with the existing distributions, K diagnostics and tables.

From the repository root:

```sh
python3 -m pip install -r clustering/requirements.txt
python3 -m clustering.models
python3 -m clustering.combinations --save
```

`--save` saves both top-20 tables in `docs/data/clustering/combinations_*.json`.
The 100K search runs once and resumes from local checkpoints if interrupted.
Website visits read the saved rankings; normal model/data builds leave them unchanged.
Use `--search spectral --save` to refresh just the faster spectral search.
The spectral search tests K=2–10, matching the standalone model; the 100K search tests K=3–8.
Rank 1 is best. Both tables include silhouette/DB ranks, their sum and alternate K choices.
Add commentary in the empty `.note-text` paragraphs in `docs/models.html`.

To rebuild Silver and Gold after quality-rule changes:

```sh
python3 -m pipeline.Silver.silver
python3 -m pipeline.Gold.gold
```

These rebuild the local database. Models and combinations default to the public
Gold JSON. To read live Gold instead:

```sh
python3 -m clustering.combinations --database data/Final_Project.duckdb --save
```

## Songs not included in models

Current counts: 1,092 eligible chart songs before the Ice Cream rule, 1,091 after excluding
Ice Cream, and **1,087 model songs** (not 1,082).

- BLACKPINK — Ice Cream (with Selena Gomez): explicitly excluded by Silver.
- BTS — Permission to Dance: no accepted audio match.
- Seungmin / Stray Kids — Here Always: no accepted audio match for the solo OST.
- Hearts2Hearts — ICONIC HEART: recording/language version needs verification.
- SHINee — Poet | Artist: no accepted audio match.
