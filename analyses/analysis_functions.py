import os
import sys

import numpy as np
from geopy.distance import geodesic
from scipy.stats import zscore
from sentinelhub import CRS, BBox, DataCollection, MimeType, SentinelHubRequest

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from analyses.evalscript_utils import get_evalscript
from sentinel_hub_config import get_sentinel_hub_config

NDVI_THRESHOLDS = {
    "healthy": 0.5,
    "mild_stress": 0.3,
    "moderate_stress": 0.1,
    "severe_stress": 0.2,  # agricultural_analysis_service ile tutarlı hale getirildi
}


# --- Temel Veri Çekme ve Hesaplama Fonksiyonları ---


def calculate_area_size(bbox_coords):
    """BBOX koordinatlarına göre km2 cinsinden alan hesaplar."""
    lon_min, lat_min, lon_max, lat_max = bbox_coords
    side1 = geodesic((lat_min, lon_min), (lat_min, lon_max)).meters
    side2 = geodesic((lat_min, lon_min), (lat_max, lon_min)).meters
    area_size_sq_m = side1 * side2
    # Sonucu km2 cinsinden döndür
    return area_size_sq_m / 1000000.0


def fetch_data(bbox, start_date, end_date, mode):
    """Sentinel Hub'dan uydu verilerini çeker."""
    bbox = BBox(bbox=bbox, crs=CRS.WGS84)

    request = SentinelHubRequest(
        evalscript=get_evalscript(mode),
        input_data=[
            SentinelHubRequest.input_data(
                data_collection=DataCollection.SENTINEL2_L2A,
                time_interval=(start_date, end_date),
            )
        ],
        responses=[SentinelHubRequest.output_response("default", MimeType.TIFF)],
        bbox=bbox,
        size=(512, 512),
        config=get_sentinel_hub_config(),
    )
    # Endüstriyel kullanımda, birden fazla görüntü gelirse (time_interval uzunsa)
    # ya bir mosaicing işlemi yapılmalı ya da en son/en bulutsuz görüntü seçilmelidir.
    # Şimdilik yalnızca ilk sonucu döndürüyoruz.
    data = request.get_data()
    return data[0] if data else np.array([])


def detect_anomalies(series, threshold=2.0):
    """Z-Skoru kullanarak zaman serisindeki anomalileri tespit eder."""
    # NaN değerleri hariç tutarak z-skoru hesapla
    series = np.array(series)
    mask = ~np.isnan(series)
    valid_series = series[mask]

    if len(valid_series) < 3:
        # Anomali tespiti için yeterli veri yok
        return np.array([]), np.array([])

    zs = zscore(valid_series, nan_policy="omit")
    anomalies_local = np.where(np.abs(zs) > threshold)[0]

    # Orjinal serideki indeksleri bulmak için maskeyi kullan
    original_indices = np.where(mask)[0][anomalies_local]

    return original_indices, zs


def detect_trend(series):
    """Zaman serisindeki doğrusal trendi (eğimini) hesaplar."""
    series = np.array(series)
    x = np.arange(len(series))
    mask = ~np.isnan(series)

    # En az 2 geçerli nokta olmalı
    if np.sum(mask) < 2:
        return 0.0

    try:
        # Doğrusal regresyon (1. derece polinom fiti)
        coef = np.polyfit(x[mask], series[mask], 1)[0]
        return coef
    except np.linalg.LinAlgError:
        return 0.0


def normalize_data(data, mode):
    """
    Sentinel Hub verisini doğru aralığa normalize eder.
    - NDVI/EVI zaten [-1, 1] veya [0, 1] aralığındadır → dokunma
    - 0–255 aralığı → /255
    - 0–10000 aralığı → /10000
    """
    if data is None or data.size == 0:
        return np.array([])

    data = data.astype(np.float32)
    min_val, max_val = np.nanmin(data), np.nanmax(data)

    # NDVI/EVI değerleri genellikle -1 ila 1 arasında, o zaman olduğu gibi bırak
    if (-1.0 <= min_val <= 1.0 and -1.0 <= max_val <= 1.0) or (min_val >= 0.0 and max_val <= 1.0):
        norm = data
    # 0–255 aralığı (8-bit görseller)
    elif max_val <= 255:
        norm = data / 255.0
    # 0–10000 aralığı (Sentinel scaled reflectance)
    elif max_val <= 10000:
        norm = data / 10000.0
    else:
        # Aykırı durum, normalize etmeden döndür
        norm = data

    # Güvenli sınır
    norm = np.clip(norm, -1.0, 1.0)
    return norm


