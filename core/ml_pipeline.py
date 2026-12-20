"""
core/ml_pipeline.py

Yeniden kullanılabilir ML pipeline: eğit / tahmin et / kaydet / yükle.

Neden bu dosya:
  disease_risk_service ve crop_classification_service her istekte
  modeli sıfırdan eğitiyordu. Bu sınıf modeli bir kez eğitip diske
  kaydeder; sonraki isteklerde doğrudan yükler.
"""

from __future__ import annotations

import logging
import os
from pathlib import Path
from typing import Any

import joblib
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import classification_report
from sklearn.model_selection import train_test_split

try:
    from imblearn.over_sampling import SMOTE

    _SMOTE_AVAILABLE = True
except ImportError:
    _SMOTE_AVAILABLE = False

logger = logging.getLogger(__name__)

MODELS_DIR = Path(__file__).resolve().parent.parent / "models"


class MLPipeline:
    """RandomForest tabanlı sınıflandırma pipeline'ı.

    Kullanım — yeni model:
        pipeline = MLPipeline()
        pipeline.train(X, y, smote=True)
        pipeline.save("models/disease_risk.joblib")

    Kullanım — mevcut modeli yükle:
        pipeline = MLPipeline(model_path="models/disease_risk.joblib")
        predictions = pipeline.predict(X_new)
    """

    def __init__(
        self,
        model_path: str | None = None,
        n_estimators: int = 100,
        random_state: int = 42,
    ) -> None:
        self.n_estimators = n_estimators
        self.random_state = random_state
        self._model: RandomForestClassifier | None = None
        self._model_path = model_path

        if model_path and Path(model_path).exists():
            try:
                self.load(model_path)
            except Exception as exc:
                # Pickles are tied to the scikit-learn version that wrote them; an unreadable
                # file is treated as missing so callers retrain instead of failing the request.
                logger.warning("Discarding unreadable model file %s: %r", model_path, exc)
                self._model = None

    def train(
        self,
        X: np.ndarray,
        y: np.ndarray,
        smote: bool = False,
        test_size: float = 0.2,
        verbose: bool = False,
    ) -> dict[str, Any]:
        """Modeli eğitir.

        Args:
            X:         Özellik matrisi (N, F)
            y:         Etiket vektörü (N,)
            smote:     Sınıf dengesizliği varsa SMOTE uygula (sadece train split'e)
            test_size: Doğrulama için ayrılacak oran
            verbose:   Sınıflandırma raporunu yazdır

        Returns:
            {'accuracy': float, 'report': str}
        """
        X = np.asarray(X, dtype=np.float32)
        y = np.asarray(y)

        X_train, X_val, y_train, y_val = train_test_split(
            X, y, test_size=test_size, random_state=self.random_state, stratify=y
        )

        if smote:
            if not _SMOTE_AVAILABLE:
                raise ImportError(
                    "SMOTE için 'imbalanced-learn' kurulu olmalı: pip install imbalanced-learn"
                )
            X_train, y_train = SMOTE(random_state=self.random_state).fit_resample(X_train, y_train)

        self._model = RandomForestClassifier(
            n_estimators=self.n_estimators,
            random_state=self.random_state,
            class_weight="balanced",
            n_jobs=-1,
        )
        self._model.fit(X_train, y_train)

        y_pred = self._model.predict(X_val)
        report = classification_report(y_val, y_pred, zero_division=0)
        accuracy = float(np.mean(y_pred == y_val))

        if verbose:
            logger.info("Validation report:\n%s", report)

        if self._model_path:
            self.save(self._model_path)

        return {"accuracy": accuracy, "report": report}

    def predict(self, X: np.ndarray) -> np.ndarray:
        """Sınıf etiketleri döner."""
        return self._fitted_model().predict(np.asarray(X, dtype=np.float32))

    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        """Sınıf olasılıkları döner (N, n_classes)."""
        return self._fitted_model().predict_proba(np.asarray(X, dtype=np.float32))

    def predict_risk_proba(self, X: np.ndarray) -> np.ndarray:
        """İkili sınıflandırmada pozitif sınıf (Risk=1) olasılıklarını döner."""
        proba = self.predict_proba(X)
        if proba.shape[1] < 2:
            return proba[:, 0]
        return proba[:, 1]

    def save(self, path: str) -> None:
        """Modeli joblib ile diske yazar."""
        model = self._fitted_model()
        os.makedirs(Path(path).parent, exist_ok=True)
        joblib.dump(model, path)

    def load(self, path: str) -> None:
        """Modeli diskten yükler."""
        self._model = joblib.load(path)
        self._model_path = path

    @classmethod
    def from_file(cls, path: str) -> MLPipeline:
        """Diskten yüklenmiş hazır pipeline döner."""
        instance = cls()
        instance.load(path)
        return instance

    @property
    def is_fitted(self) -> bool:
        return self._model is not None

    def _fitted_model(self) -> RandomForestClassifier:
        if self._model is None:
            raise RuntimeError("Model is not fitted; call train() or load a model file first.")
        return self._model
