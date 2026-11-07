from __future__ import annotations

from collections.abc import Callable
from typing import Any

import numpy as np
import pandas as pd

from ..shared import honesty
from ..shared.results import Result


def _deterministic_trust(*extra_caveats: str) -> honesty.Trust:
    return honesty.Trust(
        level=honesty.TrustLevel.HIGH,
        caveats=[
            "This is a deterministic transformation, not a statistical estimate — "
            "there's no inference uncertainty, but check the transform matches your intent.",
            *extra_caveats,
        ],
        basis=["deterministic transform"],
    )


_BINARY_OPS: dict[str, Callable[[pd.Series, pd.Series], pd.Series]] = {
    "add": lambda a, b: a + b,
    "subtract": lambda a, b: a - b,
    "multiply": lambda a, b: a * b,
    "divide": lambda a, b: a / b,
    "ratio": lambda a, b: a / b,
}

_UNARY_FUNCS: dict[str, Callable[[pd.Series], pd.Series]] = {
    "log": lambda s: np.log(s.where(s > 0)),
    "log1p": lambda s: np.log1p(s.where(s > -1)),
    "sqrt": lambda s: np.sqrt(s.where(s >= 0)),
    "square": lambda s: s**2,
    "reciprocal": lambda s: 1.0 / s,
    "abs": lambda s: s.abs(),
    "zscore": lambda s: (s - s.mean()) / s.std(ddof=0),
}

_AGGS = {"mean", "sum", "min", "max", "std", "median", "count"}

_DATETIME_PARTS: dict[str, Callable[[pd.Series], pd.Series]] = {
    "year": lambda dt: dt.dt.year,
    "quarter": lambda dt: dt.dt.quarter,
    "month": lambda dt: dt.dt.month,
    "week": lambda dt: dt.dt.isocalendar().week.astype("Int64"),
    "day": lambda dt: dt.dt.day,
    "dayofweek": lambda dt: dt.dt.dayofweek,
    "dayofyear": lambda dt: dt.dt.dayofyear,
    "hour": lambda dt: dt.dt.hour,
    "is_weekend": lambda dt: dt.dt.dayofweek >= 5,
    "is_month_start": lambda dt: dt.dt.is_month_start,
    "is_month_end": lambda dt: dt.dt.is_month_end,
}


def _numeric(frame: pd.DataFrame, col: str) -> pd.Series:
    if col not in frame.columns:
        raise KeyError(f"No column {col!r}. Known: {list(frame.columns)}")
    series = pd.to_numeric(frame[col], errors="coerce")
    if series.notna().sum() == 0:
        raise ValueError(f"Column {col!r} has no numeric values to compute on.")
    return series.astype(float)


def _clean(series: pd.Series) -> pd.Series:
    return series.replace([np.inf, -np.inf], np.nan)


def _write(store: Any, name: str, series: pd.Series) -> None:
    values = series.tolist()
    if len(values) != len(store.get_frame()):
        raise ValueError("Computed feature length does not match the table row count.")
    store.write_back_column(name, values, feature=True)


def combine_columns(store: Any, col_a: str, col_b: str, op: str, name: str | None = None) -> Result:
    if op not in _BINARY_OPS:
        raise ValueError(f"Unknown op {op!r}. Allowed: {sorted(_BINARY_OPS)}.")
    frame = store.get_frame()
    a, b = _numeric(frame, col_a), _numeric(frame, col_b)
    result = _clean(_BINARY_OPS[op](a, b))
    col = name or f"{col_a}_{op}_{col_b}"
    _write(store, col, result)
    return Result(
        method="combine_columns",
        summary=f"Created {col!r} = {col_a} {op} {col_b} ({int(result.notna().sum())} non-null)",
        values={"column": col, "n_non_null": int(result.notna().sum())},
        metadata={"op": op, "inputs": [col_a, col_b], "feature": True},
        trust=_deterministic_trust(
            "Inputs were coerced to numeric and undefined results (e.g. divide-by-zero) "
            "became NaN — some rows may be missing in the new column."
        ),
    )


