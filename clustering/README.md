# Clustering

One model uses `spectral_flux_mean`; change `FEATURE` in `models.py` to edit it.
Model names, page headings and chart labels follow the configured feature.
The Models page always displays all songs, including outliers.
Single-variable models use a ridgeline cluster plot with Gaussian density curves,
song marks and centroid diamonds. The plot supports original and standardized
values. K selection sums the silhouette and Davies–Bouldin ranks, breaking ties
by choosing the smaller K. The diagnostics commentary is authored in `docs/models.html`.
Descriptive statistics sit below the feature boxplot. The ridge plot sits below
the two Cluster Profiles charts, and compact summary/centroid tables share a section.
Below Song Assignments, overlaid density histograms compare `mean_popularity`
across clusters. Click a legend entry to hide/show a cluster, or double-click
to isolate it. Popularity is carried as aligned display data, not used to fit K-means.
Below the popularity distribution, boxplots sit to the left of the per-cluster
five-number summary, mean and sample standard deviation table. They stack on narrow screens.

From the repository root:

```sh
python3 -m pip install -r clustering/requirements.txt
python3 -m clustering.models
python3 -m clustering.combinations --save
```

The Pages workflow rebuilds the standalone model from the committed public Gold
JSON before deployment. Pushing changes under `clustering/` or `docs/`, or running
the workflow manually, publishes the current model configuration. To refresh a
local preview after changing `FEATURE`, run `python3 -m clustering.models`.

`--save` saves both top-20 tables in `docs/data/clustering/combinations_*.json`.
The 100K search runs once and resumes from local checkpoints if interrupted.
Website visits read the saved rankings; normal model/data builds leave them unchanged.
Use `--search spectral --save` to refresh just the faster spectral search.
Both combination searches test K=2–8; the 100K search allows 1–27 features per combination.
Rank 1 is best. Both tables include silhouette/DB ranks, their sum and alternate K choices.
Replace the heading placeholders in `.note-text` paragraphs in `docs/models.html`
to add commentary.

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

Current counts: 1,091 eligible chart songs and 
**1,085 model songs**.

Incorrect versions:
- BTS — Permission to Dance (live version)
- Hearts2Hearts — ICONIC HEART (Korean version)

Song unavailable:
- Seungmin / Stray Kids — Here Always
- SHINee — Poet | Artist

Miscellanesou:
- BTS - Skit (verbal track)
- BTS - No. 29 (field recording of bell)
