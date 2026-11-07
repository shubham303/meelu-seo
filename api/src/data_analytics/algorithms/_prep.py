from __future__ import annotations

from typing import Any

import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, OrdinalEncoder, StandardScaler

from .dtypes import classify_column

_NUMERIC_TYPES = {"continuous"}
_CATEGORICAL_TYPES = {"categorical_nominal", "categorical_ordinal"}
_ORDINAL_TYPES = {"categorical_ordinal"}
_UNCLASSIFIED_TYPE = "categorical"


def get_frame(store: Any) -> pd.DataFrame:
    return store.get_frame()


def feature_columns(
    store: Any,
    exclude: tuple[str, ...] = (),
) -> tuple[list[str], list[str], list[str]]:
    excluded = set(exclude) | store.derived_columns()

    numeric: list[str] = []
    nominal: list[str] = []
    ordinal: list[str] = []
    unclassified: list[str] = []
    for name in store.columns():
        if name in excluded:
            continue
        kind = classify_column(name, store)
        if kind in _NUMERIC_TYPES:
            numeric.append(name)
        elif kind in _ORDINAL_TYPES:
            ordinal.append(name)
        elif kind in _CATEGORICAL_TYPES:
            nominal.append(name)
        elif kind == _UNCLASSIFIED_TYPE:
            unclassified.append(name)
    if unclassified:
        raise ValueError(
            "These categorical columns are unclassified; call "
            "list_categorical_columns then set_column_type (to categorical_nominal "
            f"or categorical_ordinal) before modelling: {unclassified}"
        )
    return numeric, nominal, ordinal


def build_preprocessor(
    numeric: list[str],
    nominal: list[str],
    ordinal: list[str] | None = None,
    *,
    scale: bool,
) -> ColumnTransformer:
    numeric_steps: list[tuple[str, Any]] = [("impute", SimpleImputer(strategy="median"))]
    if scale:
        numeric_steps.append(("scale", StandardScaler()))
    numeric_pipe = Pipeline(numeric_steps)

    nominal_pipe = Pipeline(
        [
            ("impute", SimpleImputer(strategy="most_frequent")),
            ("onehot", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
        ]
    )

    ordinal = ordinal or []
    ordinal_steps: list[tuple[str, Any]] = [
        ("impute", SimpleImputer(strategy="most_frequent")),
        ("ordinal", OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=-1)),
    ]
    if scale:
        ordinal_steps.append(("scale", StandardScaler()))
    ordinal_pipe = Pipeline(ordinal_steps)

    transformers = []
    if numeric:
        transformers.append(("numeric", numeric_pipe, numeric))
    if ordinal:
        transformers.append(("ordinal", ordinal_pipe, ordinal))
    if nominal:
        transformers.append(("nominal", nominal_pipe, nominal))
    return ColumnTransformer(transformers, remainder="drop")


def numeric_matrix(
    store: Any,
    exclude: tuple[str, ...] = (),
    *,
    scale: bool = True,
) -> tuple[Any, pd.DataFrame, list[str]]:
    frame = get_frame(store)
    numeric, nominal, ordinal = feature_columns(store, exclude=exclude)
    if not numeric and not nominal and not ordinal:
        raise ValueError("No usable feature columns (all identifier/datetime).")
    pre = build_preprocessor(numeric, nominal, ordinal, scale=scale)
    X = pre.fit_transform(frame)
    if hasattr(X, "toarray"):
        X = X.toarray()
    return X, frame, numeric + nominal + ordinal
