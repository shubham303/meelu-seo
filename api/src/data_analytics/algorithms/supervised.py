from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from sklearn.ensemble import (
    HistGradientBoostingClassifier,
    HistGradientBoostingRegressor,
)
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    mean_absolute_error,
    precision_score,
    r2_score,
    recall_score,
    roc_auc_score,
    root_mean_squared_error,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline

from ..shared import honesty
from ..shared.results import Result
from . import _prep

_TEST_SIZE = 0.25
_RANDOM_STATE = 0

_MIN_TRAIN_ROWS = 30

_TRAIN_CAVEATS = (
    "Metrics here reflect the training/validation setup — real-world performance "
    "on new data can be lower.",
    "With few rows a model easily overfits — treat scores cautiously.",
)

_DEFAULT_BACKEND = "gbt"
_BACKENDS = ("gbt", "tabicl")

_TABICL_MAX_ROWS = 500_000
_TABICL_MAX_FEATURES = 2_000


def _make_estimator(task: str, backend: str) -> Any:
    if backend == "gbt":
        return (
            HistGradientBoostingClassifier(random_state=_RANDOM_STATE)
            if task == "classification"
            else HistGradientBoostingRegressor(random_state=_RANDOM_STATE)
        )
    if backend == "tabicl":
        try:
            from tabicl import TabICLClassifier, TabICLRegressor
        except ImportError as exc:  # pragma: no cover
            raise ImportError(
                "backend='tabicl' needs the optional TabICL dependency. "
                "Install it with:  pip install 'tabint[tabicl]'  (or  pip install tabicl)."
            ) from exc
        return TabICLClassifier() if task == "classification" else TabICLRegressor()
    raise ValueError(f"Unknown backend {backend!r}; choose one of {_BACKENDS}.")


def _check_backend_limits(backend: str, n_rows: int, n_features: int) -> None:
    if backend != "tabicl":
        return
    if n_rows > _TABICL_MAX_ROWS:
        raise ValueError(
            f"backend='tabicl' supports up to ~{_TABICL_MAX_ROWS:,} rows; "
            f"table has {n_rows:,}. Use backend='gbt' for larger tables."
        )
    if n_features > _TABICL_MAX_FEATURES:
        raise ValueError(
            f"backend='tabicl' supports up to ~{_TABICL_MAX_FEATURES:,} features; "
            f"table has {n_features:,} (after encoding). Use backend='gbt' instead."
        )


class TrainedModel:
    def __init__(
        self,
        pipeline: Pipeline,
        numeric_features: list[str],
        target: str,
        task: str,
        X_test: pd.DataFrame,
        y_test: pd.Series,
        nominal_features: list[str] | None = None,
        ordinal_features: list[str] | None = None,
        backend: str = _DEFAULT_BACKEND,
        trust: honesty.Trust | None = None,
    ) -> None:
        self._pipeline = pipeline
        self._numeric_features = numeric_features
        self._nominal_features = nominal_features or []
        self._ordinal_features = ordinal_features or []
        self._categorical_features = self._nominal_features + self._ordinal_features
        self._feature_names = numeric_features + self._categorical_features
        self._target = target
        self._task = task
        self._backend = backend
        self._X_test = X_test
        self._y_test = y_test
        self._trust = trust or honesty.unassessed()

    def predict(self, X: Any) -> np.ndarray:
        return self._pipeline.predict(self._as_frame(X))

    def predict_proba(self, X: Any) -> np.ndarray:
        if self._task != "classification":
            raise ValueError("predict_proba is only available for classifiers.")
        return self._pipeline.predict_proba(self._as_frame(X))

    def _as_frame(self, X: Any) -> pd.DataFrame:
        if isinstance(X, pd.DataFrame):
            frame = X
        elif isinstance(X, dict):
            frame = pd.DataFrame([X])
        else:
            frame = pd.DataFrame(list(X))
        missing = [c for c in self._feature_names if c not in frame.columns]
        if missing:
            raise ValueError(f"Missing feature columns at predict time: {missing}")
        return frame


def train_classifier(store: Any, target: str, backend: str = _DEFAULT_BACKEND) -> TrainedModel:
    return _train(store, target, task="classification", backend=backend)


def train_regressor(store: Any, target: str, backend: str = _DEFAULT_BACKEND) -> TrainedModel:
    return _train(store, target, task="regression", backend=backend)


def _train_declined(target: str, task: str, backend: str, n_rows: int, reason: str) -> Result:
    return Result(
        method="train_declined",
        summary=f"Declined: {reason}",
        values={},
        metadata={"target": target, "task": task, "backend": backend, "n_rows": int(n_rows)},
        trust=honesty.decline(reason, caveats=_TRAIN_CAVEATS, basis=[f"n={n_rows}"]),
    )


