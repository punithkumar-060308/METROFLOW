"""Model factory, chronological training, evaluation, and model persistence."""

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd

from app.utils.decorators import measure_execution_time
from app.utils.exceptions import PredictionFailureError
from app.utils.file_io import write_json
from ml.evaluate import evaluate_predictions
from ml.feature_engineering import FEATURE_COLUMNS, TARGET_COLUMN, build_time_series_features


class MovingAverageBaseline:
    """Simple baseline predicting demand from the 24h rolling mean feature."""

    def fit(self, X: pd.DataFrame, y: np.ndarray | None = None) -> "MovingAverageBaseline":
        return self

    def predict(self, X: pd.DataFrame) -> np.ndarray:
        if "rolling_mean_24h_entries" not in X.columns:
            raise PredictionFailureError("rolling_mean_24h_entries feature missing")
        return np.maximum(0.0, X["rolling_mean_24h_entries"].to_numpy(dtype=float))


class RidgeLinearRegressor:
    """Vectorized Ridge-regularized Linear Regression solved via NumPy normal equations."""

    def __init__(self, alpha: float = 1.0) -> None:
        self.alpha = alpha
        self.weights: np.ndarray | None = None

    def fit(self, X: pd.DataFrame, y: np.ndarray) -> "RidgeLinearRegressor":
        arr = X.to_numpy(dtype=float)
        design = np.column_stack([np.ones(len(arr)), arr])
        reg = self.alpha * np.eye(design.shape[1])
        reg[0, 0] = 0.0  # Do not regularize intercept
        self.weights = np.linalg.solve(design.T @ design + reg, design.T @ y)
        return self

    def predict(self, X: pd.DataFrame) -> np.ndarray:
        if self.weights is None:
            raise PredictionFailureError("Model is not fitted")
        arr = X.to_numpy(dtype=float)
        design = np.column_stack([np.ones(len(arr)), arr])
        return np.maximum(0.0, design @ self.weights)


@dataclass
class _TreeNode:
    feature_idx: int | None = None
    threshold: float | None = None
    left: "_TreeNode | None" = None
    right: "_TreeNode | None" = None
    value: float = 0.0


class VectorizedDecisionTreeRegressor:
    """Fast quantile-binned CART regression tree implemented in pure NumPy."""

    def __init__(self, max_depth: int = 8, min_samples_leaf: int = 20, max_bins: int = 24) -> None:
        self.max_depth = max_depth
        self.min_samples_leaf = min_samples_leaf
        self.max_bins = max_bins
        self.root: _TreeNode | None = None

    def _fit_node(self, X: np.ndarray, y: np.ndarray, depth: int, rng: np.random.Generator, max_features: int | None) -> _TreeNode:
        if depth >= self.max_depth or len(y) < 2 * self.min_samples_leaf or np.var(y) < 1e-8:
            return _TreeNode(value=float(np.mean(y)))

        n_samples, n_features = X.shape
        feat_indices = (
            rng.choice(n_features, size=min(max_features, n_features), replace=False)
            if max_features
            else range(n_features)
        )

        best_score = -1.0
        best_feat: int | None = None
        best_thresh: float | None = None
        total_sum = float(np.sum(y))
        base_score = (total_sum * total_sum) / n_samples

        for f_idx in feat_indices:
            col = X[:, f_idx]
            thresholds = np.unique(np.quantile(col, np.linspace(0.05, 0.95, self.max_bins)))
            for thresh in thresholds:
                left_mask = col <= thresh
                n_left = int(np.sum(left_mask))
                n_right = n_samples - n_left
                if n_left < self.min_samples_leaf or n_right < self.min_samples_leaf:
                    continue
                left_sum = float(np.sum(y[left_mask]))
                right_sum = total_sum - left_sum
                gain = (left_sum * left_sum) / n_left + (right_sum * right_sum) / n_right - base_score
                if gain > best_score:
                    best_score = gain
                    best_feat = int(f_idx)
                    best_thresh = float(thresh)

        if best_feat is None or best_thresh is None:
            return _TreeNode(value=float(np.mean(y)))

        mask = X[:, best_feat] <= best_thresh
        return _TreeNode(
            feature_idx=best_feat,
            threshold=best_thresh,
            left=self._fit_node(X[mask], y[mask], depth + 1, rng, max_features),
            right=self._fit_node(X[~mask], y[~mask], depth + 1, rng, max_features),
        )

    def fit(self, X: np.ndarray, y: np.ndarray, seed: int = 42, max_features: int | None = None) -> "VectorizedDecisionTreeRegressor":
        rng = np.random.default_rng(seed)
        self.root = self._fit_node(X, y, 0, rng, max_features)
        return self

    def _predict_batch(self, node: _TreeNode, X: np.ndarray, out: np.ndarray, idx: np.ndarray) -> None:
        if node.feature_idx is None or node.threshold is None or node.left is None or node.right is None:
            out[idx] = node.value
            return
        go_left = X[idx, node.feature_idx] <= node.threshold
        if np.any(go_left):
            self._predict_batch(node.left, X, out, idx[go_left])
        if np.any(~go_left):
            self._predict_batch(node.right, X, out, idx[~go_left])

    def predict_array(self, X: np.ndarray) -> np.ndarray:
        if self.root is None:
            raise PredictionFailureError("Tree is not fitted")
        out = np.empty(len(X), dtype=float)
        self._predict_batch(self.root, X, out, np.arange(len(X)))
        return out


