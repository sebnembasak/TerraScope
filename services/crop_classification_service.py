"""Pixel-level crop type classification from NDVI, NDRE and EVI."""

from __future__ import annotations

import numpy as np
import pandas as pd

from analyses.charts import CONFIDENCE, class_map, heatmap
from core.area import AreaLike
from core.imagery import ImagerySource, IndexQuery
from core.ml_pipeline import MODELS_DIR, MLPipeline

_MODEL_PATH = MODELS_DIR / "crop_classification.joblib"

CROP_LABELS = {
    1: "Buğday (Wheat)",
    2: "Mısır (Maize)",
    3: "Ayçiçeği (Sunflower)",
    4: "Çimen/Mera (Grass/Pasture)",
    5: "Diğer (Other Crop)",
}


_CROP_COLORS = ("#E69F00", "#009E73", "#F0E442", "#56B4E9", "#999999")


def _synthetic_training_data() -> pd.DataFrame:
    """Build a synthetic training set from typical index ranges per crop.

    Placeholder until labelled field data is available; predictions are illustrative only.
    """
    rng = np.random.default_rng(seed=42)
    samples_per_class = 40
    data = []
    # (low, high) ranges of NDVI, NDRE and EVI for each label in CROP_LABELS.
    ranges = {
        1: [(0.60, 0.90), (0.40, 0.60), (0.50, 0.70)],
        2: [(0.70, 0.95), (0.50, 0.75), (0.60, 0.85)],
        3: [(0.50, 0.75), (0.30, 0.50), (0.40, 0.60)],
        4: [(0.30, 0.60), (0.20, 0.40), (0.20, 0.50)],
        5: [(0.40, 0.70), (0.30, 0.50), (0.30, 0.60)],
    }
    for crop_id, r in ranges.items():
        for _ in range(samples_per_class):
            row = [crop_id] + [rng.uniform(lo, hi) for lo, hi in r]
            data.append(row)
    return pd.DataFrame(data, columns=["Crop_ID", "NDVI", "NDRE", "EVI"])


def get_pipeline(*, retrain: bool = False) -> MLPipeline:
    """Load the persisted model, training and saving it first when missing or ``retrain``."""
    pipeline = MLPipeline(model_path=str(_MODEL_PATH))
    if retrain or not pipeline.is_fitted:
        df = _synthetic_training_data()
        X = df[["NDVI", "NDRE", "EVI"]].values.astype(np.float32)
        y = df["Crop_ID"].values
        pipeline.train(X, y, smote=False)
    return pipeline


def train_and_predict_crop_type(input_features: np.ndarray):
    """Predict crop labels and their confidence.

    Args:
        input_features: ``(N, 3)`` float32 array of NDVI, NDRE and EVI.

    Returns:
        Predicted labels and the highest class probability of each sample.
    """
    pipeline = get_pipeline()
    predictions = pipeline.predict(input_features)
    proba = pipeline.predict_proba(input_features)
    max_prob = np.max(proba, axis=1)
    return predictions, max_prob


def crop_classification_analysis(
    imagery: ImagerySource, bbox: AreaLike, start_date: str, end_date: str
) -> dict:
    """Classify each pixel's crop type from NDVI, NDRE and EVI with a random forest."""
    ndvi_2d, ndre_2d, evi_2d = imagery.fetch_indices(
        bbox, [IndexQuery(start_date, end_date, index) for index in ("ndvi", "ndre", "evi")]
    )

    h, w = ndvi_2d.shape[:2]

    features_stack = np.stack([ndvi_2d.flatten(), ndre_2d.flatten(), evi_2d.flatten()], axis=1)

    nan_mask = np.isnan(features_stack).any(axis=1)
    valid_features = features_stack[~nan_mask]

    if valid_features.shape[0] == 0:
        raise ValueError("Seçilen alanda geçerli uydu verisi bulunamadı.")

    predictions_valid, confidence_valid = train_and_predict_crop_type(valid_features)

    class_map_flat = np.zeros(h * w) + np.nan
    class_map_flat[~nan_mask] = predictions_valid
    crop_map = class_map_flat.reshape((h, w))

    conf_map_flat = np.zeros(h * w) + np.nan
    conf_map_flat[~nan_mask] = confidence_valid
    conf_map = conf_map_flat.reshape((h, w))

    class_heatmap_b64 = class_map(
        crop_map - 1,
        "Ürün Türü Sınıflandırma Haritası",
        list(zip(CROP_LABELS.values(), _CROP_COLORS, strict=True)),
    )
    prob_heatmap_b64 = heatmap(conf_map, "Sınıflandırma Güven Düzeyi (0-1)", CONFIDENCE)

    predicted_counts = pd.Series(predictions_valid).value_counts().to_dict()

    stats = {
        "predicted_counts": {
            CROP_LABELS.get(int(k), "Bilinmeyen"): int(v) for k, v in predicted_counts.items()
        },
        "total_valid_pixels": int(valid_features.shape[0]),
    }

    commentary = generate_classification_commentary(stats)

    result = {
        "class_heatmap": class_heatmap_b64,
        "conf_heatmap": prob_heatmap_b64,
        "stats": stats,
        "commentary": commentary,
    }

    return result


def generate_classification_commentary(stats):
    """Summarise the predicted crop distribution for the user."""
    comment = "🗺️ Ürün Türü Sınıflandırma Özeti\n\n"

    comment += "Model, bölgenizi Sentinel-2 indekslerine göre başarıyla sınıflandırdı.\n"
    comment += f"Toplam analiz edilen piksel: {stats['total_valid_pixels']}\n\n"

    comment += "--- Sınıflandırma Dağılımı ---\n"

    total = sum(stats["predicted_counts"].values())
    sorted_counts = sorted(
        stats["predicted_counts"].items(), key=lambda item: item[1], reverse=True
    )

    for crop, count in sorted_counts:
        percentage = (count / total) * 100
        comment += f"• {crop}: %{percentage:.2f} ({count} piksel)\n"

    comment += "\n--- Model Güven Önerisi ---\n"
    comment += "Haritada Mavi Tonlar, modelin tahmine olan güveninin yüksek olduğu alanlardır. Koyu mavi alanlar en doğru tahminleri temsil eder. Düşük güvenli (beyaz/açık mavi) alanlarda saha kontrolü önerilir."

    return comment
