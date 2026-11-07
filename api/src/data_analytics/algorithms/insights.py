from __future__ import annotations

from typing import Any

from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OrdinalEncoder
from sklearn.tree import DecisionTreeClassifier, DecisionTreeRegressor, export_text

from ..shared import honesty
from ..shared.results import Result
from . import _prep
from .dtypes import classify_column

_MAX_DEPTH = 3
_MIN_LEAF_FRACTION = 0.05
_RANDOM_STATE = 0


def explain_metric(store: Any, target: str, max_depth: int = _MAX_DEPTH) -> Result:
    frame = store.get_frame()
    if target not in frame.columns:
        raise ValueError(f"Target column {target!r} not in table.")

    numeric, nominal, ordinal = _prep.feature_columns(store, exclude=(target,))
    categorical = nominal + ordinal
    features = numeric + categorical
    if not features:
        raise ValueError("No usable feature columns to explain the metric with.")

    y = frame[target]
    rows = y.notna()
    X, y = frame.loc[rows, features], y[rows]
    if y.empty:
        raise ValueError(f"Target column {target!r} has no non-null values.")

    is_regression = classify_column(target, store) == "continuous"

    transformers: list[tuple[str, Any, list[str]]] = []
    if numeric:
        transformers.append(("num", SimpleImputer(strategy="median"), numeric))
    if categorical:
        cat_pipe = Pipeline(
            [
                ("impute", SimpleImputer(strategy="most_frequent")),
                ("ordinal", OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=-1)),
            ]
        )
        transformers.append(("cat", cat_pipe, categorical))
    pre = ColumnTransformer(transformers, remainder="drop")
    ordered_features = numeric + categorical

    min_leaf = max(1, int(_MIN_LEAF_FRACTION * len(y)))
    tree_cls = DecisionTreeRegressor if is_regression else DecisionTreeClassifier
    tree = tree_cls(max_depth=max_depth, min_samples_leaf=min_leaf, random_state=_RANDOM_STATE)

    Xe = pre.fit_transform(X)
    tree.fit(Xe, y)

    importances = dict(
        sorted(
            ((f, float(i)) for f, i in zip(ordered_features, tree.feature_importances_)),
            key=lambda kv: kv[1],
            reverse=True,
        )
    )
    rules = export_text(tree, feature_names=list(ordered_features))
    explained = float(tree.score(Xe, y))

    top = next(iter(importances), None)
    kind = "R²" if is_regression else "accuracy"
    summary = (
        f"Top driver of {target!r}: {top!r}" if top else f"No clear driver of {target!r}"
    ) + f" (tree {kind}={explained:.2f})"

    trust = honesty.from_sample_size(len(y), low=30, moderate=200, label="rows")
    trust = honesty.with_caveats(
        trust,
        "This is arithmetic attribution (which components moved the number), NOT a "
        "causal explanation of why they moved.",
    )

    return Result(
        method="decision_tree_key_drivers",
        summary=summary,
        values={"drivers": importances, "rules": rules, "explained": explained},
        trust=trust,
        metadata={
            "target": target,
            "task": "regression" if is_regression else "classification",
            "max_depth": max_depth,
            "n_rows": len(y),
            "features": ordered_features,
        },
    )