class RandomForestDemandRegressor:
    """Bagged ensemble of regression trees using NumPy."""

    def __init__(self, n_estimators: int = 20, max_depth: int = 8, seed: int = 42) -> None:
        self.n_estimators = n_estimators
        self.max_depth = max_depth
        self.seed = seed
        self.trees: list[VectorizedDecisionTreeRegressor] = []

    def fit(self, X: pd.DataFrame, y: np.ndarray) -> "RandomForestDemandRegressor":
        arr = X.to_numpy(dtype=float)
        rng = np.random.default_rng(self.seed)
        n_samples, n_features = arr.shape
        sample_size = min(n_samples, 25000)
        max_feat = max(3, int(np.sqrt(n_features)) + 2)
        self.trees = []

        for i in range(self.n_estimators):
            idx = rng.integers(0, n_samples, size=sample_size)
            tree = VectorizedDecisionTreeRegressor(max_depth=self.max_depth, min_samples_leaf=20)
            tree.fit(arr[idx], y[idx], seed=self.seed + i, max_features=max_feat)
            self.trees.append(tree)
        return self

    def predict(self, X: pd.DataFrame) -> np.ndarray:
        arr = X.to_numpy(dtype=float)
        preds = np.mean([t.predict_array(arr) for t in self.trees], axis=0)
        return np.maximum(0.0, preds)


class GradientBoostingDemandRegressor:
    """Stage-wise gradient boosted regression trees using NumPy."""

    def __init__(self, n_estimators: int = 25, learning_rate: float = 0.12, max_depth: int = 5) -> None:
        self.n_estimators = n_estimators
        self.learning_rate = learning_rate
        self.max_depth = max_depth
        self.base_pred: float = 0.0
        self.trees: list[VectorizedDecisionTreeRegressor] = []

    def fit(self, X: pd.DataFrame, y: np.ndarray) -> "GradientBoostingDemandRegressor":
        arr = X.to_numpy(dtype=float)
        self.base_pred = float(np.mean(y))
        pred = np.full(len(y), self.base_pred, dtype=float)
        self.trees = []

        for i in range(self.n_estimators):
            residuals = y - pred
            tree = VectorizedDecisionTreeRegressor(max_depth=self.max_depth, min_samples_leaf=25)
            tree.fit(arr, residuals, seed=100 + i)
            update = tree.predict_array(arr)
            pred += self.learning_rate * update
            self.trees.append(tree)
        return self

    def predict(self, X: pd.DataFrame) -> np.ndarray:
        arr = X.to_numpy(dtype=float)
        pred = np.full(len(arr), self.base_pred, dtype=float)
        for tree in self.trees:
            pred += self.learning_rate * tree.predict_array(arr)
        return np.maximum(0.0, pred)


