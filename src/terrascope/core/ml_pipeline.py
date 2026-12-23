"""Random forest pipeline that is trained once, persisted and reused across requests."""

from __future__ import annotations

import logging
from pathlib import Path

import joblib
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split

from terrascope.paths import PROJECT_ROOT

logger = logging.getLogger(__name__)

MODELS_DIR = PROJECT_ROOT / "models"

_TREES = 100
_TEST_SHARE = 0.2
_SEED = 42


class MLPipeline:
    """Train, persist and serve a binary random forest classifier.

    A readable model at ``model_path`` is loaded; otherwise the pipeline starts unfitted and
    :meth:`train` saves the new model there.
    """

    def __init__(self, model_path: Path) -> None:
        self._model_path = model_path
        self._model: RandomForestClassifier | None = None
        if model_path.exists():
            try:
                self._model = joblib.load(model_path)
            except Exception as exc:
                # Pickles are tied to the scikit-learn version that wrote them; an unreadable
                # file is treated as missing so callers retrain instead of failing the request.
                logger.warning("Discarding unreadable model file %s: %r", model_path, exc)

    @property
    def is_fitted(self) -> bool:
        return self._model is not None

    def train(self, X: np.ndarray, y: np.ndarray) -> float:
        """Fit the model on a stratified split and save it.

        Args:
            X: ``(N, F)`` feature matrix.
            y: ``(N,)`` labels, 1 for the positive class.

        Returns:
            Accuracy on the held-out part.
        """
        X_train, X_val, y_train, y_val = train_test_split(
            np.asarray(X, dtype=np.float32),
            y,
            test_size=_TEST_SHARE,
            random_state=_SEED,
            stratify=y,
        )
        model = RandomForestClassifier(
            n_estimators=_TREES, random_state=_SEED, class_weight="balanced", n_jobs=-1
        )
        model.fit(X_train, y_train)
        self._model = model
        self._model_path.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(model, self._model_path)
        return float(np.mean(model.predict(X_val) == y_val))

    def predict(self, X: np.ndarray) -> np.ndarray:
        """Predict class labels."""
        return self._fitted_model().predict(np.asarray(X, dtype=np.float32))

    def predict_risk_proba(self, X: np.ndarray) -> np.ndarray:
        """Return the probability of the positive class."""
        return self._fitted_model().predict_proba(np.asarray(X, dtype=np.float32))[:, 1]

    def _fitted_model(self) -> RandomForestClassifier:
        if self._model is None:
            raise RuntimeError("Model is not fitted; call train() first.")
        return self._model
