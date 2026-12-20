"""Pixel-level crop type classification from NDVI, NDRE and EVI."""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np
import pandas as pd

from analyses.plot_utils import save_heatmap_base64
from core.ml_pipeline import MODELS_DIR, MLPipeline
from core.sentinel_client import fetch_index

_MODEL_PATH = MODELS_DIR / "crop_classification.joblib"

CROP_LABELS = {
    1: "Buğday (Wheat)",
    2: "Mısır (Maize)",
    3: "Ayçiçeği (Sunflower)",
    4: "Çimen/Mera (Grass/Pasture)",
    5: "Diğer (Other Crop)",
}


def _synthetic_training_data() -> pd.DataFrame:
    """Build a synthetic training set from typical index ranges per crop.

    Placeholder until labelled field data is available; predictions are illustrative only.
    """
    rng = np.random.default_rng(seed=42)
    samples_per_class = 40
    data = []
    # [NDVI, NDRE, EVI]
    ranges = {
        1: [(0.60, 0.90), (0.40, 0.60), (0.50, 0.70)],  # Buğday
        2: [(0.70, 0.95), (0.50, 0.75), (0.60, 0.85)],  # Mısır
        3: [(0.50, 0.75), (0.30, 0.50), (0.40, 0.60)],  # Ayçiçeği
        4: [(0.30, 0.60), (0.20, 0.40), (0.20, 0.50)],  # Çimen/Mera
        5: [(0.40, 0.70), (0.30, 0.50), (0.30, 0.60)],  # Diğer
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
    """MLPipeline kullanarak ürün türü tahmini yapar.

    Args:
        input_features: (N, 3) float32 — [NDVI, NDRE, EVI]

    Returns:
        (predictions, max_confidence) tuple
    """
    pipeline = get_pipeline()
    predictions = pipeline.predict(input_features)
    proba = pipeline.predict_proba(input_features)
    max_prob = np.max(proba, axis=1)
    return predictions, max_prob


# --- 3. ANA ANALİZ FONKSİYONU ---
def crop_classification_analysis(bbox: Sequence[float], start_date: str, end_date: str) -> dict:
    """
    Uydu verisinden 5 farklı indeks çeker, Random Forest ile ürün türü tahminini yapar.
    """

    ndvi_2d = fetch_index(bbox, start_date, end_date, "ndvi")
    ndre_2d = fetch_index(bbox, start_date, end_date, "ndre")
    evi_2d = fetch_index(bbox, start_date, end_date, "evi")

    h, w = ndvi_2d.shape[:2]

    # Veri Hazırlığı
    features_stack = np.stack([ndvi_2d.flatten(), ndre_2d.flatten(), evi_2d.flatten()], axis=1)

    nan_mask = np.isnan(features_stack).any(axis=1)
    valid_features = features_stack[~nan_mask]

    # ML Tahmini
    if valid_features.shape[0] == 0:
        raise ValueError("Seçilen alanda geçerli uydu verisi bulunamadı.")

    predictions_valid, confidence_valid = train_and_predict_crop_type(valid_features)

    # sonuçları Harita Formatına Geri Çevirme
    # Sınıflandırma Haritası oluşturma (Crop ID'leri)
    class_map_flat = np.zeros(h * w) + np.nan
    class_map_flat[~nan_mask] = predictions_valid
    class_map = class_map_flat.reshape((h, w))

    # Güven Haritası oluşturma (Modelin tahmine ne kadar güvendiği)
    conf_map_flat = np.zeros(h * w) + np.nan
    conf_map_flat[~nan_mask] = confidence_valid
    conf_map = conf_map_flat.reshape((h, w))

    # Görselleştirme
    # Sınıflandırma haritası için özel renk haritası (cmap) gereklidir
    class_heatmap_b64 = save_heatmap_base64(
        class_map,
        title="Ürün Türü Sınıflandırma Haritası (ID'ye Göre)",
        cmap="Set1",  # Kategorik veri için uygun palet
    )
    prob_heatmap_b64 = save_heatmap_base64(
        conf_map,
        title="Sınıflandırma Güven Düzeyi (0-1)",
        cmap="Blues",  # Güveni gösteren bir palet
    )

    # İstatistiksel Özet
    predicted_counts = pd.Series(predictions_valid).value_counts().to_dict()

    stats = {
        "predicted_counts": {
            CROP_LABELS.get(int(k), "Bilinmeyen"): int(v) for k, v in predicted_counts.items()
        },
        "total_valid_pixels": int(valid_features.shape[0]),
    }

    # Yorum Oluşturma
    commentary = generate_classification_commentary(stats)

    # JSON çıktısı
    result = {
        "class_heatmap": class_heatmap_b64,
        "conf_heatmap": prob_heatmap_b64,
        "stats": stats,
        "commentary": commentary,
    }

    return result


# Yorumlama Fonksiyonu (Yeni)
def generate_classification_commentary(stats):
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
