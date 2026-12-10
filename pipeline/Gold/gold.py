"""Rebuild Gold tables and add each song's mean recorded weekly popularity.

Drop chart_song through filename inclusively in Silver's column order.
Weekly scores are already merged/deduplicated in Silver. Missing scores are
NULL and excluded from the mean; recorded zeros count as observations.
Run after silver.py: python3 -m pipeline.Gold.gold
"""

import argparse
from pathlib import Path
import re

import duckdb


def run_gold(connection):
    columns = [row[0] for row in connection.execute(
        "SELECT column_name FROM information_schema.columns "
        "WHERE table_schema = 'silver' AND table_name = 'essentia_and_rankings' "
        "ORDER BY ordinal_position"
    ).fetchall()]
    if not columns:
        raise ValueError("Run silver.py first to build silver.essentia_and_rankings.")
    if "chart_song" not in columns or "filename" not in columns:
        raise ValueError("Silver's essentia_and_rankings must contain chart_song and filename.")
    first, last = columns.index("chart_song"), columns.index("filename")
    if first > last:
        raise ValueError("chart_song must precede filename in Silver's column order.")
    retained = columns[:first] + columns[last + 1:]
    if not retained:
        raise ValueError("Dropping chart_song through filename would leave no Gold columns.")
    weeks = [column for column in retained if re.fullmatch(r"\d{2}_(?:0[1-9]|[1-4]\d|5[0-3])", column)]
    if not weeks:
        raise ValueError("Silver's essentia_and_rankings must contain weekly score columns (YY_WW).")
    projection = ", ".join('"' + column.replace('"', '""') + '"' for column in retained)
    # Use floating-point scores for mixed integer/decimal weekly columns.
    # list_avg ignores NULLs, includes zeros, and returns NULL for no observations.
    scores = ", ".join(f'CAST("{week}" AS DOUBLE)' for week in weeks)
    connection.execute("BEGIN TRANSACTION")
    try:
        connection.execute("CREATE SCHEMA IF NOT EXISTS gold")
        connection.execute(
            "CREATE OR REPLACE TABLE gold.rankings AS SELECT * FROM silver.rankings"
        )
        connection.execute(
            f"CREATE OR REPLACE TABLE gold.essentia_and_rankings AS "
            f"SELECT {projection}, list_avg([{scores}]) AS mean_popularity "
            f"FROM silver.essentia_and_rankings"
        )
        count = connection.execute("SELECT count(*) FROM gold.essentia_and_rankings").fetchone()[0]
        connection.execute("COMMIT")
    except Exception:
        connection.execute("ROLLBACK")
        raise
    print(f"gold.essentia_and_rankings: {count:,} rows; dropped {', '.join(columns[first:last + 1])}")
    print(f"Added mean_popularity from {len(weeks)} weekly columns (NULLs excluded; zeros included).")
    return count


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", type=Path,
                        default=Path(__file__).resolve().parents[2] / "data/Final_Project.duckdb")
    parser.add_argument("--export-public", action="store_true",
                        help="Also export the two Gold tables to docs/data without local paths")
    args = parser.parse_args(argv)
    if not args.database.is_file():
        parser.error(f"Run silver.py first to create {args.database}")
    with duckdb.connect(str(args.database)) as connection:
        try:
            run_gold(connection)
            if args.export_public:
                from export_public_data import export_public_data
                export_public_data(connection)
        except ValueError as exc:
            parser.error(str(exc))


if __name__ == "__main__":
    main()