def _calculate_index_ratios(index_2d, thresholds):
    """
    Verilen eşiklere göre indeksin alan yüzdelerini (ratios) hesaplar.
    Sonuçların toplamı her zaman %100'ü verecek şekilde düzeltildi.
    """
    if index_2d.size == 0 or np.all(np.isnan(index_2d)):
        return {key: 0.0 for key in thresholds}

    # Yalnızca geçerli (NaN olmayan) pikselleri maskele
    valid_mask = ~np.isnan(index_2d)
    total_valid = np.sum(valid_mask)
    if total_valid == 0:
        return {key: 0.0 for key in thresholds}

    ratios = {}

    # Eşikler: 'low' < x <= 'medium', 'medium' < x <= 'high', vs.
    # Sıralı Eşikleri al
    keys = list(thresholds.keys())

    for i, key in enumerate(keys):
        # Eğer bu son eşikse (genellikle max veya min'i içerir)
        if i == len(keys) - 1:
            # En düşük eşik, tüm kalan pikselleri içerir
            lower_bound = thresholds.get(keys[i - 1]) if i > 0 else -np.inf
            upper_bound = thresholds[key]

            # Örneğin: NDVI (Şiddetli Stres) için: x <= 0.1
            if "severe_stress" in key:
                count = np.sum(index_2d[valid_mask] <= upper_bound)
            else:
                count = np.sum(index_2d[valid_mask] > lower_bound)

        else:
            # Normal aralık: lower_bound < x <= upper_bound
            lower_bound = thresholds.get(keys[i - 1]) if i > 0 else -np.inf
            upper_bound = thresholds[key]

            count = np.sum(
                (index_2d[valid_mask] > lower_bound) & (index_2d[valid_mask] <= upper_bound)
            )

        ratios[key] = (count / total_valid) * 100.0

    # NaN nedeniyle küçük kaymalar olabilir, bu yüzden küçük bir normalizasyon yapıyoruz
    current_sum = sum(ratios.values())
    if current_sum > 0:
        scaling_factor = 100.0 / current_sum
        ratios = {k: v * scaling_factor for k, v in ratios.items()}

    return ratios


# --- Sabitler ---

# NDVI eşikleri (Bitki Sağlığı)
NDVI_THRESHOLDS_RATIO = {
    "severe_stress": NDVI_THRESHOLDS["moderate_stress"],  # < 0.1
    "moderate_stress": NDVI_THRESHOLDS["mild_stress"],  # 0.1 < x <= 0.3
    "mild_stress": NDVI_THRESHOLDS["healthy"],  # 0.3 < x <= 0.5
    "healthy": 1.0,  # 0.5 < x <= 1.0
}

# MSI eşikleri (Su Stresi)
MSI_THRESHOLDS_RATIO = {
    "low_stress": 0.8,
    "moderate_stress": 1.2,
    "high_stress": 1.6,  # Oran hesaplamasında kullanılır
}

# NDMI Eşikleri ve Etiketleri (Nem İçeriği)
# NDMI - Normalized Difference Moisture Index
NDMI_THRESHOLDS_LABELS = [
    (0.4, 1.0, "Yüksek Nem / Su Yüzeyi"),
    (0.2, 0.4, "Orta-Yüksek Nem"),
    (0.0, 0.2, "Düşük Nem / Hafif Stres"),
    (-0.2, 0.0, "Orta Stres / Kuru Bitki Örtüsü"),
    (-1.0, -0.2, "Şiddetli Stres / Çıplak Toprak"),
]
