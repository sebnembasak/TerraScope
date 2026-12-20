from __future__ import annotations

from pathlib import Path

import numpy as np

from core.ml_pipeline import MLPipeline


def _toy_data() -> tuple[np.ndarray, np.ndarray]:
    rng = np.random.default_rng(0)
    X = np.vstack([rng.normal(0.2, 0.05, (40, 2)), rng.normal(0.8, 0.05, (40, 2))])
    y = np.array([0] * 40 + [1] * 40)
    return X, y


def test_trained_model_round_trips_through_disk(tmp_path: Path) -> None:
    model_path = tmp_path / "model.joblib"
    pipeline = MLPipeline(model_path=str(model_path))
    pipeline.train(*_toy_data())

    reloaded = MLPipeline(model_path=str(model_path))

    assert reloaded.is_fitted
    assert reloaded.predict(np.array([[0.2, 0.2], [0.8, 0.8]])).tolist() == [0, 1]


def test_unreadable_model_file_is_treated_as_missing(tmp_path: Path) -> None:
    model_path = tmp_path / "model.joblib"
    model_path.write_bytes(b"not a pickle")

    pipeline = MLPipeline(model_path=str(model_path))

    assert not pipeline.is_fitted
    pipeline.train(*_toy_data())
    assert MLPipeline(model_path=str(model_path)).is_fitted
