
import pandas as pd
from numbers import Number


def is_blank(value):
    return bool(pd.isna(value)) or (
        isinstance(value, str) and not value.strip()
    )


def inspect_excel_headers(preview):
    if preview.empty:
        raise ValueError("Worksheet is empty.")

    rows = preview.iloc[:30].values.tolist()
    candidates = []

    for index, row in enumerate(rows):

        populated = [
            (i, value) for i, value in enumerate(row)
            if not is_blank(value)
        ]

        if not populated:
            continue

        values = [v for _, v in populated]

        following = [
            r for r in rows[index + 1:]
            if any(not is_blank(v) for v in r)
        ][:5]

        if not following:
            continue

        names = [
            str(v).strip().casefold()
            for v in values
        ]

        duplicate = len(names) != len(set(names))

        text_ratio = sum(
            isinstance(v, str) for v in values
        ) / len(values)

        active = {
            i for r in following
            for i, v in enumerate(r)
            if not is_blank(v)
        }

        positions = {i for i, _ in populated}

        coverage = (
            len(positions & active) /
            max(len(positions | active), 1)
        )

        transitions = sum(
            isinstance(v, str) and any(
                isinstance(r[i], Number)
                and not is_blank(r[i])
                for r in following
            )
            for i, v in populated
        ) / len(values)

        score = (
            40 * coverage
            + 30 * text_ratio
            + 20 * transitions
            + 10 * (len(set(names)) / len(names))
            - min(index, 20)
        )

        if len(values) == 1 and len(active) > 1:
            score -= 35

        candidates.append({
            "row": index + 1,
            "score": round(score, 2),
            "duplicate_headers": duplicate,
            "incomplete_headers": bool(active - positions),
            "text_ratio": text_ratio,
            "coverage": coverage
        })

    if not candidates:
        raise ValueError(
            "Unable to identify a header and data rows."
        )

    candidates.sort(key=lambda x: (-x["score"], x["row"]))

    best = candidates[0]
    warnings = []

    if best["row"] > 1:
        warnings.append(
            "Possible title or introductory rows detected."
        )

    if best["duplicate_headers"]:
        warnings.append("Duplicate column names detected.")

    if best["incomplete_headers"]:
        warnings.append("Some column headers may be missing.")

    if best["text_ratio"] < 1:
        warnings.append("Possible non-text headers detected.")

    if best["coverage"] < 0.8:
        warnings.append("Irregular worksheet structure.")

    if len(candidates) > 1:
        if best["score"] - candidates[1]["score"] < 5:
            warnings.append("Multiple possible header rows.")

    return {
        "recommended_header_row": best["row"],
        "requires_confirmation": bool(warnings),
        "warnings": warnings,
        "candidates": candidates[:5]
    }
