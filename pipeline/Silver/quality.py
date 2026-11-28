"""Load artist quality rules and flag rows using DuckDB.
The first matching condition supplies the quarantine reason.
"""

from pathlib import PurePosixPath

import yaml


def load_rules(path):
    with path.open(encoding="utf-8") as handle:
        config = yaml.safe_load(handle)
    if not isinstance(config, dict) or not isinstance(config.get("rules"), list):
        raise ValueError("The quality rules file must contain a rules list.")
    rules, labels = [], set()
    for rule in config["rules"]:
        if not isinstance(rule, dict) or set(rule) != {"label", "condition"}:
            raise ValueError("Each quality rule needs a label and condition.")
        label, condition = rule["label"], rule["condition"]
        if not all(isinstance(value, str) and value.strip() for value in (label, condition)):
            raise ValueError("Rule labels and conditions must be nonempty strings.")
        if label in labels:
            raise ValueError(f"Duplicate quality rule: {label}")
        labels.add(label)
        rules.append((label, condition))
    if not rules:
        raise ValueError("At least one quality rule is required.")
    return rules


def load_recording_mappings(path):
    """Read explicit recordings separately from the SQL eligibility rules."""
    with path.open(encoding="utf-8") as handle:
        config = yaml.safe_load(handle)
    mappings = config.get("recording_mappings", []) if isinstance(config, dict) else None
    if not isinstance(mappings, list):
        raise ValueError("recording_mappings must be a list.")
    for mapping in mappings:
        if not isinstance(mapping, dict) or not {"chart", "recording"}.issubset(mapping):
            raise ValueError("Each recording mapping needs chart and recording identities.")
        chart, recording = mapping["chart"], mapping["recording"]
        if not isinstance(chart, dict) or not isinstance(recording, dict):
            raise ValueError("Chart and recording identities must be mappings.")
        fields = [chart.get("song"), chart.get("artist"),
                  *(recording.get(key) for key in ("path", "song", "artist", "album"))]
        albums = chart.get("albums")
        if (not isinstance(albums, list) or not albums
                or any(not isinstance(value, str) or not value.strip() for value in [*fields, *albums])):
            raise ValueError("Recording mappings need nonempty identity fields and a chart albums list.")
        relative = PurePosixPath(recording["path"])
        if relative.is_absolute() or ".." in relative.parts or len(relative.parts) < 3:
            raise ValueError("Recording paths must be relative artist/album/file paths.")
        if "preferred_chart_album" in mapping and mapping["preferred_chart_album"] not in albums:
            raise ValueError("preferred_chart_album must be one of the mapped chart albums.")
    return mappings


def apply_quality_rules(connection, rules):
    cases = []
    for label, condition in rules:
        try:
            result = connection.execute(f"SELECT ({condition}) FROM source_rows LIMIT 0")
            if str(result.description[0][1]) != "BOOLEAN":
                raise ValueError("The condition must return a boolean.")
        except Exception as exc:
            raise ValueError(f"Cannot evaluate quality rule {label!r}: {exc}") from exc
        label = label.replace("'", "''")
        cases.append(f"WHEN coalesce(({condition}), true) THEN '{label}'")
    connection.execute(
        "CREATE OR REPLACE TEMP TABLE flagged_rows AS SELECT *, CASE "
        + " ".join(cases)
        + " ELSE NULL END AS quality_flag FROM source_rows"
    )