def _train(store: Any, target: str, task: str, backend: str = _DEFAULT_BACKEND):
    if backend not in _BACKENDS:
        raise ValueError(f"Unknown backend {backend!r}; choose one of {_BACKENDS}.")

    frame = store.get_frame()
    if target not in frame.columns:
        raise ValueError(f"Target column {target!r} not in table.")

    numeric, nominal, ordinal = _prep.feature_columns(store, exclude=(target,))
    categorical = nominal + ordinal
    if not numeric and not categorical:
        raise ValueError("No usable feature columns to train on.")

    X = frame[numeric + categorical]
    y = frame[target]
    rows = y.notna()
    X, y = X[rows], y[rows]
    if y.empty:
        raise ValueError(f"Target column {target!r} has no non-null values to train on.")
    if task == "regression" and not pd.api.types.is_numeric_dtype(y):
        raise ValueError(f"train_regressor needs a numeric target; {target!r} is not numeric.")

    n_rows = len(X)
    if n_rows < _MIN_TRAIN_ROWS:
        return _train_declined(
            target,
            task,
            backend,
            n_rows,
            f"Only {n_rows} usable rows — far too few to train a model that generalises "
            f"(need at least {_MIN_TRAIN_ROWS}); scores would just reflect overfitting.",
        )
    if task == "classification":
        class_counts = y.value_counts()
        if class_counts.size < 2:
            return _train_declined(
                target,
                task,
                backend,
                n_rows,
                f"Target {target!r} has only one class in the data — there is nothing to "
                "distinguish, so a classifier cannot learn anything.",
            )
        if int(class_counts.min()) < 2:
            rare = class_counts.idxmin()
            return _train_declined(
                target,
                task,
                backend,
                n_rows,
                f"Class {rare!r} appears only once — too few examples to both train on and "
                "hold out, so the model can't learn or be evaluated for that class.",
            )

    _check_backend_limits(backend, n_rows=len(X), n_features=len(numeric + categorical))

    pre = _prep.build_preprocessor(numeric, nominal, ordinal, scale=False)
    estimator = _make_estimator(task, backend)
    pipeline = Pipeline([("pre", pre), ("model", estimator)])

    stratify = y if (task == "classification" and y.value_counts().min() >= 2) else None
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=_TEST_SIZE, random_state=_RANDOM_STATE, stratify=stratify
    )
    pipeline.fit(X_train, y_train)

    trust = honesty.with_caveats(
        honesty.from_sample_size(n_rows, low=_MIN_TRAIN_ROWS, moderate=200, label="rows"),
        *_TRAIN_CAVEATS,
    )

    return TrainedModel(
        pipeline=pipeline,
        numeric_features=numeric,
        nominal_features=nominal,
        ordinal_features=ordinal,
        target=target,
        task=task,
        X_test=X_test,
        y_test=y_test,
        backend=backend,
        trust=trust,
    )


def evaluate(store: Any, model: TrainedModel) -> Result:
    X_test, y_test = model._X_test, model._y_test
    y_pred = model.predict(X_test)

    if model._task == "classification":
        values: dict[str, Any] = {
            "accuracy": float(accuracy_score(y_test, y_pred)),
            "precision": float(
                precision_score(y_test, y_pred, average="weighted", zero_division=0)
            ),
            "recall": float(recall_score(y_test, y_pred, average="weighted", zero_division=0)),
            "f1": float(f1_score(y_test, y_pred, average="weighted", zero_division=0)),
            "confusion_matrix": confusion_matrix(y_test, y_pred).tolist(),
        }
        values["roc_auc"] = _safe_roc_auc(model, X_test, y_test)
        summary = f"accuracy={values['accuracy']:.3f}, f1={values['f1']:.3f}"
        method = "classification_metrics"
    else:
        values = {
            "mae": float(mean_absolute_error(y_test, y_pred)),
            "rmse": float(root_mean_squared_error(y_test, y_pred)),
            "r2": float(r2_score(y_test, y_pred)),
        }
        summary = f"R²={values['r2']:.3f}, RMSE={values['rmse']:.3g}"
        method = "regression_metrics"

    n_test = len(y_test)
    eval_trust = honesty.with_caveats(
        honesty.from_sample_size(n_test, low=30, moderate=100, label="test rows"),
        "These scores come from one held-out split — a different split or fresh data "
        "can score differently.",
    )
    trust = honesty.combine(model._trust, eval_trust)

    return Result(
        method=method,
        summary=summary,
        values=values,
        metadata={
            "target": model._target,
            "task": model._task,
            "backend": model._backend,
            "n_test": n_test,
        },
        trust=trust,
    )


def _safe_roc_auc(model: TrainedModel, X_test: pd.DataFrame, y_test: pd.Series) -> float | None:
    try:
        proba = model.predict_proba(X_test)
        classes = model._pipeline.named_steps["model"].classes_
        if len(classes) == 2:
            return float(roc_auc_score(y_test, proba[:, 1]))
        return float(roc_auc_score(y_test, proba, multi_class="ovr", average="weighted"))
    except Exception:
        return None
