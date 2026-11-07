from __future__ import annotations

from typing import Any

from sklearn.decomposition import PCA
from sklearn.manifold import TSNE

from ..shared import honesty
from ..shared.identity import _lazy_import
from ..shared.results import Result
from . import _prep

_RANDOM_STATE = 0


def reduce_dimensions(
    store: Any,
    method: str = "pca",
    n_components: int = 2,
) -> Result:
    method = method.lower()
    exclude = tuple(
        c for c in store.columns() if c == "cluster" or c.startswith(("pca_", "tsne_", "umap_"))
    )
    X, frame, features = _prep.numeric_matrix(store, exclude=exclude, scale=True)

    if method == "pca":
        reducer = PCA(n_components=n_components, random_state=_RANDOM_STATE)
        coords = reducer.fit_transform(X)
        explained = [float(v) for v in reducer.explained_variance_ratio_]
    elif method == "tsne":
        perplexity = min(30.0, max(5.0, (X.shape[0] - 1) / 3.0))
        reducer = TSNE(n_components=n_components, random_state=_RANDOM_STATE, perplexity=perplexity)
        coords = reducer.fit_transform(X)
        explained = None
    elif method == "umap":
        umap = _lazy_import("umap")
        reducer = umap.UMAP(n_components=n_components, random_state=_RANDOM_STATE)
        coords = reducer.fit_transform(X)
        explained = None
    else:
        raise ValueError(f"Unknown method {method!r}; expected pca, tsne, or umap.")

    written = []
    for i in range(n_components):
        col = f"{method}_{i}"
        store.write_back_column(col, [float(v) for v in coords[:, i]], feature=True)
        written.append(col)

    trust = honesty.from_sample_size(int(X.shape[0]), low=30, moderate=200, label="rows")
    trust = honesty.with_caveats(
        trust,
        "Projecting to fewer dimensions distorts distances; treat the layout as approximate.",
    )
    if explained is not None:
        kept = sum(explained)
        trust = honesty.with_caveats(
            trust, f"The projection keeps only {kept:.0%} of the variance."
        )
        if kept < 0.5:
            trust = honesty.Trust(
                level=honesty.TrustLevel.LOW,
                caveats=trust.caveats,
                basis=[*trust.basis, f"variance_explained={kept:.3f}"],
            )

    return Result(
        method=method,
        summary=(
            f"Reduced {len(features)} features to {n_components}D via {method.upper()}"
            + (f" ({sum(explained):.0%} variance)" if explained else "")
        ),
        values={
            "n_components": n_components,
            "explained_variance_ratio": explained,
            "columns": written,
        },
        metadata={"method": method, "features": features, "columns_written": written},
        trust=trust,
    )