def transform_column(store: Any, column: str, func: str, name: str | None = None) -> Result:
    if func not in _UNARY_FUNCS:
        raise ValueError(f"Unknown func {func!r}. Allowed: {sorted(_UNARY_FUNCS)}.")
    frame = store.get_frame()
    series = _numeric(frame, column)
    result = _clean(_UNARY_FUNCS[func](series))
    col = name or f"{func}_{column}"
    _write(store, col, result)
    return Result(
        method="transform_column",
        summary=f"Created {col!r} = {func}({column}) ({int(result.notna().sum())} non-null)",
        values={"column": col, "n_non_null": int(result.notna().sum())},
        metadata={"func": func, "input": column, "feature": True},
        trust=_deterministic_trust(
            "Input was coerced to numeric and out-of-domain values (e.g. log of a "
            "non-positive) became NaN — some rows may be missing in the new column."
        ),
    )


def bin_column(
    store: Any,
    column: str,
    n_bins: int = 4,
    strategy: str = "quantile",
    name: str | None = None,
) -> Result:
    if n_bins < 2:
        raise ValueError("n_bins must be at least 2.")
    if strategy not in {"quantile", "uniform"}:
        raise ValueError(f"Unknown strategy {strategy!r}. Use 'quantile' or 'uniform'.")
    frame = store.get_frame()
    series = _numeric(frame, column)
    try:
        if strategy == "quantile":
            binned = pd.qcut(series, q=n_bins, labels=False, duplicates="drop")
        else:
            binned = pd.cut(series, bins=n_bins, labels=False)
    except ValueError as exc:
        raise ValueError(f"Could not bin {column!r} into {n_bins} bins: {exc}") from exc
    result = pd.Series(binned, index=series.index).astype("Int64")
    col = name or f"{column}_bin"
    _write(store, col, result)
    n_bins_made = int(result.dropna().nunique())
    return Result(
        method="bin_column",
        summary=f"Created {col!r}: {column} → {n_bins_made} {strategy} bins",
        values={"column": col, "n_bins": n_bins_made},
        metadata={"strategy": strategy, "requested_bins": n_bins, "input": column, "feature": True},
        trust=_deterministic_trust(
            "Input was coerced to numeric (non-numeric rows become NaN) and quantile "
            "binning may collapse fewer bins than requested when values repeat."
        ),
    )


def expand_datetime(store: Any, column: str, parts: list[str] | None = None) -> Result:
    parts = parts or ["year", "month", "dayofweek", "is_weekend"]
    unknown = [p for p in parts if p not in _DATETIME_PARTS]
    if unknown:
        raise ValueError(f"Unknown datetime parts {unknown}. Allowed: {sorted(_DATETIME_PARTS)}.")
    frame = store.get_frame()
    if column not in frame.columns:
        raise KeyError(f"No column {column!r}. Known: {list(frame.columns)}")
    dt = pd.to_datetime(frame[column], errors="coerce")
    if dt.notna().sum() == 0:
        raise ValueError(f"Column {column!r} could not be parsed as datetimes.")

    created = []
    for part in parts:
        col = f"{column}_{part}"
        _write(store, col, _DATETIME_PARTS[part](dt))
        created.append(col)
    return Result(
        method="expand_datetime",
        summary=f"Expanded {column} into {len(created)} features: {', '.join(created)}",
        values={"columns": created},
        metadata={"input": column, "parts": parts, "feature": True},
        trust=_deterministic_trust(
            "The source was parsed as datetimes; unparseable rows became NaT and yield "
            "NaN components — some rows may be missing in the new columns."
        ),
    )


