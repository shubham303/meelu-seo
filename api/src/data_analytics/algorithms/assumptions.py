from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from scipy import stats

_ALPHA = 0.05

_SHAPIRO_MAX_N = 50


def _clean(series: Any) -> np.ndarray:
    arr = pd.Series(series).dropna().to_numpy(dtype="float64", na_value=np.nan)
    return arr[~np.isnan(arr)]


def is_normal(series: Any) -> bool:
    x = _clean(series)
    n = x.size
    if n < 3 or np.ptp(x) == 0:
        return False
    try:
        if n <= _SHAPIRO_MAX_N:
            _, p = stats.shapiro(x)
        else:
            _, p = stats.normaltest(x)
    except Exception:
        return False
    return bool(p > _ALPHA)


def has_equal_variance(*groups: Any) -> bool:
    cleaned = [_clean(g) for g in groups]
    cleaned = [g for g in cleaned if g.size >= 2]
    if len(cleaned) < 2:
        return False
    try:
        _, p = stats.levene(*cleaned, center="median")
    except Exception:
        return False
    return bool(p > _ALPHA)


def enough_samples(*groups: Any, min_per_group: int = 20) -> bool:
    if not groups:
        return False
    return all(_clean(g).size >= min_per_group for g in groups)


def expected_counts_ok(table: Any) -> bool:
    observed = np.asarray(table, dtype="float64")
    if observed.ndim != 2 or observed.size == 0:
        return False
    try:
        _, _, _, expected = stats.chi2_contingency(observed)
    except Exception:
        return False
    return bool(np.all(expected >= 5.0))
