from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from sklearn.inspection import permutation_importance

from ..shared import honesty
from ..shared.identity import _lazy_import
from ..shared.results import Result

shap = _lazy_import("shap")

_RANDOM_STATE = 0


def feature_importance(model: Any) -> Result:
    X_test, y_test = model._X_test, model._y_test
    result = permutation_importance(
        model._pipeline,
        X_test,
        y_test,
        n_repeats=10,
        random_state=_RANDOM_STATE,
    )
    importances = {
        feat: float(mean) for feat, mean in zip(model._feature_names, result.importances_mean)
    }
    ranked = dict(sorted(importances.items(), key=lambda kv: kv[1], reverse=True))
    top = next(iter(ranked), None)

    n_test = len(y_test)
    base = honesty.combine(
        model._trust,
        honesty.from_sample_size(n_test, low=30, moderate=100, label="test rows"),
    )
    trust = honesty.with_caveats(
        base,
        "Importance shows what the MODEL relied on, not what CAUSES the outcome — "
        "important features can be proxies or correlated with the real driver.",
    )

    return Result(
        method="permutation_importance",
        summary=f"Top feature: {top}" if top else "No features",
        values={"importances": ranked},
        metadata={
            "target": model._target,
            "task": model._task,
            "n_repeats": 10,
            "measure": "mean_score_decrease",
        },
        trust=trust,
    )


def explain_prediction(model: Any, row: Any) -> Result:
    features = model._feature_names
    row_df = _row_to_frame(row, features)

    pre = model._pipeline.named_steps["pre"]
    estimator = model._pipeline.named_steps["model"]
    background = pre.transform(model._X_test[features])
    x_row = pre.transform(row_df)
    encoded_names = list(pre.get_feature_names_out())

    try:
        explainer = shap.TreeExplainer(estimator, background, feature_names=encoded_names)
        explanation = explainer(x_row)
    except Exception:
        f = estimator.predict_proba if model._task == "classification" else estimator.predict
        explainer = shap.Explainer(f, background, feature_names=encoded_names)
        explanation = explainer(x_row)

    values = np.asarray(explanation.values)[0]
    base = np.asarray(explanation.base_values)[0]
    if values.ndim > 1:
        cls = int(np.argmax(np.abs(values).sum(axis=0)))
        values = values[:, cls]
        base = base[cls] if np.ndim(base) else base

    contributions = _aggregate_to_columns(
        pre,
        values,
        model._numeric_features,
        model._nominal_features,
        model._ordinal_features,
    )
    ranked = dict(sorted(contributions.items(), key=lambda kv: abs(kv[1]), reverse=True))

    trust = honesty.with_caveats(
        honesty.Trust(level=honesty.TrustLevel.MODERATE, basis=["local SHAP explanation"]),
        "This explains ONE prediction locally (SHAP) — it's specific to this row, "
        "not a global rule.",
    )

    return Result(
        method="shap",
        summary=f"Top driver: {next(iter(ranked), None)}",
        values={"contributions": ranked, "base_value": float(np.ravel(base)[0])},
        metadata={"target": model._target, "task": model._task},
        trust=trust,
    )


def _aggregate_to_columns(
    pre: Any,
    values: np.ndarray,
    numeric: list[str],
    nominal: list[str],
    ordinal: list[str],
) -> dict[str, float]:
    totals = {col: 0.0 for col in numeric + nominal + ordinal}
    idx = 0
    branches = pre.named_transformers_
    if numeric and "numeric" in branches:
        for col in numeric:
            totals[col] += float(values[idx])
            idx += 1
    if ordinal and "ordinal" in branches:
        for col in ordinal:
            totals[col] += float(values[idx])
            idx += 1
    if nominal and "nominal" in branches:
        ohe = branches["nominal"].named_steps["onehot"]
        for i, col in enumerate(nominal):
            for _ in range(len(ohe.categories_[i])):
                totals[col] += float(values[idx])
                idx += 1
    return totals


def _row_to_frame(row: Any, features: list[str]) -> pd.DataFrame:
    if isinstance(row, pd.DataFrame):
        frame = row.copy()
    elif isinstance(row, pd.Series):
        frame = row.to_frame().T
    elif isinstance(row, dict):
        frame = pd.DataFrame([row])
    else:
        raise TypeError("row must be a DataFrame, Series, or dict.")
    missing = [c for c in features if c not in frame.columns]
    if missing:
        raise ValueError(f"Missing feature columns: {missing}")
    return frame[features]