class ModelFactory:
    """Factory Pattern for creating demand forecasting estimators."""

    @staticmethod
    def create(model_name: str) -> Any:
        registry: dict[str, Any] = {
            "moving_average": MovingAverageBaseline(),
            "linear_regression": RidgeLinearRegressor(alpha=1.0),
            "random_forest": RandomForestDemandRegressor(n_estimators=20, max_depth=8),
            "gradient_boosting": GradientBoostingDemandRegressor(n_estimators=25, learning_rate=0.12, max_depth=5),
        }
        if model_name not in registry:
            raise PredictionFailureError(f"Unknown model name: {model_name}")
        return registry[model_name]


def chronological_split(
    featured_df: pd.DataFrame,
    train_ratio: float = 0.8,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Split dataset chronologically by timestamp without shuffling."""
    unique_ts = sorted(featured_df["timestamp"].unique())
    if len(unique_ts) < 10:
        raise PredictionFailureError("Insufficient timestamps for chronological split")
    split_idx = max(1, int(len(unique_ts) * train_ratio))
    cutoff_ts = unique_ts[split_idx]
    train_df = featured_df[featured_df["timestamp"] < cutoff_ts].copy()
    test_df = featured_df[featured_df["timestamp"] >= cutoff_ts].copy()
    return train_df, test_df


@measure_execution_time
def train_and_select_model(
    raw_df: pd.DataFrame,
    saved_models_dir: Path,
    train_ratio: float = 0.8,
) -> dict[str, Any]:
    """Train all candidate models, evaluate chronologically, and persist the best model."""
    saved_models_dir.mkdir(parents=True, exist_ok=True)
    featured = build_time_series_features(raw_df)
    train_df, test_df = chronological_split(featured, train_ratio=train_ratio)

    X_train = train_df[FEATURE_COLUMNS]
    y_train = train_df[TARGET_COLUMN].to_numpy(dtype=float)
    X_test = test_df[FEATURE_COLUMNS]
    y_test = test_df[TARGET_COLUMN].to_numpy(dtype=float)

    candidates = ["moving_average", "linear_regression", "random_forest", "gradient_boosting"]
    results: dict[str, dict[str, float]] = {}
    trained_models: dict[str, Any] = {}

    for name in candidates:
        estimator = ModelFactory.create(name)
        estimator.fit(X_train, y_train)
        preds = estimator.predict(X_test)
        metrics = evaluate_predictions(y_test, preds)
        results[name] = metrics
        trained_models[name] = estimator

    best_name = min(results, key=lambda k: results[k]["rmse"])
    best_model = trained_models[best_name]

    model_path = saved_models_dir / "best_demand_model.joblib"
    joblib.dump(best_model, model_path)

    metadata: dict[str, Any] = {
        "best_model_name": best_name,
        "model_version": f"{best_name}_v1",
        "feature_columns": FEATURE_COLUMNS,
        "train_rows": int(len(train_df)),
        "test_rows": int(len(test_df)),
        "train_period": {
            "start": str(train_df["timestamp"].min()),
            "end": str(train_df["timestamp"].max()),
        },
        "test_period": {
            "start": str(test_df["timestamp"].min()),
            "end": str(test_df["timestamp"].max()),
        },
        "metrics_by_model": results,
        "best_metrics": results[best_name],
        "limitations": (
            "Trained on ~48 days of RTI hourly ridership (Aug 1-18 and Sep 1-30, 2025). "
            "Seasonal and multi-year trends cannot be captured from this window."
        ),
    }
    write_json(saved_models_dir / "model_metadata.json", metadata)
    return metadata
