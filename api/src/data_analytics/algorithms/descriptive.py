from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from scipy import stats

from ..shared import honesty
from ..shared.results import Result
from .association import analyze_association
from .dtypes import classify_column

_ASSOCIABLE = {"continuous", "categorical_nominal", "categorical_ordinal"}


def profile(store: Any) -> Result:
    frame = store.get_frame()
    n_rows = int(frame.shape[0])
    columns: dict[str, Any] = {}

    for name in frame.columns:
        col = frame[name]
        kind = classify_column(name, store)
        n_missing = int(col.isna().sum())
        stats_dict: dict[str, Any] = {
            "type": kind,
            "n_missing": n_missing,
            "missing_rate": (n_missing / n_rows) if n_rows else 0.0,
            "n_unique": int(col.nunique(dropna=True)),
        }

        if kind == "continuous":
            numeric = pd.to_numeric(col, errors="coerce").dropna()
            if not numeric.empty:
                stats_dict.update(
                    min=float(numeric.min()),
                    max=float(numeric.max()),
                    mean=float(numeric.mean()),
                    median=float(numeric.median()),
                    std=float(numeric.std()),
                    skew=float(stats.skew(numeric)) if numeric.size > 2 else 0.0,
                )
        else:
            top = col.dropna().value_counts().head(5)
            stats_dict["top_values"] = {str(k): int(v) for k, v in top.items()}

        columns[name] = stats_dict

    caveats = [
        "This is a straight summary of the data as supplied — it describes what's "
        "there, not whether the values are correct or how they came to be.",
    ]
    high_missing = sorted(name for name, s in columns.items() if s.get("missing_rate", 0.0) >= 0.2)
    if high_missing:
        shown = ", ".join(high_missing[:5]) + ("…" if len(high_missing) > 5 else "")
        caveats.append(
            f"High missingness (20%+ blank) in: {shown} — stats for those columns "
            "cover only the rows that had a value."
        )
    trust = honesty.Trust(
        level=honesty.TrustLevel.HIGH,
        caveats=caveats,
        basis=[f"n={n_rows}"],
    )

    return Result(
        method="profile",
        summary=f"Profiled {len(columns)} columns over {n_rows} rows",
        values=columns,
        metadata={"n_rows": n_rows, "n_columns": len(columns)},
        trust=trust,
    )


def detect_outliers(store: Any, column: str) -> Result:
    kind = classify_column(column, store)
    if kind != "continuous":
        raise ValueError(f"detect_outliers needs a continuous column; {column!r} is {kind!r}.")

    frame = store.get_frame()
    values = pd.to_numeric(frame[column], errors="coerce")

    q1, q3 = values.quantile(0.25), values.quantile(0.75)
    iqr = q3 - q1
    low, high = q1 - 1.5 * iqr, q3 + 1.5 * iqr
    iqr_flag = (values < low) | (values > high)

    mean, std = values.mean(), values.std()
    z = (values - mean) / std if std and not np.isnan(std) else values * 0
    z_flag = z.abs() > 3.0

    iqr_flag = iqr_flag.fillna(False)
    z_flag = z_flag.fillna(False)
    combined = iqr_flag | z_flag

    both = iqr_flag & z_flag
    method = np.where(both, "both", np.where(iqr_flag, "iqr", np.where(z_flag, "zscore", None)))

    flag_col = f"{column}_is_outlier"
    method_col = f"{column}_outlier_method"
    store.write_back_column(flag_col, combined.tolist())
    store.write_back_column(method_col, method.tolist())

    n_both = int(both.sum())

    n_usable = int(values.notna().sum())
    trust = honesty.from_sample_size(n_usable, low=30, moderate=100, label="values")
    trust = honesty.with_caveats(
        trust,
        "This flags statistical outliers, not necessarily errors — some are "
        "legitimate extremes worth investigating rather than removing.",
    )

    return Result(
        method="outlier_iqr_zscore",
        summary=(
            f"{int(combined.sum())} outliers in {column} "
            f"(IQR: {int(iqr_flag.sum())}, z-score: {int(z_flag.sum())}, both: {n_both})"
        ),
        values={
            "n_outliers": int(combined.sum()),
            "n_outliers_iqr": int(iqr_flag.sum()),
            "n_outliers_zscore": int(z_flag.sum()),
            "n_outliers_both": n_both,
        },
        metadata={
            "iqr_bounds": [float(low), float(high)],
            "zscore_threshold": 3.0,
            "flag_column": flag_col,
            "method_column": method_col,
        },
        trust=trust,
    )


def association_matrix(store: Any) -> Result:
    derived = store.derived_columns()
    cols = [
        c for c in store.columns() if c not in derived and classify_column(c, store) in _ASSOCIABLE
    ]
    matrix = {a: {b: (1.0 if a == b else None) for b in cols} for a in cols}
    methods: dict[str, str] = {}

    for i, a in enumerate(cols):
        for b in cols[i + 1 :]:
            try:
                res = analyze_association(store, a, b)
                effect = res.values.get("effect_size")
                strength = None if effect is None else float(effect)
                matrix[a][b] = matrix[b][a] = strength
                methods[f"{a}__{b}"] = res.method
            except Exception as exc:
                methods[f"{a}__{b}"] = f"skipped: {exc}"

    n_rows = int(store.get_frame().shape[0])
    trust = honesty.from_sample_size(n_rows, low=30, moderate=100, label="rows")
    trust = honesty.with_caveats(
        trust,
        "Association is not causation — strong cells show variables that move "
        "together, not one causing another.",
        "Each cell is an effect size on a 0-1 scale; scan for the strong ones, but "
        "confirm any that matter with a focused test on that pair.",
    )

    return Result(
        method="association_matrix",
        summary=f"Pairwise association across {len(cols)} columns",
        values={"columns": cols, "matrix": matrix},
        metadata={"methods": methods},
        trust=trust,
    )
