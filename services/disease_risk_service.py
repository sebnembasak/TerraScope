"""Pixel-level vegetation stress (disease risk) classification."""

from __future__ import annotations

import numpy as np

from analyses.plot_utils import save_heatmap_base64
from core.ml_pipeline import MODELS_DIR, MLPipeline
from core.sentinel_client import fetch_index

_MODEL_PATH = MODELS_DIR / "disease_risk.joblib"

# Tarımsal piksel eşiği: NDVI bu değerin altındaki pikseller
# (kentsel alan, çıplak toprak, su) analiz dışı bırakılır.
_VEG_THRESHOLD = 0.20


def _create_training_data() -> tuple[np.ndarray, np.ndarray]:
    """NDVI, NDRE, MSI özelliklerine göre temsili eğitim seti üretir.

    Aralıklar literatürden türetilmiştir (Türkiye tarımsal alanları):
      Sağlıklı:   NDVI [0.55–0.88], NDRE [0.35–0.62], MSI [0.28–0.60]
      Stresli:    NDVI [0.25–0.58], NDRE [0.10–0.38], MSI [0.58–1.20]

    Örtüşen geçiş bölgesi (NDVI 0.55–0.58, MSI 0.58–0.60) modelin
    tüm üç özelliği birlikte değerlendirmesini sağlar.
    Kentsel pikseller (NDVI < 0.20) _VEG_THRESHOLD ile analiz dışı
    bırakıldığı için eğitim setine dahil edilmez.
    """
    rng = np.random.default_rng(seed=42)
    n = 80  # sınıf başına örnek sayısı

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


def get_pipeline(*, retrain: bool = False) -> MLPipeline:
    """Load the persisted model, training and saving it first when missing or ``retrain``."""
    pipeline = MLPipeline(model_path=str(_MODEL_PATH))
    if retrain or not pipeline.is_fitted:
        X, y = _create_training_data()
        pipeline.train(X, y, smote=False)
    return pipeline


def generate_risk_commentary(stats: dict) -> str:
    risky = stats["risky_area_percent"]
    masked = stats.get("masked_pixels_count", 0)
    total = stats.get("total_valid_pixels", 0)
    masked_pct = (masked / (masked + total) * 100) if (masked + total) > 0 else 0

    lines = [f"Yüksek Riskli Alan Oranı (vejetasyon içinde): %{risky:.2f}"]

    if masked_pct > 50:
        lines.append(
            f"Uyarı: Seçilen alanın %{masked_pct:.0f}'si tarımsal olmayan piksel "
            f"(kentsel alan, çıplak toprak) — analiz yalnızca vejetatif bölgelere uygulandı."
        )

    if risky > 20:
        lines.append(
            f"KRİTİK UYARI: Vejetatif alanın %{risky:.2f}'si stres/hastalık riski taşıyor. "
            "Kırmızı ile işaretlenmiş parselleri inceleyin."
        )
        lines.append("Öneri: Koruyucu ilaçlama veya saha analizi önceliklidir.")
    elif risky > 5:
        lines.append(f"Orta Risk (%{risky:.2f}): Yayılma riski için izlenmelidir.")
        lines.append("Öneri: Lokal ilaçlama veya besin takviyesi değerlendirilebilir.")
    else:
        lines.append("Düşük Risk: Tarla genelinde hastalık veya ciddi stres riski düşüktür.")

    return "\n".join(lines)


def disease_risk_analysis(bbox, start_date, end_date) -> dict:
    """Uydu verisiyle tarımsal piksel bazlı hastalık riski tahmini yapar."""
    ndvi_2d = fetch_index(bbox, start_date, end_date, "ndvi")
    ndre_2d = fetch_index(bbox, start_date, end_date, "ndre")
    msi_2d = fetch_index(bbox, start_date, end_date, "msi")

    h, w = ndvi_2d.shape[:2]
    features = np.stack([ndvi_2d.flatten(), ndre_2d.flatten(), msi_2d.flatten()], axis=1)

    nan_mask = np.isnan(features).any(axis=1)
    # Vejetasyon maskesi: NDVI < eşik → tarımsal alan değil, analiz dışı
    veg_mask = ndvi_2d.flatten() >= _VEG_THRESHOLD
    valid_mask = ~nan_mask & veg_mask

    masked_count = int(np.sum(~veg_mask & ~nan_mask))  # NaN olmayan ama vejetasyon dışı
    valid_features = features[valid_mask]

    if valid_features.shape[0] == 0:
        return {
            "risk_heatmap": None,
            "prob_heatmap": None,
            "stats": {
                "risky_area_percent": 0.0,
                "risky_pixels_count": 0,
                "total_valid_pixels": 0,
                "masked_pixels_count": masked_count,
            },
            "commentary": (
                "Seçilen alanda tarımsal vejetasyon tespit edilemedi "
                f"(NDVI eşiği: {_VEG_THRESHOLD}). Lütfen tarım arazisi seçin."
            ),
        }

    pipeline = get_pipeline()
    preds = pipeline.predict(valid_features)
    probs = pipeline.predict_risk_proba(valid_features)

    # Haritaları geri doldur — masked pikseller NaN olarak kalır
    risk_flat = np.full(h * w, np.nan)
    risk_flat[valid_mask] = preds
    risk_map = risk_flat.reshape((h, w))

    prob_flat = np.full(h * w, np.nan)
    prob_flat[valid_mask] = probs
    prob_map = prob_flat.reshape((h, w))

    risk_heatmap = save_heatmap_base64(
        risk_map, "Hastalık/Stres Risk Alanları (1=Yüksek Risk)", cmap="Reds"
    )
    prob_heatmap = save_heatmap_base64(prob_map, "Risk Güven Düzeyi (0-1)", cmap="plasma")

    risky_pixels = int(np.sum(preds == 1))
    total_valid = int(valid_features.shape[0])
    stats = {
        "risky_area_percent": float(round(risky_pixels / total_valid * 100, 2)),
        "risky_pixels_count": risky_pixels,
        "total_valid_pixels": total_valid,
        "masked_pixels_count": masked_count,
    }

    return {
        "risk_heatmap": risk_heatmap,
        "prob_heatmap": prob_heatmap,
        "stats": stats,
        "commentary": generate_risk_commentary(stats),
    }