def group_aggregate(
    store: Any,
    group_by: str,
    value: str,
    agg: str = "mean",
    name: str | None = None,
    add_deviation: bool = False,
) -> Result:
    if agg not in _AGGS:
        raise ValueError(f"Unknown agg {agg!r}. Allowed: {sorted(_AGGS)}.")
    frame = store.get_frame()
    for c in (group_by, value):
        if c not in frame.columns:
            raise KeyError(f"No column {c!r}. Known: {list(frame.columns)}")
    values = frame[value] if agg == "count" else _numeric(frame, value)
    grouped = values.groupby(frame[group_by])
    broadcast = grouped.transform(agg)

    col = name or f"{value}_{agg}_by_{group_by}"
    _write(store, col, _clean(pd.Series(broadcast, index=frame.index).astype(float)))
    created = [col]

    if add_deviation:
        dev_col = f"{value}_dev_from_{group_by}"
        group_mean = _numeric(frame, value).groupby(frame[group_by]).transform("mean")
        _write(store, dev_col, _clean(_numeric(frame, value) - group_mean))
        created.append(dev_col)

    return Result(
        method="group_aggregate",
        summary=f"Created {', '.join(created)} ({agg} of {value} within {group_by})",
        values={"columns": created},
        metadata={"group_by": group_by, "value": value, "agg": agg, "feature": True},
        trust=_deterministic_trust(
            "The value column was coerced to numeric (non-numeric rows become NaN) "
            "before aggregating within each group."
        ),
    )


def row_aggregate(
    store: Any, columns: list[str], agg: str = "sum", name: str | None = None
) -> Result:
    if agg not in _AGGS:
        raise ValueError(f"Unknown agg {agg!r}. Allowed: {sorted(_AGGS)}.")
    if len(columns) < 2:
        raise ValueError("row_aggregate needs at least 2 columns.")
    frame = store.get_frame()
    sub = pd.concat([_numeric(frame, c) for c in columns], axis=1)
    result = sub.notna().sum(axis=1).astype(float) if agg == "count" else sub.agg(agg, axis=1)
    col = name or f"{agg}_of_{len(columns)}_cols"
    _write(store, col, _clean(pd.Series(result, index=frame.index)))
    return Result(
        method="row_aggregate",
        summary=f"Created {col!r} = row-wise {agg} of {len(columns)} columns",
        values={"column": col, "inputs": list(columns)},
        metadata={"agg": agg, "inputs": list(columns), "feature": True},
        trust=_deterministic_trust(
            "Inputs were coerced to numeric (non-numeric values become NaN) before "
            "the row-wise aggregate."
        ),
    )


def normalize_fractions(store: Any, columns: list[str], suffix: str = "_frac") -> Result:
    if len(columns) < 2:
        raise ValueError("normalize_fractions needs at least 2 columns.")
    frame = store.get_frame()
    sub = pd.concat([_numeric(frame, c) for c in columns], axis=1)
    total = sub.sum(axis=1)
    created = []
    for c in columns:
        frac = _clean(_numeric(frame, c) / total)
        col = f"{c}{suffix}"
        _write(store, col, frac)
        created.append(col)
    return Result(
        method="normalize_fractions",
        summary=f"Created {len(created)} fraction features from {len(columns)} count columns",
        values={"columns": created},
        metadata={"inputs": list(columns), "feature": True},
        trust=_deterministic_trust(
            "Inputs were coerced to numeric (non-numeric values become NaN) and rows "
            "whose total is 0 yield NaN fractions."
        ),
    )


def compute_feature(store: Any, name: str, expression: str) -> Result:
    n_non_null = store.add_computed_column(name, expression, feature=True)
    return Result(
        method="compute_feature",
        summary=f"Created {name!r} from a SQL expression ({n_non_null} non-null)",
        values={"column": name, "n_non_null": int(n_non_null)},
        metadata={"expression": expression, "feature": True},
        trust=_deterministic_trust(
            "The SQL expression is evaluated deterministically in-database; rows where "
            "it evaluates to NULL are missing in the new column."
        ),
    )
