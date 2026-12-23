"""Pixel-level vegetation stress (disease risk) classification."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

import numpy as np

from terrascope.analyses.charts import RISK_PROBABILITY, class_map, heatmap
from terrascope.config.thresholds import (
    DISEASE_HIGH_RISK_PERCENT,
    DISEASE_MEDIUM_RISK_PERCENT,
    MOSTLY_BARE_PERCENT,
    VEGETATION_NDVI,
)
from terrascope.core.area import AreaLike
from terrascope.core.imagery import IndexQuery
from terrascope.core.ml_pipeline import MODELS_DIR, MLPipeline
from terrascope.services.base_service import BaseAnalysisService
from terrascope.services.coverage import require_mostly_clear
from terrascope.services.notices import SYNTHETIC_MODEL_NOTICE
from terrascope.services.results import CommentedResult
from terrascope.services.vegetation import vegetated_only

_MODEL_PATH = MODELS_DIR / "disease_risk.joblib"


@dataclass(frozen=True)
class DiseaseRiskStats:
    """Classification counts; the risky share refers to the vegetated pixels."""

    risky_area_percent: float
    risky_pixels_count: int
    total_valid_pixels: int
    masked_pixels_count: int


def _create_training_data() -> tuple[np.ndarray, np.ndarray]:
    """Build a synthetic NDVI, NDRE and MSI training set for healthy and stressed crops.

    The class ranges overlap slightly so the model has to weigh all three features.
    Non-vegetated pixels are excluded upstream by ``VEGETATION_NDVI`` and therefore absent.
    """
    rng = np.random.default_rng(seed=42)
    n = 80

    normal = {
        "NDVI": rng.uniform(0.55, 0.88, n),
        "NDRE": rng.uniform(0.35, 0.62, n),
        "MSI": rng.uniform(0.28, 0.60, n),
    }
    abnormal = {
        "NDVI": rng.uniform(0.25, 0.58, n),
        "NDRE": rng.uniform(0.10, 0.38, n),
        "MSI": rng.uniform(0.58, 1.20, n),
    }
    X = np.column_stack(
        [
            np.concatenate([normal["NDVI"], abnormal["NDVI"]]),
            np.concatenate([normal["NDRE"], abnormal["NDRE"]]),
            np.concatenate([normal["MSI"], abnormal["MSI"]]),
        ]
    ).astype(np.float32)
    y = np.array([0] * n + [1] * n)
    return X, y


def train_model() -> tuple[MLPipeline, float]:
    """Train and save the model; also return its accuracy on held-out synthetic data."""
    pipeline = MLPipeline(_MODEL_PATH)
    accuracy = pipeline.train(*_create_training_data())
    return pipeline, accuracy


def _load_model() -> MLPipeline:
    pipeline = MLPipeline(_MODEL_PATH)
    return pipeline if pipeline.is_fitted else train_model()[0]


def generate_risk_commentary(stats: DiseaseRiskStats) -> str:
    """Summarise the risk statistics for the user."""
    risky = stats.risky_area_percent
    masked = stats.masked_pixels_count
    total = stats.total_valid_pixels
    masked_pct = (masked / (masked + total) * 100) if (masked + total) > 0 else 0

    lines = [f"Yüksek Riskli Alan Oranı (vejetasyon içinde): %{risky:.2f}"]

    if masked_pct > MOSTLY_BARE_PERCENT:
        lines.append(
            f"Uyarı: Seçilen alanın %{masked_pct:.0f}'si tarımsal olmayan piksel "
            f"(kentsel alan, çıplak toprak) — analiz yalnızca vejetatif bölgelere uygulandı."
        )

    if risky > DISEASE_HIGH_RISK_PERCENT:
        lines.append(
            f"Geniş alanda olası stres: Model, bitkili alanın %{risky:.2f}'sini stresli olarak "
            "sınıflandırdı. Kırmızı ile işaretlenen yerleri sahada inceleyin."
        )
    elif risky > DISEASE_MEDIUM_RISK_PERCENT:
        lines.append(
            f"Yer yer olası stres (%{risky:.2f}): Kırmızı ile işaretlenen yerleri sahada kontrol "
            "edin ve değişimi izleyin."
        )
    else:
        lines.append("Tarla genelinde yaygın bir stres belirtisi görülmüyor.")

    lines += ["", f"Not: {SYNTHETIC_MODEL_NOTICE}"]
    return "\n".join(lines)


class DiseaseRiskService(BaseAnalysisService):
    def analyze(self, area: AreaLike, start: date, end: date) -> CommentedResult[DiseaseRiskStats]:
        """Classify vegetated pixels as healthy or stressed and summarise the risky area.

        Raises:
            NoDataError: If clouds hide most of the area or nothing in it is vegetated.
        """
        ndvi_2d, ndre_2d, msi_2d = self._imagery.fetch_indices(
            area, [IndexQuery(start, end, index) for index in ("ndvi", "ndre", "msi")]
        )
        combined = ndvi_2d + ndre_2d + msi_2d
        require_mostly_clear(combined, area)
        vegetated_only(combined, ndvi_2d)

        h, w = ndvi_2d.shape[:2]
        features = np.stack([ndvi_2d.flatten(), ndre_2d.flatten(), msi_2d.flatten()], axis=1)

        nan_mask = np.isnan(features).any(axis=1)
        veg_mask = ndvi_2d.flatten() >= VEGETATION_NDVI
        valid_mask = ~nan_mask & veg_mask

        masked_count = int(np.sum(~veg_mask & ~nan_mask))
        valid_features = features[valid_mask]

        pipeline = _load_model()
        preds = pipeline.predict(valid_features)
        probs = pipeline.predict_risk_proba(valid_features)

        risk_flat = np.full(h * w, np.nan)
        risk_flat[valid_mask] = preds
        risk_map = risk_flat.reshape((h, w))

        prob_flat = np.full(h * w, np.nan)
        prob_flat[valid_mask] = probs
        prob_map = prob_flat.reshape((h, w))

        risky_pixels = int(np.sum(preds == 1))
        total_valid = int(valid_features.shape[0])
        stats = DiseaseRiskStats(
            risky_area_percent=round(risky_pixels / total_valid * 100, 2),
            risky_pixels_count=risky_pixels,
            total_valid_pixels=total_valid,
            masked_pixels_count=masked_count,
        )
        return CommentedResult(
            stats=stats,
            charts={
                "risk_heatmap": class_map(
                    risk_map,
                    "Hastalık/Stres Risk Alanları",
                    [("Düşük risk", "#D9D9D9"), ("Yüksek risk", "#CB181D")],
                ),
                "prob_heatmap": heatmap(prob_map, "Risk Güven Düzeyi (0-1)", RISK_PROBABILITY),
            },
            commentary=generate_risk_commentary(stats),
        )
