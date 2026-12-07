# kpop_analysis

Run the layers in order:

```sh
python3 -m pipeline.Bronze.bronze
python3 -m pipeline.Silver.silver
python3 -m pipeline.Gold.gold
```

The database is `data/Final_Project.duckdb`. Dependencies are `duckdb`,
`playwright` (Bronze), `PyYAML` and `openpyxl` (Silver), and the packages in
`clustering/requirements.txt` for the public website's chart-data build.

This repository follows medallion architecture to retrieve, clean, and 
prepare the data for analysis.

`silver.py` rebuilds the artist-filtered chart tables, then calls
`joined.run_joined()` using `silver.rankings`. `joined()` combines the data 
from Melon and the audio outputs from essentia by widening the data. This
combined output is saved in `gold.essentia_and_rankings` within the database
and is also viewable in this repository.

Silver policy lives in `pipeline/Silver/quality_rules.yml`. The `rules` section
controls chart eligibility. The `recording_mappings` section connects
12 approved songs to exact local audio files after eligibility filtering. 
It also supplies their verified Apple song, artist and album metadata, 
preserving audio features and the original chart identity. 
Source workbooks are read only.

The hard-coded `bts_non_song_recording` rule in
[`pipeline/Silver/quality_rules.yml`](pipeline/Silver/quality_rules.yml) excludes
BTS's `No. 29` (a bell field recording) and `Skit` (a verbal track).
Their chart rows go to quarantine instead of Silver, so neither song enters
`gold.rankings` or `gold.essentia_and_rankings` after rebuilding Silver and Gold.
This reduces the current model dataset from 1,087 to **1,085 songs**.

"Butter" maps both chart album entries to one recording. The original `Butter`
single's scores take precedence in overlapping weeks; other weeks are merged
and the replaced scores appear in `quarantine.joined_removed`.

The join writes these tables:

| Table | Contents |
| --- | --- |
| `silver.essentia_and_rankings` | Final `joined` tab columns and rows |
| `quarantine.joined_review` | Review candidates with reasons, features and weekly scores |
| `quarantine.joined_unavailable` | Unavailable song, artist and album |
| `quarantine.joined_removed` | All four removed-tab sections, identified by `category`; preserves duplicate `action`, row numbers, score notes and section notes |
| `gold.essentia_and_rankings` | Silver joined rows with `chart_song` through `filename` removed, inclusively |
| `gold.rankings` | Unchanged copy of `silver.rankings` |

## GitHub Pages

The website lives in `docs/`. Its data comes only from `gold.rankings` and
`gold.essentia_and_rankings`. The DuckDB file, Bronze, Silver, quarantine and
input workbooks are not copied into that folder or uploaded by the Pages workflow.
Every file in the deployed website, including its JSON datasets, is public.

### Refresh the public data

Close any open DuckDB connection, then run:

```sh
python3 -m pipeline.Silver.silver
python3 -m pipeline.Gold.gold --export-public
```

To export already-built Gold tables without rebuilding them:

```sh
python3 export_public_data.py
```
