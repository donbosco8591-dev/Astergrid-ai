import re

from missing_value_engine import (
    detect_missing_markers,
    normalize_marker,
    CANDIDATE_MARKERS
)


def route_missing_marker_question(question, df):

    text = " ".join(
        question.strip().casefold().split()
    )

    if text.endswith("?"):
        text = text[:-1].strip()

    text = text.rstrip("!").strip()

    standard = re.fullmatch(
        r"(?:how many (?:actual |standard )?"
        r"(?:missing values|null values|missing cells)"
        r"(?: are there)?(?: in (?:this|the) dataset)?"
        r"|(?:count|total) missing values)",
        text
    )

    if standard:
        return {
            "operation": "standard_missing_count",
            "columns": ["Actual_Missing_Values"],
            "rows": [[int(df.isna().sum().sum())]],
            "description": "Count actual null cells using pandas.isna()."
        }

    potential = re.fullmatch(
        r"(?:how many|count|total) "
        r"(?:potential|possible) missing "
        r"(?:values|markers|cells)"
        r"(?: are there)?"
        r"(?: in (?:this|the) dataset)?",
        text
    )

    if potential:
        report = detect_missing_markers(df)

        return {
            "operation": "potential_missing_count",
            "columns": ["Potential_Missing_Markers"],
            "rows": [[report["potential_missing"]]],
            "description": (
                "Count recognized potential missing markers. "
                "These require confirmation."
            )
        }

    listing = re.fullmatch(
        r"(?:which|what) columns "
        r"(?:contain|have) "
        r"(?:potential |possible )?missing markers",
        text
    )

    if listing:
        report = detect_missing_markers(df)

        totals = {}

        for item in report["markers"]:
            name = item["column"]
            totals[name] = (
                totals.get(name, 0)
                + item["affected_rows"]
            )

        rows = [
            [name, count]
            for name, count in sorted(
                totals.items(),
                key=lambda item: (-item[1], item[0])
            )
        ]

        return {
            "operation": "missing_marker_columns",
            "columns": ["Column", "Potential_Markers"],
            "rows": rows,
            "description": (
                "Count recognized potential markers "
                "separately for each column."
            )
        }

    match = re.fullmatch(
        r"(?:how many cells (?:contain|have|equal)"
        r"|count cells (?:containing|with)) "
        r"(.+)",
        text
    )

    if not match:
        return None

    marker = match.group(1).strip()

    if (
        len(marker) >= 2
        and marker[0] in ("'", '"')
        and marker[-1] == marker[0]
    ):
        marker = marker[1:-1]

    aliases = {
        "a question mark": "?",
        "question mark": "?",
        "question marks": "?",
        "double question mark": "??",
        "a double question mark": "??",
        "blank strings": "",
        "empty strings": ""
    }

    marker = aliases.get(marker, marker)
    marker = normalize_marker(marker)

    if marker not in CANDIDATE_MARKERS:
        return None

    report = detect_missing_markers(df)

    count = sum(
        item["affected_rows"]
        for item in report["markers"]
        if item["marker"] == marker
    )

    return {
        "operation": "specific_marker_count",
        "columns": ["Matching_Cells"],
        "rows": [[int(count)]],
        "description": (
            "Count cells exactly matching the requested "
            "marker after trimming spaces and ignoring case. "
            "Actual null cells are excluded."
        )
    }
